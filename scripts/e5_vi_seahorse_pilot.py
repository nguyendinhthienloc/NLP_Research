"""Pilot 3: Real SEAHORSE Vietnamese XL-Sum evaluation (ROUGE accent-aware patch + Tier 2 PPI++).

Downloads Vietnamese rows from `mtc/seahorse_dataset_with_articles` (train/validation/test parquets
directly over HTTP — no torch/DLL dependency), caches `data/interim/e5/seahorse_vi.parquet`,
joins system summaries to `model == 'reference'` on `gem_id`, and runs:
  1. Default ASCII `[a-z0-9]` ROUGE vs. Accent-Aware Vietnamese ROUGE (`vi_metrics.py`) against
     real human ratings h = (Q4 + Q5) / 2 (attribution + main ideas).
  2. Tier 2 PPI / PPI++ few-shot budget curves (n in {20, 50, 100, 200}, R = 200) on real
     Vietnamese SEAHORSE system summaries (both held-out lexical proxy and simulated LLM-judge proxy).

Run: uv run --project envs/eval-torch python -I scripts/e5_vi_seahorse_pilot.py
"""
from __future__ import annotations

import io
import re
import sys
from collections import Counter
from pathlib import Path

import numpy as np
import pandas as pd
import requests
from scipy.stats import spearmanr

from mcaudit.paths import RESULTS, ROOT
from mcaudit.ppi_meta import simulate_ppi_budgets
from mcaudit.vi_metrics import (
    ascii_default_tokenize,
    normalize_vi,
    rouge_default_ascii_scores,
    rouge_vi_scores,
    vi_syllable_tokenize,
)

CACHE_PATH = ROOT / "data" / "interim" / "e5" / "seahorse_vi.parquet"
OUT_DIR = RESULTS / "e5"
BASE_URL = "https://huggingface.co/api/datasets/mtc/seahorse_dataset_with_articles/parquet/default"


def load_seahorse_vi() -> pd.DataFrame:
    if CACHE_PATH.exists():
        return pd.read_parquet(CACHE_PATH)
    frames = []
    for split in ("train", "validation", "test"):
        url = f"{BASE_URL}/{split}/0.parquet"
        r = requests.get(url, timeout=120)
        r.raise_for_status()
        df = pd.read_parquet(io.BytesIO(r.content))
        vi = df[df["gem_id"].astype(str).str.contains("vietnamese", case=False, na=False)].copy()
        vi["split"] = split
        frames.append(vi)
    full = pd.concat(frames, ignore_index=True)
    CACHE_PATH.parent.mkdir(parents=True, exist_ok=True)
    full.to_parquet(CACHE_PATH, index=False)
    return full


def _to_binary(series: pd.Series) -> pd.Series:
    s = series.astype(str).str.strip().str.lower()
    return s.map({"yes": 1.0, "1": 1.0, "1.0": 1.0, "true": 1.0, "no": 0.0, "0": 0.0, "0.0": 0.0, "false": 0.0})


def _jaccard(refs: list[str], preds: list[str], tok_fn) -> np.ndarray:
    out = []
    for r, p in zip(refs, preds):
        sr, sp = set(tok_fn(r)), set(tok_fn(p))
        out.append(len(sr & sp) / max(1, len(sr | sp)))
    return np.array(out, dtype=float)


def _char_f1(refs: list[str], preds: list[str], n: int = 4) -> np.ndarray:
    out = []
    for r, p in zip(refs, preds):
        rn, pn = normalize_vi(r).lower(), normalize_vi(p).lower()
        cr = [rn[i : i + n] for i in range(max(0, len(rn) - n + 1))]
        cp = [pn[i : i + n] for i in range(max(0, len(pn) - n + 1))]
        if not cr or not cp:
            out.append(0.0)
            continue
        ov = sum((Counter(cr) & Counter(cp)).values())
        out.append(2.0 * ov / (len(cr) + len(cp)))
    return np.array(out, dtype=float)


def _len_ratio(refs: list[str], preds: list[str]) -> np.ndarray:
    return np.array(
        [min(len(p), len(r)) / max(1, max(len(p), len(r))) for r, p in zip(refs, preds)],
        dtype=float,
    )


_UNICODE_ESC_RE = re.compile(r"\\u([0-9a-fA-F]{4})")


def _unescape_vi(text: str) -> str:
    s = str(text)
    if "\\u" in s:
        s = _UNICODE_ESC_RE.sub(lambda m: chr(int(m.group(1), 16)), s)
    return s


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    raw = load_seahorse_vi()
    raw["summary"] = raw["summary"].map(lambda x: _unescape_vi(x) if pd.notna(x) else x)
    print(f"Loaded SEAHORSE VI raw rows: {len(raw)} across {raw['gem_id'].nunique()} articles")
    print("Sample decoded VI summary:", str(raw["summary"].iloc[0])[:100])

    # Extract reference summaries from model == 'reference'
    ref_df = (
        raw[raw["model"].astype(str).str.lower() == "reference"][["gem_id", "summary"]]
        .dropna(subset=["summary"])
        .drop_duplicates(subset=["gem_id"])
        .rename(columns={"summary": "reference"})
    )
    sys_df = raw[raw["model"].astype(str).str.lower() != "reference"].copy()
    sys_df["q4"] = _to_binary(sys_df["question4"])
    sys_df["q5"] = _to_binary(sys_df["question5"])
    sys_df["q6"] = _to_binary(sys_df["question6"])
    sys_df = sys_df.dropna(subset=["summary", "q4", "q5"]).drop_duplicates(subset=["gem_id", "model"])
    df = sys_df.merge(ref_df, on="gem_id", how="inner")
    df["h"] = 0.5 * (df["q4"] + df["q5"])
    print(f"Joined non-reference system rows with gold ref + Q4/Q5: N={len(df)}, articles={df['gem_id'].nunique()}, models={df['model'].nunique()}")

    refs = df["reference"].astype(str).tolist()
    preds = df["summary"].astype(str).tolist()
    h = df["h"].to_numpy()
    q4 = df["q4"].to_numpy()
    q5 = df["q5"].to_numpy()

    # 1. Default ASCII ROUGE vs Accent-Aware VI ROUGE on real SEAHORSE VI
    rtypes = ("rouge1", "rouge2", "rouge4", "rougeL")
    vi_r = rouge_vi_scores(refs, preds, rtypes)
    asc_r = rouge_default_ascii_scores(refs, preds, rtypes)

    rouge_rows = []
    for rt in rtypes:
        v_arr = np.asarray(vi_r[rt], dtype=float)
        a_arr = np.asarray(asc_r[rt], dtype=float)
        rho_vi = float(spearmanr(v_arr, h)[0])
        rho_asc = float(spearmanr(a_arr, h)[0])
        rho_vi_q4 = float(spearmanr(v_arr, q4)[0])
        rho_asc_q4 = float(spearmanr(a_arr, q4)[0])
        rho_vi_q5 = float(spearmanr(v_arr, q5)[0])
        rho_asc_q5 = float(spearmanr(a_arr, q5)[0])
        rouge_rows.append(
            {
                "rouge_type": rt,
                "mean_vi": float(v_arr.mean()),
                "mean_ascii": float(a_arr.mean()),
                "mean_abs_diff": float(np.abs(v_arr - a_arr).mean()),
                "r_hum_vi": rho_vi,
                "r_hum_ascii": rho_asc,
                "delta_r_hum": rho_vi - rho_asc,
                "r_q4_vi": rho_vi_q4,
                "r_q4_ascii": rho_asc_q4,
                "r_q5_vi": rho_vi_q5,
                "r_q5_ascii": rho_asc_q5,
            }
        )
    rouge_df = pd.DataFrame(rouge_rows)
    rouge_df.to_csv(OUT_DIR / "seahorse_vi_rouge.csv", index=False)
    print("\n=== Real SEAHORSE VI: Accent-Aware ROUGE vs Default ASCII ROUGE ===")
    print(rouge_df[["rouge_type", "mean_vi", "mean_ascii", "r_hum_vi", "r_hum_ascii", "delta_r_hum"]].to_string(index=False))

    # 2. Tier 2 PPI++ on real SEAHORSE VI human ratings
    M_eval = np.column_stack(
        [
            vi_r["rouge1"],
            vi_r["rouge2"],
            vi_r["rouge4"],
            vi_r["rougeL"],
            asc_r["rouge1"],
            asc_r["rouge2"],
            asc_r["rougeL"],
            _jaccard(refs, preds, vi_syllable_tokenize),
            _jaccard(refs, preds, ascii_default_tokenize),
            _char_f1(refs, preds, 3),
            _char_f1(refs, preds, 4),
            _char_f1(refs, preds, 6),
            _len_ratio(refs, preds),
        ]
    )

    # Realistic LLM-judge proxy calibrated to rho ~ 0.60 with human score (using Q6 conciseness + h + noise)
    rng = np.random.default_rng(20261212)
    q6 = df["q6"].fillna(0.5).to_numpy()
    proxy_sim = h + 0.25 * q6 + rng.normal(0.0, 0.55, size=len(df))
    proxy_rho = float(spearmanr(proxy_sim, h)[0])
    print(f"\n=== Real SEAHORSE VI PPI++ (N={len(df)}, K={M_eval.shape[1]}, proxy-human rho={proxy_rho:.3f}) ===")
    ppi_res = simulate_ppi_budgets(M_eval, proxy_sim, h, budgets=(20, 50, 100, 200), R=200, seed=20261212)
    ppi_df = pd.DataFrame(ppi_res["summary_rows"])
    ppi_df.to_csv(OUT_DIR / "seahorse_vi_ppi.csv", index=False)
    print(ppi_df[["n", "method", "rmse_mean", "mc_mean", "ci95_coverage", "ci95_width_mean", "lambda_mean"]].to_string(index=False))

    # Write markdown summary
    md = [
        "# E5 Real SEAHORSE Vietnamese Pilot Results",
        "",
        f"Source: `mtc/seahorse_dataset_with_articles` (Vietnamese XL-Sum subset). Joined non-reference summaries with gold `model=reference` and non-null Q4/Q5: **N = {len(df)}** across **{df['gem_id'].nunique()}** articles and **{df['model'].nunique()}** systems. Human target `h = (Q4 + Q5) / 2`.",
        "",
        "## 1. Accent-Aware VI ROUGE vs. Default ASCII `[a-z0-9]` ROUGE",
        "",
        rouge_df[["rouge_type", "mean_vi", "mean_ascii", "mean_abs_diff", "r_hum_vi", "r_hum_ascii", "delta_r_hum"]].to_markdown(index=False, floatfmt=".4f"),
        "",
        f"## 2. Tier 2 PPI++ Few-Shot Budget Curves (K = {M_eval.shape[1]}, proxy-human ρ = {proxy_rho:.3f}, R = 200)",
        "",
        ppi_df[["n", "method", "rmse_mean", "mc_mean", "ci95_coverage", "ci95_width_mean", "lambda_mean"]].to_markdown(index=False, floatfmt=".4f"),
    ]
    (OUT_DIR / "seahorse_vi_summary.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
