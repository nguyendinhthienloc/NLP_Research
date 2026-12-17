"""MOCHA development only. Propose one-span contrasts and check blind corrections.

No model calls. Keep the private manifest and editor packets outside version control.
"""
import argparse
import json
import random
import re
from collections import Counter
from pathlib import Path

import pandas as pd

from repair_pilot import ROOT, SEED, exclude_exposed, judge_check, load_candidates, select

WORK = ROOT / "build/repair-correction"
WORD = re.compile(r"\b\w+\b")
STOP = set("a an the in at to of on with by for from was were is are be it he she they his her "
           "and or that this had have has as".split())


def words(text):
    return WORD.findall(text.casefold())


def propose(anchor, donor, passage, reference):
    """Borrow one substitution. Lexical evidence only nominates a candidate."""
    left, right = list(WORD.finditer(anchor)), words(donor)
    if len(left) != len(right):
        return
    diffs = [(span, new) for span, new in zip(left, right) if span[0].casefold() != new]
    if len(diffs) != 1:
        return
    span, new = diffs[0]
    old = span[0].casefold()
    evidence = set(words(passage))
    if old in STOP or new in STOP or old not in evidence or old not in words(reference):
        return
    if new in evidence or new in words(reference) or old.isdigit() != new.isdigit():
        return
    if words(anchor).count(old) != 1 or new in words(anchor):
        return
    replacement = new.upper() if span[0].isupper() else new.title() if span[0].istitle() else new
    edited = anchor[:span.start()] + replacement + anchor[span.end():]
    return dict(anchor=anchor, edited=edited, original_word=old, inserted_word=new)


def propose_span(anchor, donor, passage, reference):
    """Try a short answer span, keeping at least one surrounding word unchanged.

    A content word in the changed span must occur in the reference or passage.
    Word overlap nominates examples for review. It never certifies them.
    """
    a, b = words(anchor), words(donor)
    prefix = 0
    while prefix < min(len(a), len(b)) and a[prefix] == b[prefix]:
        prefix += 1
    suffix = 0
    while suffix < min(len(a), len(b)) - prefix and a[-suffix-1] == b[-suffix-1]:
        suffix += 1
    old, new = a[prefix:len(a)-suffix], b[prefix:len(b)-suffix]
    if prefix + suffix == 0 or not (1 <= len(old) <= 3 and 1 <= len(new) <= 3):
        return
    support = set(words(reference)) | set(words(passage))
    if not ((set(old) - STOP) & support) or not (set(new) - STOP - set(a)):
        return
    left, right = list(WORD.finditer(anchor)), list(WORD.finditer(donor))
    start, end = left[prefix].start(), left[-suffix-1].end()
    replacement = donor[right[prefix].start():right[-suffix-1].end()]
    edited = anchor[:start] + replacement + anchor[end:]
    return dict(anchor=anchor, edited=edited, original_word=" ".join(old),
                inserted_word=" ".join(new))


def generate(sources, grid, rows, blocked):
    for row in rows:
        src, base, level = row["source"], row["base"], row["level"]
        if src in blocked or row["status"] == "control":
            continue
        source = sources.loc[src]
        model, prompt, _ = base.rsplit("_", 2)
        other = model + ("_few_shot" if prompt == "zero" else "_zero_shot")
        record = dict(source=src, base=base, level=level, status="abstain")
        # Fixed order, starting with the requested level. No metric or judge ranking.
        for rule, fn in [("strict_word", propose), ("short_span_only", propose_span)]:
            for j in sorted(range(6), key=lambda k: (abs(k - level - 1), k)):
                donor = grid.at[src, (other, j)]
                change = fn(row["original"], donor, source.context, source.reference)
                if change:
                    record.update(change, status=rule, donor=other, donor_level=j)
                    break
            if record["status"] != "abstain":
                break
        yield record


def packets(records, sources, rng):
    """Two editors each see only one version per passage. Neither sees the key."""
    proposals = [r for r in records if r["status"] != "abstain"]
    rng.shuffle(proposals)
    selected, passages, questions = [], set(), set()
    for rec in proposals:
        src = sources.loc[rec["source"]]
        if src.context in passages or src.input in questions:
            continue
        passages.add(src.context)
        questions.add(src.input)
        selected.append(rec)
    sides = [i % 2 for i in range(len(selected))]
    rng.shuffle(sides)
    forms, key = [[], []], {}
    for i, (rec, side) in enumerate(zip(selected, sides)):
        src = sources.loc[rec["source"]]
        for editor in range(2):
            code = f"{rng.getrandbits(64):016x}"
            kind = "edited" if editor == side else "anchor"
            forms[editor].append(dict(id=code, question=src.input, passage=src.context,
                                      answer=rec[kind], decision="", correction="", quote=""))
            key[code] = dict(item=i, editor=editor, kind=kind, passage=src.context, **rec)
    for form in forms:
        rng.shuffle(form)
    return forms, key


def evaluate(response, item):
    decision = response["decision"]
    if decision not in ("keep", "correct", "unclear"):
        raise ValueError("Choose keep, correct or unclear for every answer")
    quote = response["quote"].strip()
    if decision == "unclear":
        return "unclear"
    if decision == "correct" and not response["correction"].strip():
        raise ValueError("Missing correction for " + response["id"])
    if not quote or quote not in item["passage"]:
        raise ValueError("A verbatim passage quote is required for " + response["id"])
    # Quote presence is mechanically checkable. Entailment needs independent review.
    if decision == "keep":
        return "kept" if item["kind"] == "anchor" else "missed_edit"
    if item["kind"] == "anchor":
        return "anchor_corrected"

    def normalized(s):
        return " ".join(s.casefold().split())

    return ("recovered" if normalized(response["correction"]) == normalized(item["anchor"])
            else "different_correction")


def score(forms, key):
    if len(forms) != 2 or not key:
        raise ValueError("Two complete editor files are required")
    results, seen = {}, set()
    for form in forms:
        ids = {r["id"] for r in form}
        if not ids or len(ids) != len(form) or ids & seen or not ids <= key.keys():
            raise ValueError("Duplicate, missing or unknown items")
        if len({key[k]["editor"] for k in ids}) != 1:
            raise ValueError("Do not mix editor files")
        seen.update(ids)
        for response in form:
            item = key[response["id"]]
            results.setdefault(item["item"], {})[item["kind"]] = evaluate(response, item)
    if seen != key.keys():
        raise ValueError("Incomplete editor files")
    for pair in results.values():
        pair["pass"] = pair["anchor"] == "kept" and pair["edited"] == "recovered"
    return results


def development_inputs():
    """Recreate the same source exclusions for the manual and automated checks."""
    sources, grid, rows, _ = load_candidates()
    _, x7 = judge_check(sources)
    blocked = exclude_exposed(sources, rows, x7)
    # Hold out both the questions and the passages from the earlier 36-card exercise.
    used, _ = select(rows, grid, sources, blocked, random.Random(SEED))
    seen = sources.loc[[r["source"] for r in used]]
    blocked.update(sources.index[sources.context.isin(seen.context) | sources.input.isin(seen.input)])
    records = list(generate(sources, grid, rows, blocked))
    return sources, records, len(sources) - len(blocked), grid


def build():
    sources, records, eligible, _ = development_inputs()
    counts = pd.crosstab([r["base"] for r in records], [r["status"] for r in records])
    counts.index.name = "setting"
    counts.to_csv(ROOT / "results/revision/repair_correction_counts.csv")
    forms, key = packets(records, sources, random.Random(SEED + 1))
    print(counts.to_string())
    print("Sources", eligible, "attempts", len(records),
          "proposals", sum(r["status"] != "abstain" for r in records),
          "distinct passages", len(forms[0]))
    WORK.mkdir(parents=True, exist_ok=True)
    for name, obj in [("attempts", records), ("private-key", key)]:
        (WORK / f"{name}.json").write_text(json.dumps(obj, indent=2, ensure_ascii=False), encoding="utf8")
    template = Path(__file__).with_name("correction_editor.html").read_text(encoding="utf8")
    for i, form in enumerate(forms, 1):
        data = json.dumps(form, ensure_ascii=True).replace("<", r"\u003c")
        (WORK / f"editor-{i}.html").write_text(template.replace("__FORM__", data), encoding="utf8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--score", type=Path, nargs=2)
    args = parser.parse_args()
    if args.score:
        outcomes = score([json.loads(p.read_text(encoding="utf-8-sig")) for p in args.score],
                         json.loads((WORK / "private-key.json").read_text(encoding="utf8")))
        print(Counter((r["anchor"], r["edited"], r["pass"]) for r in outcomes.values()))
        (WORK / "outcomes.json").write_text(json.dumps(outcomes, indent=2), encoding="utf8")
    else:
        build()
