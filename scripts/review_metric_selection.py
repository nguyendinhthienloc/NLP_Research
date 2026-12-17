"""Describe in-sample selection gaps from X6. No model calls or file writes.

Run with Python 3.10+ from any directory. A smaller gap is better. This
reuses the pooled human target and the stored X6 tie convention. It does
not estimate out-of-sample performance or uncertainty.
"""
import csv
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] / "results"


def read_rows(name):
    with (ROOT / name).open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def main():
    mocha = {r["key"]: float(r["r_hum_ours"]) for r in read_rows("e1/rhum.csv")}
    rose = {}
    for row in read_rows("revision/rev2_rose_per_config.csv"):
        key, score = row["config"], float(row["r_hum"])
        if rose.setdefault(key, score) != score:
            raise ValueError(f"Inconsistent RoSE human correlation for {key}")
    choices = {}
    for row in read_rows("revised_x/x6_decision_stability.csv"):
        key = row["dataset"], row["set"], row["estimator"]
        if key in choices:
            raise ValueError(f"Repeated X6 row for {key}")
        choices[key] = row
    print("dataset setting pooled_gap strat_gap strat_result")
    for dataset, scores in [("MOCHA", mocha), ("RoSE", rose)]:
        settings = sorted({s for d, s, _ in choices if d == dataset})
        if len(settings) != 6 or len(scores) != {"MOCHA": 28, "RoSE": 12}[dataset]:
            raise ValueError(f"Unexpected suite or setting count for {dataset}")
        best = max(scores.values())
        counts = Counter()
        for setting in settings:
            pooled, strat = [choices[dataset, setting, e] for e in ("pooled", "strat")]
            for row in (pooled, strat):
                if scores[row["hum_top1_metric"]] != best:
                    raise ValueError(f"X6 human winner mismatch for {setting}")
            p, s = [best - scores[row["top1_metric"]] for row in (pooled, strat)]
            outcome = "smaller" if s < p else "larger" if s > p else "equal"
            counts[outcome] += 1
            print(dataset, setting, f"{p:.4f}", f"{s:.4f}", outcome)
        print(dataset, {label: counts[label] for label in ("smaller", "equal", "larger")})


if __name__ == "__main__":
    main()
