"""Chặng 1C: 100% Zero-Leakage PPI++ on Real SEAHORSE Vietnamese (N=4,887).

Uses a strictly held-out, independent character n-gram proxy (`char_f1_4`, dropping the entire
character n-gram family from the evaluated metric set — ZERO contact with human scores `h`),
and reports `proxy_only`, `human_only`, `ppi`, and `ppipp` across n in {20, 50, 100, 200} (R=200).

Run: uv run --project envs/eval-torch python -I scripts/e5_zero_leakage_ppi.py
"""
from __future__ import annotations

import re
import sys
from collections import Counter

import numpy as np
import pandas as pd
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
_UNICODE_ESC_RE = re.compile(r"\\u([0-9a-fA-F]{4})")


def _unescape_vi(text: str) -> str:
    s = str(text)
    if "\\u" in s:
        s = _UNICODE_ESC_RE.sub(lambda m: chr(int(m.group(1), 16)), s)
    return s


def _to_binary(series: pd.Series) -> pd.Series:
    s = series.astype(str).str.strip().str.lower()
    return s.map({"yes": 1.0, "1": 1.0, "1.0": 1.0, "true": 1.0, "no": 0.0, "0": 0.0, "0.0": 0.0, "false": 0.0})


def _jaccard(refs: list[str], preds: list[str], tok_fn) -> np.ndarray:
    return np.array(
        [len(set(tok_fn(r)) & set(tok_fn(p))) / max(1, len(set(tok_fn(r)) | set(tok_fn(p)))) for r, p in zip(refs, preds)],
        dtype=float,
    )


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


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    raw = pd.read_parquet(CACHE_PATH)
    raw["summary"] = raw["summary"].map(lambda x: _unescape_vi(x) if pd.notna(x) else x)

    ref_df = (
        raw[raw["model"].astype(str).str.lower() == "reference"][["gem_id", "summary"]]
        .dropna(subset=["summary"])
        .drop_duplicates(subset=["gem_id"])
        .rename(columns={"summary": "reference"})
    )
    sys_df = raw[raw["model"].astype(str).str.lower() != "reference"].copy()
    sys_df["q4"] = _to_binary(sys_df["question4"])
    sys_df["q5"] = _to_binary(sys_df["question5"])
    sys_df = sys_df.dropna(subset=["summary", "q4", "q5"]).drop_duplicates(subset=["gem_id", "model"])
    df = sys_df.merge(ref_df, on="gem_id", how="inner")
    h = (0.5 * (df["q4"] + df["q5"])).to_numpy()
    refs = df["reference"].astype(str).tolist()
    preds = df["summary"].astype(str).tolist()

    # Independent held-out proxy: char_f1_4 (ZERO contact with h; all char_f1_* excluded from M_eval)
    proxy = _char_f1(refs, preds, 4)
    proxy_rho = float(spearmanr(proxy, h)[0])

    vi_r = rouge_vi_scores(refs, preds, ("rouge1", "rouge2", "rouge4", "rougeL"))
    asc_r = rouge_default_ascii_scores(refs, preds, ("rouge1", "rouge2", "rouge4", "rougeL"))
    M_eval = np.column_stack(
        [
            vi_r["rouge1"],
            vi_r["rouge2"],
            vi_r["rouge4"],
            vi_r["rougeL"],
            asc_r["rouge1"],
            asc_r["rouge2"],
            asc_r["rouge4"],
            asc_r["rougeL"],
            _jaccard(refs, preds, vi_syllable_tokenize),
            _jaccard(refs, preds, ascii_default_tokenize),
            _len_ratio(refs, preds),
        ]
    )

    print(f"SEAHORSE VI 100% Zero-Leakage PPI++ (N={len(df)}, K={M_eval.shape[1]}, held-out char_f1_4 proxy-human rho={proxy_rho:.3f})")
    res = simulate_ppi_budgets(M_eval, proxy, h, budgets=(20, 50, 100, 200), R=200, seed=20261212)
    ppi_df = pd.DataFrame(res["summary_rows"])
    ppi_df.to_csv(OUT_DIR / "seahorse_vi_ppi_zero_leakage.csv", index=False)
    print(ppi_df[["n", "method", "rmse_mean", "mc_mean", "ci95_coverage", "ci95_width_mean", "lambda_mean"]].to_string(index=False))

    md = [
        "# E5 Chặng 1C: 100% Zero-Leakage PPI++ on Real SEAHORSE Vietnamese",
        "",
        f"N = {len(df)} real Vietnamese system summaries; K = {M_eval.shape[1]} evaluated metrics (entire character n-gram family held out); proxy = `char_f1_4` (proxy-human ρ = {proxy_rho:.3f}, zero contact with `h`), R = 200 draws.",
        "",
        ppi_df[["n", "method", "rmse_mean", "mc_mean", "ci95_coverage", "ci95_width_mean", "lambda_mean"]].to_markdown(index=False, floatfmt=".4f"),
    ]
    (OUT_DIR / "seahorse_vi_zero_leakage_summary.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
