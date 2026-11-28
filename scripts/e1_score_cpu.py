"""E1 step 4 (CPU part): score every unique text with the 16 BLEU / chrF / ROUGE / METEOR configs.

Resumable: configs already in data/interim/e1/scores/manifest.csv are skipped.
Run: uv run --project envs/eval-torch python -I scripts/e1_score_cpu.py [--families bleu chrf] [--limit N]
"""
from __future__ import annotations

import argparse
import sys
import time

import pandas as pd

from mcaudit.metrics import CPU_FAMILIES, check_against_compute, configs, cpu_scorers
from mcaudit.store import E1_DIR, done_keys, save_scores


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--families", nargs="+", default=CPU_FAMILIES, choices=CPU_FAMILIES)
    ap.add_argument("--limit", type=int, default=None, help="score only the first N texts (smoke test; not saved)")
    args = ap.parse_args()

    texts = pd.read_parquet(E1_DIR / "texts.parquet")
    if args.limit:
        texts = texts.head(args.limit)
    refs, preds = texts["reference"].tolist(), texts["prediction"].tolist()

    scorers = cpu_scorers()
    sample = texts.sample(min(60, len(texts)), random_state=0)
    worst = check_against_compute(scorers, sample["reference"].tolist(), sample["prediction"].tolist())
    print(f"_compute vs compute, max abs diff over {len(sample)} texts x 16 configs: {worst:.2e}")
    if worst > 1e-9:
        print("STOP: fast path differs from evaluate's compute()")
        return 1

    done = done_keys()
    for fam, kw, key in configs(args.families):
        if key in done and not args.limit:
            print(f"skip (done) {key}")
            continue
        t0 = time.time()
        scores = scorers[fam](refs, preds, kw)
        print(f"{key}: {len(scores):,} texts in {time.time() - t0:.0f}s")
        if not args.limit:
            save_scores(key, texts["text_id"].tolist(), [float(s) for s in scores], runner="e1_score_cpu")
    return 0


if __name__ == "__main__":
    sys.exit(main())
