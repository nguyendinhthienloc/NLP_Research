"""Build a private, offline MOCHA review deck from E1. No judge or metric calls."""
import json
import random
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "build" / "repair-demo"
SEED = 20261216


def load_candidates():
    df = pd.read_parquet(ROOT / "data/interim/e1/synthetic.parquet")
    fields = ["input", "context", "reference"]
    assert not df[fields + ["prediction"]].isna().any().any()
    assert df.groupby("source_index")[fields].nunique().eq(1).all().all()
    sources = df.drop_duplicates("source_index").set_index("source_index")[fields]
    grid = df.pivot(index="source_index", columns=["set", "level"], values="prediction")
    settings = sorted(df["set"].unique())
    assert grid.shape == (1436, 36) and not grid.isna().any().any()
    rows = []
    for setting in settings:
        model = setting.rsplit("_", 2)[0]
        # The two answers in each replacement always come from one setting.
        others = sorted((s for s in settings if s != setting),
                        key=lambda s: (s.rsplit("_", 2)[0] != model, s))
        for level in range(5):
            pairs = {s: list(zip(grid[s, level], grid[s, level + 1])) for s in settings}
            for idx, source in enumerate(grid.index):
                a, b = pairs[setting][idx]
                origin = setting
                status = "control"
                if a == b:
                    status = "unresolved"
                    for other in others:
                        x, y = pairs[other][idx]
                        if x.strip() and y.strip() and x != y:
                            origin = other
                            status = "other_prompt" if other == others[0] else "other_model"
                            break
                rows.append(dict(source=int(source), base=setting, level=level, status=status,
                                 origin=origin, original=a, pair=pairs[origin][idx]))
    counts = pd.crosstab([r["base"] for r in rows], [r["status"] for r in rows])
    counts.index.name = "setting"
    counts["adjacent_pairs"] = counts.sum(axis=1)
    observed = pd.read_csv(ROOT / "results/e1/collision_pairs.csv")
    for row in observed.itertuples():
        lo, hi = map(int, row.pair.split("="))
        if hi == lo + 1:
            assert (grid[row.set, lo] == grid[row.set, hi]).sum() == row.refs
    return sources, grid, rows, counts


def demo_cards(rows, rng):
    rows = list(rows)
    # First card is a worked example. Remaining cards are a demo, not a representative sample.
    cards = [next(r for r in rows if (r["source"], r["base"], r["level"]) ==
                  (531, "qwen3_30b_zero_shot", 1))]
    seen = {531}
    rng.shuffle(rows)
    for status, target in [("control", 8), ("other_prompt", 8), ("other_model", 7)]:
        for row in rows:
            if row["status"] == status and row["source"] not in seen:
                cards.append(row)
                seen.add(row["source"])
                target -= 1
                if target == 0:
                    break
        assert target == 0
    rest = cards[1:]
    rng.shuffle(rest)
    cards = cards[:1] + rest
    return [dict(row) for row in cards]


def main():
    sources, _, rows, counts = load_candidates()
    rng = random.Random(SEED)
    cards = demo_cards(rows, rng)
    for row in cards:
        row.update(sources.loc[row["source"]].to_dict())
        row["better"] = rng.randrange(2)  # intended by the generator prompt, not verified
        if row["better"]:
            row["pair"] = row["pair"][::-1]
    template = Path(__file__).with_name("repair_demo.html").read_text(encoding="utf-8")
    data = json.dumps(cards, ensure_ascii=True).replace("<", r"\u003c")
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "index.html").write_text(template.replace("__CARDS__", data), encoding="utf-8")
    counts.to_csv(OUT / "counts.csv")
    print(counts.to_string())
    print(counts.sum().to_dict())
    print(OUT / "index.html")


if __name__ == "__main__":
    main()
