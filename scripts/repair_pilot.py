"""Offline MOCHA development pilot. Writes private review files under build/ only."""
import argparse
import json
import random
from collections import Counter
from itertools import combinations
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import spearmanr

from build_repair_demo import ROOT, SEED as DEMO_SEED, demo_cards, load_candidates

OUT = ROOT / "build/repair-pilot"
X = ROOT / "results/revised_x"
SEED = 20261217
JUDGES = {"qwen25_7b": "Qwen2.5-7B", "llama31_8b": "Llama-3.1-8B",
          "gemma2_27b": "Gemma-2-27B", "mistral_24b": "Mistral-Small-24B",
          "gpt_oss_20b": "gpt-oss-20b"}


def judge_check(sources):
    """Audit X7 on the original human answers only. No score transfers."""
    sub = pd.read_parquet(ROOT / "data/interim/x7_matched_500/mocha_500.parquet")
    if not sub.item_id.eq("mocha_" + sub.text_id.astype(str)).all():
        raise ValueError("Unexpected X7 item IDs")
    human = pd.read_parquet(ROOT / "data/interim/e1/human.parquet")
    original = human.set_index("text_id", verify_integrity=True).loc[sub.text_id].reset_index()
    for name, column in [("prediction", "candidate"), ("score", "h"), ("unit", "unit"),
                         ("reference", "reference")]:
        pd.testing.assert_series_equal(original[name], sub[column], check_names=False)
    keys = ["input", "context", "reference"]
    matched = original[keys].merge(sources.reset_index(), on=keys, validate="many_to_one")
    if len(matched) != len(sub) or len(sub) != 500 or sub.h.isna().any():
        raise ValueError("Incomplete human source alignment")
    pairs = [p for ix in sub.groupby("unit").indices.values() for p in combinations(ix, 2)]
    table = pd.read_csv(X / "x7_table15_matched500.csv").query("benchmark == 'mocha'")
    rows = []
    for tag, name in JUDGES.items():
        saved = pd.read_parquet(X / f"x7_judges/judge_{tag}_mocha.parquet")
        if set(saved.item_id) != set(sub.item_id):
            raise ValueError(f"Run does not match the selected items for {tag}")
        joined = sub.merge(saved, on="item_id", validate="one_to_one", sort=False)
        score = joined.judge_score.to_numpy(float)
        valid = np.isfinite(score)
        h = joined.h.to_numpy(float)
        rho = spearmanr(score[valid], h[valid]).statistic
        row = table[table.judge.str.startswith(name + " ")].squeeze(axis=0)
        if row.n_valid != valid.sum() or not np.isclose(row.rho_human, rho, atol=1e-12, rtol=0):
            raise ValueError(f"X7 mismatch for {tag}")
        outcomes = Counter()
        for i, j in pairs:
            if h[i] == h[j]:
                outcomes["human_tie"] += 1
            elif not (valid[i] and valid[j]):
                outcomes["missing"] += 1
            elif score[i] == score[j]:
                outcomes["judge_tie"] += 1
            elif (h[i] > h[j]) == (score[i] > score[j]):
                outcomes["correct"] += 1
            else:
                outcomes["reversed"] += 1
        rows.append(dict(judge=tag, valid=valid.sum(), rho=rho, pairs=len(pairs),
                         **{k: outcomes[k] for k in
                            ("human_tie", "correct", "judge_tie", "reversed", "missing")}))
    return pd.DataFrame(rows), set(matched.source_index)


def propose(row, grid):
    """Preserve the less damaged answer. Try only the alternate prompt at the next level."""
    if row["status"] == "control":
        return row["pair"]
    model, prompt, _ = row["base"].rsplit("_", 2)
    alt = model + ("_few_shot" if prompt == "zero" else "_zero_shot")
    answer = grid.at[row["source"], (alt, row["level"] + 1)]
    original = row["original"]
    if not answer.strip() or not original.strip() or answer.strip() == original.strip():
        return None
    return original, answer


def select(rows, grid, sources, blocked, rng):
    pools = {"replace_one": [], "replace_both": [], "control": []}
    counts = Counter()
    for row in rows:
        src, base = row["source"], row["base"]
        if src in blocked:
            continue
        pair = propose(row, grid)
        if row["status"] == "control":
            if all(x.strip() for x in pair) and pair[0].strip() != pair[1].strip():
                pools["control"].append(row)
            continue
        counts[base, "attempts"] += 1
        both = row["status"] == "other_prompt"
        counts[base, "replace_one"] += int(pair is not None)
        counts[base, "replace_both"] += int(both)
        # Compare arms only where both candidates exist, on the same sampling frame.
        if pair and both and row["pair"][0] != pair[0]:
            pools["replace_one"].append(dict(row, pair=pair))
            pools["replace_both"].append(row)
            counts[base, "both_available_and_different"] += 1
    # Draw two per generator/prompt in each arm. The arms are descriptive.
    chosen = []
    passages, questions = set(), set()
    slots = [(arm, base) for arm in pools for base in sorted({r["base"] for r in rows})] * 2
    rng.shuffle(slots)
    for arm, base in slots:
        eligible = [r for r in pools[arm] if r["base"] == base
                    and sources.at[r["source"], "context"] not in passages
                    and sources.at[r["source"], "input"] not in questions]
        if not eligible:
            raise ValueError(f"Insufficient distinct sources for {arm} / {base}")
        row = rng.choice(eligible)
        passages.add(sources.at[row["source"], "context"])
        questions.add(sources.at[row["source"], "input"])
        chosen.append(dict(row, arm=arm))
    availability = pd.Series(counts).unstack(fill_value=0).rename_axis("setting")
    return chosen, availability


def make_deck(chosen, sources, rng):
    cards, key = [], {}
    for index, row in enumerate(chosen):
        code = f"{rng.getrandbits(64):016x}"
        swap = rng.randrange(2)
        pair = row["pair"][::-1] if swap else row["pair"]
        cards.append(dict(id=code, **sources.loc[row["source"]].to_dict(), pair=pair))
        key[code] = dict(index=index, swap=swap, **{k: row[k] for k in
                         ("source", "base", "level", "arm")})
    rng.shuffle(cards)
    return cards, key


def exclude_exposed(sources, rows, blocked):
    blocked = set(blocked)
    blocked.update(r["source"] for r in demo_cards(rows, random.Random(DEMO_SEED)))
    x10 = pd.read_csv(X / "x10_manual_sample_50.csv")
    blocked.update(sources.index[sources.reference.isin(x10.reference)])
    # A passage can have several different source IDs. Exclude them together.
    seen = sources.loc[sorted(blocked)]
    blocked.update(sources.index[sources.context.isin(seen.context) | sources.input.isin(seen.input)])
    return blocked


def build():
    sources, grid, rows, _ = load_candidates()
    checks, blocked = judge_check(sources)
    print(checks.to_string(index=False))
    print("X7 sources", len(blocked))
    blocked = exclude_exposed(sources, rows, blocked)
    print("Eligible development sources", len(sources) - len(blocked))
    rng = random.Random(SEED)
    chosen, availability = select(rows, grid, sources, blocked, rng)
    print(availability.to_string())
    print(availability.sum().to_dict())
    OUT.mkdir(parents=True, exist_ok=True)
    aggregate = ROOT / "results/revision"
    checks.to_csv(aggregate / "repair_judges.csv", index=False)
    availability.to_csv(aggregate / "repair_availability.csv")
    template = Path(__file__).with_name("repair_demo.html").read_text(encoding="utf-8")
    keys = []
    for reader in (1, 2):
        cards, key = make_deck(chosen, sources, rng)
        keys.append(key)
        payload = json.dumps(cards, ensure_ascii=True).replace("<", r"\u003c")
        (OUT / f"reader-{reader}.html").write_text(template.replace("__CARDS__", payload),
                                                   encoding="utf-8")
    (OUT / "private-key.json").write_text(json.dumps(keys), encoding="utf-8")


def decode(reviews, keys):
    if not isinstance(reviews, list) or not reviews:
        raise ValueError("Expected a completed review file")
    ids = {r["id"] for r in reviews}
    matches = [i for i, key in enumerate(keys) if ids == set(key)]
    if len(ids) != len(reviews) or len(matches) != 1:
        raise ValueError("Missing, duplicated or unknown review IDs")
    reader = matches[0]
    votes = {}
    for review in reviews:
        item = keys[reader][review["id"]]
        choice = review["choice"]
        if choice not in ("A", "B", "equal", "unclear"):
            raise ValueError("Unknown response")
        if choice in ("A", "B"):
            choice = "intended" if choice == "AB"[item["swap"]] else "reversed"
        votes[item["index"]] = choice
    return reader, votes


def tally(reviews, keys):
    readers = dict(decode(review, keys) for review in reviews)
    if len(readers) != 2:
        raise ValueError("Two different decks are required")
    rows = []
    for item in keys[0].values():
        a, b = [readers[i][item["index"]] for i in range(2)]
        rows.append(dict(arm=item["arm"], source=item["source"], first=a, second=b,
                         outcome=a if a == b else "disagree"))
    return pd.DataFrame(rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--score", type=Path, nargs=2, metavar=("READER1", "READER2"))
    args = parser.parse_args()
    if args.score:
        keys = json.loads((OUT / "private-key.json").read_text())
        votes = tally([json.loads(path.read_text(encoding="utf-8")) for path in args.score], keys)
        print(pd.crosstab(votes.arm, votes.outcome))
        print("Exact agreement:", (votes.first == votes.second).mean())
        votes.to_csv(OUT / "votes.csv", index=False)
    else:
        build()
