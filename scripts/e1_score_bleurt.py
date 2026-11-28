"""E1 step 4 (BLEURT): the 4 BLEURT checkpoints with Google's original TensorFlow implementation,
matching the baseline. Runs in its own environment (eval-bleurt), normally on Colab, where TensorFlow
and a GPU are available. Checkpoints come from Google's public BLEURT bucket.

Run:  python scripts/e1_score_bleurt.py [--checkpoints BLEURT-20-D12 ...] [--limit N]
"""
from __future__ import annotations

import argparse
import io
import os
import sys
import time
import urllib.request
import zipfile
from pathlib import Path

import pandas as pd

from mcaudit.metrics import configs
from mcaudit.store import E1_DIR, done_keys, save_scores

BUCKET = "https://storage.googleapis.com/bleurt-oss"
URLS = {
    "bleurt-tiny-128": f"{BUCKET}/bleurt-tiny-128.zip",
    "bleurt-base-512": f"{BUCKET}/bleurt-base-512.zip",
    "bleurt-large-512": f"{BUCKET}/bleurt-large-512.zip",
    "BLEURT-20-D12": f"{BUCKET}-21/BLEURT-20-D12.zip",
}
CKPT_DIR = Path(os.environ.get("BLEURT_CACHE", Path.home() / ".cache" / "bleurt"))


def checkpoint_path(name: str) -> Path:
    p = CKPT_DIR / name
    if not p.exists():
        CKPT_DIR.mkdir(parents=True, exist_ok=True)
        print(f"  downloading {URLS[name]}")
        with urllib.request.urlopen(URLS[name]) as r:
            zipfile.ZipFile(io.BytesIO(r.read())).extractall(CKPT_DIR)
    return p


def main() -> int:
    ap = argparse.ArgumentParser()
    names = list(URLS)
    ap.add_argument("--checkpoints", nargs="+", default=names, choices=names)
    ap.add_argument("--limit", type=int, default=None)
    ap.add_argument("--batch", type=int, default=64)
    args = ap.parse_args()

    from bleurt import score as bleurt_score

    texts = pd.read_parquet(E1_DIR / "texts.parquet")
    if args.limit:
        texts = texts.head(args.limit)
    refs, preds = texts["reference"].tolist(), texts["prediction"].tolist()
    done = done_keys()
    for fam, kw, key in configs(["bleurt"]):
        if kw["checkpoint"] not in args.checkpoints or (key in done and not args.limit):
            continue
        t0 = time.time()
        scorer = bleurt_score.BleurtScorer(str(checkpoint_path(kw["checkpoint"])))
        scores = scorer.score(references=refs, candidates=preds, batch_size=args.batch)
        print(f"{key}: {len(scores):,} texts in {time.time() - t0:.0f}s")
        if not args.limit:
            save_scores(key, texts["text_id"].tolist(), [float(s) for s in scores], runner="e1_score_bleurt:tf")
    return 0


if __name__ == "__main__":
    sys.exit(main())
