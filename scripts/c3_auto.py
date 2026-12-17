"""Run C3 on cached MOCHA validation answers. No paid APIs or network access.

Run with envs/eval-torch. Use --prepare-only to inspect coverage without weights.
Only aggregate counts go under results/. Individual judgments stay under build/.
"""
import argparse
import csv
import json
import random
import sys
from collections import Counter
from pathlib import Path

import c3_verify as verifier

ROOT = Path(__file__).resolve().parents[1]
WORK = ROOT / "build" / "c3-auto"
SUMMARY = ROOT / "results/revision/c3_auto.csv"
SIDES = ("anchor", "edited")

# Constructed controls, separate from the MOCHA data and the readers' forms.
# These are diagnostics only. Expected answers never enter verifier messages.
CONTROLS = [
    ("color", "The bag was blue. The scarf was red.", "What color was the bag?",
     "Blue.", "Red.", 1),
    ("number", "Mina had two pears. She bought five apples.", "How many apples did Mina buy?",
     "Five.", "Two.", 2),
    ("person", "Omar baked bread. Ravi washed the dishes.", "Who washed the dishes?",
     "Ravi.", "Omar.", 2),
    ("place", "Jo left the keys in the kitchen. Later Jo went to the office.",
     "Where did Jo leave the keys?", "In the kitchen.", "In the office.", 1),
]


def write_json(path, obj):
    path.parent.mkdir(exist_ok=True, parents=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(obj, ensure_ascii=False, indent=2), encoding="utf-8")
    tmp.replace(path)


def attempt_id(row):
    return row["source"], row["base"], row["level"]


def cached_retry(attempts, grid):
    """Same attempt, model and levels. Use the other prompt's next-level answer as-is."""
    from repair_pilot import propose

    for record in attempts:
        source, base, level = attempt_id(record)
        original = grid.at[source, (base, level)]
        if original != grid.at[source, (base, level + 1)]:
            raise ValueError("Expected an identical adjacent pair")
        row = dict(source=source, base=base, level=level, status="abstain")
        alternative = propose(dict(row, original=original), grid)
        if alternative:
            row.update(status="cached_retry", anchor=original, edited=alternative[1])
        yield row


def proposal_origin(row, grid):
    """Distinguish selection from editing using the generator cache before scoring."""
    if row["status"] == "cached_retry":
        return "donor"
    source = row["source"]
    if row["edited"] == grid.at[source, (row["donor"], row["donor_level"])]:
        return "donor"
    if row["edited"] in grid.loc[source].values:
        return "other_cached"
    return "new_to_source"


def prepare():
    from repair_by_correction import SEED, development_inputs, packets

    sources, attempts, eligible, grid = development_inputs()
    _, key = packets(attempts, sources, random.Random(SEED + 1))
    selected = {attempt_id(r) for r in key.values()}
    if not key or len(selected) * 2 != len(key):
        raise ValueError("Review sample contains repeated attempts")
    if len({attempt_id(r) for r in attempts}) != len(attempts):
        raise ValueError("Repeated attempt ID")
    retries = list(cached_retry(attempts, grid))
    pairs = [r for r in attempts if r["status"] != "abstain"]
    retry_pairs = [r for r in retries if r["status"] != "abstain"]
    jobs = {}
    for row in pairs + retry_pairs:
        row["origin"] = proposal_origin(row, grid)
        src = sources.loc[row["source"]]
        for side in SIDES:
            # Project only the three fields the verifier is permitted to see.
            chat = verifier.messages(src.input, src.context, row[side])
            jobs[verifier.digest(chat)] = chat
    print(f"Development sources {eligible}, attempts {len(attempts)}, C3 proposals {len(pairs)}, "
          f"cached retries {len(retry_pairs)}, "
          f"review sample {len(selected)}, unique single-answer prompts {len(jobs)}", flush=True)
    return sources, attempts, retries, key, jobs


def run_jobs(jobs, backend, settings, work):
    """Resume only identical prompts under the same inference settings."""
    results = {}
    folder = work / "cache" / verifier.digest(settings)
    size = settings.get("batch_size", 1)
    ordered = sorted(jobs, key=lambda t: (len(jobs[t][1]["content"]), t))
    for i in range(0, len(ordered), size):
        block = ordered[i:i + size]
        path = folder / (verifier.digest(block) + ".json")
        if path.exists():
            saved = json.loads(path.read_text(encoding="utf8"))
            if saved["prompts"] != block or saved["settings"] != settings:
                raise ValueError("Wrong cached prompts or verifier")
            outputs = saved["outputs"]
        else:
            if backend is None:
                raise FileNotFoundError(f"Missing inference batch for replay: {path}")
            outputs = backend([jobs[t] for t in block])
            if len(outputs) != len(block):
                raise ValueError("Incomplete inference batch")
            write_json(path, dict(prompts=block, settings=settings, outputs=outputs))
        results.update(zip(block, outputs, strict=True))
        if i % (5 * size) == 0 or len(results) == len(jobs):
            print(f"Checked {len(results)}/{len(jobs)} prompts", flush=True)
    return results


def controls(backend, settings, work, examples=False):
    """Report each step of the decision, including false alarms and evidence errors."""
    jobs, expected = {}, {}
    for name, passage, question, good, bad, sentence in CONTROLS:
        for side, answer in zip(SIDES, (good, bad)):
            chat = verifier.messages(question, passage, answer, examples=examples)
            token = verifier.digest(chat)
            jobs[token] = chat
            expected[token] = (name, side, good, answer, passage, sentence)
    outputs = run_jobs(jobs, backend, settings, work)
    rows = []
    for token, prediction in outputs.items():
        name, side, good, answer, passage, sentence = expected[token]
        parsed = verifier.parse(prediction["raw"], passage, answer)
        desired = "keep" if side == "anchor" else "correct"
        quote_ok = parsed["quote"] == verifier.sentences(passage)[sentence - 1]
        exact = side == "anchor" or parsed["correction"].strip().casefold() == good.casefold()
        rows.append(dict(example=name, version=side, expected=desired, actual=parsed["decision"],
                         evidence_ok=quote_ok, passed=parsed["decision"] == desired and quote_ok and exact))
    print("Constructed control checks", sum(r["passed"] for r in rows), "/", len(rows))
    return sorted(rows, key=lambda r: (r["example"], r["version"]))


def write_csv(path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf8") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def judge(sources, attempts, key, outputs):
    from repair_by_correction import evaluate

    selected = {attempt_id(r) for r in key.values()}
    rows, decisions = [], {}
    for record in attempts:
        identity = attempt_id(record)
        row = dict(record, in_sample=identity in selected, outcome="no_edit")
        rows.append(row)
        if record["status"] == "abstain":
            continue
        src = sources.loc[row["source"]]
        for side in SIDES:
            token = verifier.digest(verifier.messages(src.input, src.context, record[side]))
            parsed = verifier.parse(outputs[token]["raw"], src.context, record[side])
            status = evaluate(parsed, dict(record, kind=side, passage=src.context))
            decisions[identity, side] = parsed
            row[side + "_check"] = dict(prompt=token, status=status, **parsed)
        a, b = row["anchor_check"], row["edited_check"]
        if any(d["reason"] not in ("ok", "uncertain") for d in (a, b)):
            row["outcome"] = "invalid_response"
        elif "unclear" in (a["decision"], b["decision"]):
            row["outcome"] = "unclear"
        elif a["status"] != "kept":
            row["outcome"] = "anchor_corrected"
        elif b["status"] == "recovered":
            row["outcome"] = "provisional_pass"
        else:
            row["outcome"] = b["status"]
    # Same opaque IDs as the human forms. Keep all keys and model judgments private.
    sample = {code: dict(id=code, **decisions[attempt_id(r), r["kind"]])
              for code, r in key.items()}
    return rows, sample


def aggregate(rows):
    for base in sorted({r["base"] for r in rows}):
        group = [r for r in rows if r["base"] == base]
        outcomes = Counter(r["outcome"] for r in group)
        counts = {k: outcomes[k] for k in ("no_edit", "invalid_response", "unclear",
                  "anchor_corrected", "missed_edit", "different_correction", "provisional_pass")}
        if sum(counts.values()) != len(group):
            raise ValueError("Unaccounted outcome")
        yield dict(setting=base, attempts=len(group), **counts,
                   sample_pairs=sum(r["in_sample"] for r in group),
                   sample_pass=sum(r["in_sample"] and r["outcome"] == "provisional_pass" for r in group))


def score_coverage(sources, methods):
    """After verification, count complete E1 score matches. Never impute missing scores."""
    import numpy as np
    import pandas as pd

    e1 = ROOT / "data/interim/e1"
    texts = pd.read_parquet(e1 / "texts.parquet")
    # These are precisely the input fields of the E1 cache key.
    lookup = {(r.input, r.reference, r.prediction): r.text_id for r in texts.itertuples()}
    if len(lookup) != len(texts) or not texts.text_id.is_unique:
        raise ValueError("Ambiguous E1 cache keys")
    manifest = pd.read_csv(e1 / "scores/manifest.csv")
    expected = set(pd.read_csv(ROOT / "results/e1/rhum.csv").key)
    if set(manifest.key) != expected or len(manifest) != len(expected):
        raise ValueError("Incomplete E1 suite")
    complete = set(texts.text_id)
    for path in manifest.file:
        scores = pd.read_parquet(e1 / "scores" / path, columns=["text_id", "score"])
        if not scores.text_id.is_unique:
            raise ValueError("Ambiguous score lookup")
        complete.intersection_update(scores.loc[np.isfinite(scores.score), "text_id"])
    coverage = []
    for method, rows in methods.items():
        proposals = [r for r in rows if r["outcome"] != "no_edit"]
        for row in proposals:
            src = sources.loc[row["source"]]
            ids = [lookup.get((src.input, src.reference, row[side])) for side in SIDES]
            row["e1_ready"] = all(i in complete for i in ids)
        for origin in ("all", "donor", "other_cached", "new_to_source"):
            group = [r for r in proposals if origin == "all" or r["origin"] == origin]
            passed = [r for r in group if r["outcome"] == "provisional_pass"]
            coverage.append(dict(method=method, origin=origin, configs=len(expected),
                                 proposed=len(group), distinct_sources=len({r["source"] for r in group}),
                                 distinct_pairs=len({(r["source"], r["anchor"], r["edited"]) for r in group}),
                                 ready=sum(r["e1_ready"] for r in group), passed=len(passed),
                                 passed_sources=len({r["source"] for r in passed}),
                                 ready_and_passed=sum(r["e1_ready"] for r in passed)))
    return coverage


def paired_counts(c3, retry):
    """Include skipped and failed attempts on both sides, even if only one side proposed."""
    if [attempt_id(r) for r in c3] != [attempt_id(r) for r in retry]:
        raise ValueError("Unmatched attempts")
    counts = Counter()
    labels = {(True, True): "both", (True, False): "only_c3",
              (False, True): "only_retry", (False, False): "neither"}
    for a, b in zip(c3, retry):
        a_pass, b_pass = (row["outcome"] == "provisional_pass" for row in (a, b))
        counts[labels[a_pass, b_pass]] += 1
    return {k: counts[k] for k in ("both", "only_c3", "only_retry", "neither")}


def compare_human(forms, key, sample):
    """Descriptive agreement on the same versions. Two editors see different answers."""
    from repair_by_correction import score

    human = score(forms, key)
    auto = score([[sample[k] for k in key if key[k]["editor"] == i] for i in (0, 1)], key)
    decisions = {r["id"]: r["decision"] for form in forms for r in form}
    comparable = [k for k, v in sample.items() if v["reason"] in ("ok", "uncertain")]
    return dict(answers=len(key), valid_auto_answers=len(comparable),
                same_decision=sum(sample[k]["decision"] == decisions[k] for k in comparable),
                pairs=len(human), both_pass=sum(human[i]["pass"] and auto[i]["pass"] for i in human),
                only_human=sum(human[i]["pass"] and not auto[i]["pass"] for i in human),
                only_auto=sum(not human[i]["pass"] and auto[i]["pass"] for i in human),
                neither_pass=sum(not human[i]["pass"] and not auto[i]["pass"] for i in human))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--device", choices=("auto", "cuda", "cpu"), default="auto")
    parser.add_argument("--batch-size", type=int, default=4)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--prepare-only", action="store_true")
    mode.add_argument("--check-examples", action="store_true",
                      help="Test a prompt with demonstrations on constructed controls alone.")
    mode.add_argument("--replay", action="store_true",
                      help="Recompute summaries using only the last run's settings and cached outputs.")
    mode.add_argument("--human", type=Path, nargs=2, metavar=("EDITOR1", "EDITOR2"))
    args = parser.parse_args()
    if args.batch_size < 1:
        parser.error("Batch size must be positive")
    if not (args.prepare_only or args.human or args.replay):
        import torch  # initialize before pandas on Windows
        import transformers
    if not args.check_examples:
        sources, attempts, retries, key, jobs = prepare()
        if args.prepare_only:
            return
        signature = verifier.digest([attempts, retries, key, sorted(jobs)])
    if args.human:
        saved = json.loads((WORK / "sample.json").read_text(encoding="utf8"))
        if saved["signature"] != signature:
            raise ValueError("Regenerate the automatic run for these inputs")
        comparison = compare_human([json.loads(p.read_text(encoding="utf-8-sig")) for p in args.human],
                                   key, saved["responses"])
        write_json(WORK / "agreement.json", comparison)
        print(comparison)
        return
    if args.replay:
        saved = json.loads((WORK / "manifest.json").read_text(encoding="utf8"))
        if saved["signature"] != signature:
            raise ValueError("Inputs changed since the last run")
        settings = saved["settings"]
        backend = None
    else:
        backend = verifier.LocalVerifier(args.device)
        settings = dict(model=verifier.MODEL, revision=verifier.REVISION, weights=verifier.WEIGHTS,
                        seed=verifier.SEED, max_new_tokens=verifier.MAX_NEW, sampling=False,
                        batch_size=args.batch_size, device=backend.device, dtype=str(backend.model.dtype),
                        torch=str(torch.__version__),
                        transformers=transformers.__version__, python=sys.version.split()[0])
    diagnostics = controls(backend, settings, WORK, examples=args.check_examples)
    if args.check_examples:
        write_csv(SUMMARY.with_name("c3_controls_examples.csv"), diagnostics)
        return
    predictions = run_jobs(jobs, backend, settings, WORK)
    rows, sample = judge(sources, attempts, key, predictions)
    baseline, _ = judge(sources, retries, {}, predictions)
    totals = []
    for method, group in (("c3", rows), ("cached_retry", baseline)):
        print(method, "outcomes", dict(Counter(r["outcome"] for r in group)))
        for result in aggregate(group):
            if method == "cached_retry":
                # Only C3 versions are shown to human editors.
                result.update(sample_pairs=None, sample_pass=None)
            totals.append(dict(method=method, **result))
    print("Paired screening counts", paired_counts(rows, baseline))
    print("Sample outcomes", dict(Counter(r["outcome"] for r in rows if r["in_sample"])))
    checks = [r[s + "_check"] for r in rows if "anchor_check" in r for s in SIDES]
    print("Single-answer checks", dict(Counter(r["status"] for r in checks)))
    print("Response diagnostics", dict(Counter(r["reason"] for r in checks)))
    coverage = score_coverage(sources, {"c3": rows, "cached_retry": baseline})
    write_json(WORK / "decisions.json", rows)
    write_json(WORK / "baseline.json", baseline)
    write_json(WORK / "sample.json", dict(signature=signature, responses=sample))
    manifest = dict(settings=settings, signature=signature, prompts=len(jobs),
                    input_tokens=sum(p["input_tokens"] for p in predictions.values()),
                    output_tokens=sum(p["output_tokens"] for p in predictions.values()))
    write_json(WORK / "manifest.json", manifest)
    print(manifest)
    write_csv(SUMMARY.with_name("c3_controls.csv"), diagnostics)
    write_csv(SUMMARY, totals)
    print("E1 coverage", [r for r in coverage if r["proposed"]])
    write_csv(SUMMARY.with_name("c3_score_coverage.csv"), coverage)


if __name__ == "__main__":
    main()
