"""E1 step 4 (BLEURT on GPU): the 4 BLEURT checkpoints via the PyTorch port (lucadiliello/bleurt-pytorch).

Used instead of scripts/e1_score_bleurt.py (TensorFlow) because TensorFlow has no GPU support on native
Windows. The port converts Google's checkpoints; gate G1 (r_syn within 0.05 of the paper's Table 6)
verifies the scores agree with the baseline's TensorFlow run. Logged as a protocol deviation.

Run: uv run --project envs/eval-torch python -I scripts/e1_score_bleurt_torch.py [--limit N] [--batch 128]
"""
from __future__ import annotations

# Windows: torch must load before pyarrow/pandas, or c10.dll fails to initialise (WinError 1114).
import torch  # noqa: I001  (keep first)

import argparse
import sys
import time

import numpy as np
import pandas as pd

from mcaudit.metrics import configs
from mcaudit.store import E1_DIR, done_keys, save_scores

HUB = "lucadiliello/{}"
MAX_LEN = {"bleurt-tiny-128": 128, "bleurt-base-512": 512, "bleurt-large-512": 512, "BLEURT-20-D12": 512}


@torch.inference_mode()
def score(name: str, refs: list[str], preds: list[str], batch: int) -> list[float]:
    from bleurt_pytorch import BleurtForSequenceClassification, BleurtTokenizer

    tok = BleurtTokenizer.from_pretrained(HUB.format(name))
    model = BleurtForSequenceClassification.from_pretrained(HUB.format(name)).eval().to("cuda")
    order = np.argsort([len(r) + len(p) for r, p in zip(refs, preds)])  # length-sorted batches
    out = np.empty(len(refs))
    for i in range(0, len(order), batch):
        idx = order[i:i + batch]
        enc = tok([refs[j] for j in idx], [preds[j] for j in idx], padding="longest", truncation=True,
                  max_length=MAX_LEN[name], return_tensors="pt").to("cuda")
        out[idx] = model(**enc).logits.flatten().float().cpu().numpy()
    del model
    torch.cuda.empty_cache()
    return out.tolist()


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--checkpoints", nargs="+", default=list(MAX_LEN), choices=list(MAX_LEN))
    ap.add_argument("--limit", type=int, default=None, help="smoke test on the first N texts; nothing saved")
    ap.add_argument("--batch", type=int, default=128)
    args = ap.parse_args()

    texts = pd.read_parquet(E1_DIR / "texts.parquet")
    if args.limit:
        texts = texts.head(args.limit)
    refs, preds = texts["reference"].tolist(), texts["prediction"].tolist()
    done = done_keys()
    for _, kw, key in configs(["bleurt"]):
        name = kw["checkpoint"]
        if name not in args.checkpoints or (key in done and not args.limit):
            continue
        t0 = time.time()
        s = score(name, refs, preds, args.batch)
        print(f"{key}: {len(s):,} texts in {time.time() - t0:.0f}s  (first 3: {[round(x, 4) for x in s[:3]]})")
        if not args.limit:
            save_scores(key, texts["text_id"].tolist(), s, runner=f"e1_score_bleurt_torch:{HUB.format(name)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
