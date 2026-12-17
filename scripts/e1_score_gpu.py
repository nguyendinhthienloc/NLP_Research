"""E1 step 4 (GPU part): BERTScore (4 configs) and COMET (4 configs) on data/interim/e1/texts.parquet.

Designed for Colab (or any CUDA machine). Resumable via the scores manifest, and it saves after
every config, so a disconnect loses at most one config. BLEURT runs separately (scripts/e1_score_bleurt.py).

Colab:  see notebooks/e1_colab.md.   Local:  uv sync --project envs/eval-torch --extra gpu
Run:    python scripts/e1_score_gpu.py [--families bertscore comet] [--limit N] [--batch 64]
"""
from __future__ import annotations

# Windows: torch must load before pyarrow/pandas, or c10.dll fails to initialise (WinError 1114).
import torch  # noqa: F401,I001  (keep first)

import argparse
import os
import sys
import time

import pandas as pd

from mcaudit.metrics import configs
from mcaudit.store import E1_DIR, done_keys, save_scores

# Baseline key -> COMET hub name
COMET_HUB = {
    "Unbabel/wmt22-comet-da": "Unbabel/wmt22-comet-da",
    "eamt22-cometinho-da": "Unbabel/eamt22-cometinho-da",
    "Unbabel/wmt20-comet-da": "Unbabel/wmt20-comet-da",
    "Unbabel/wmt20-comet-qe-da": "Unbabel/wmt20-comet-qe-da",
}


def bertscore(refs, preds, kw, batch):
    from bert_score import BERTScorer

    scorer = BERTScorer(lang=kw["lang"], model_type=kw["model_type"], num_layers=kw["num_layers"],
                        rescale_with_baseline=kw["rescale_with_baseline"], device="cuda", batch_size=batch)
    print(f"  model={scorer.model_type} layer={scorer.num_layers}")
    _, _, f1 = scorer.score(preds, refs)
    return f1.tolist(), f"{scorer.model_type}|L{scorer.num_layers}"


def comet(refs, preds, srcs, kw, batch):
    from comet import download_model, load_from_checkpoint

    model = load_from_checkpoint(download_model(COMET_HUB[kw["model_name"]]))
    data = [{"src": s, "mt": p, "ref": r} for s, p, r in zip(srcs, preds, refs)]
    extra = {"num_workers": 0} if os.name == "nt" else {}  # Windows: no DataLoader worker processes
    out = model.predict(data, batch_size=batch, gpus=1, progress_bar=False, **extra)
    return list(out.scores), COMET_HUB[kw["model_name"]]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--families", nargs="+", default=["bertscore", "comet"], choices=["bertscore", "comet"])
    ap.add_argument("--limit", type=int, default=None, help="smoke test on the first N texts; nothing saved")
    ap.add_argument("--batch", type=int, default=64)
    args = ap.parse_args()

    texts = pd.read_parquet(E1_DIR / "texts.parquet")
    if args.limit:
        texts = texts.head(args.limit)
    refs, preds, srcs = texts["reference"].tolist(), texts["prediction"].tolist(), texts["input"].tolist()
    done = done_keys()
    for fam, kw, key in configs(args.families):
        if key in done and not args.limit:
            print(f"skip (done) {key}")
            continue
        t0 = time.time()
        if fam == "bertscore":
            scores, model = bertscore(refs, preds, kw, args.batch)
        else:
            scores, model = comet(refs, preds, srcs, kw, args.batch)
        print(f"{key}: {len(scores):,} texts in {time.time() - t0:.0f}s ({model})")
        if not args.limit:
            save_scores(key, texts["text_id"].tolist(), [float(s) for s in scores], runner=f"e1_score_gpu:{model}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
