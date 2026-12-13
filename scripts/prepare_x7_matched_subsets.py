"""Build deterministic matched 500-item subsets for X7/X8/X9 across MOCHA, SummEval, and SEAHORSE VI,
and compute matched-500 local judge reliability (Qwen2.5-7B, Llama-3.1-8B) for SummEval and SEAHORSE VI.

Run: uv run --project envs/eval-torch python -I scripts/prepare_x7_matched_subsets.py
Outputs:
  data/interim/x7_matched_500/mocha_500.parquet
  data/interim/x7_matched_500/summeval_500.parquet
  data/interim/x7_matched_500/seahorse_vi_500.parquet
  results/revised_x/x7_local_matched500_partial.csv
"""
from __future__ import annotations

import re
import sys

import numpy as np
import pandas as pd
from datasets import load_dataset
from scipy.stats import spearmanr

from mcaudit.paths import RESULTS, ROOT
from mcaudit.store import E1_DIR

SEED_SUBSET = 202612137
N_SUB = 500
SUB_DIR = ROOT / "data" / "interim" / "x7_matched_500"
OUT_DIR = RESULTS / "revised_x"
P2_DIR = RESULTS / "phase2"

_U = re.compile(r"\\u([0-9a-fA-F]{4})")


def _unesc(x: object) -> str:
    s = str(x)
    return _U.sub(lambda m: chr(int(m.group(1), 16)), s) if "\\u" in s else s


def _to_bin(ser: pd.Series) -> pd.Series:
    return ser.astype(str).str.strip().str.lower().map(
        {"yes": 1.0, "1": 1.0, "1.0": 1.0, "true": 1.0, "no": 0.0, "0": 0.0, "0.0": 0.0, "false": 0.0}
    )


def _judge_stats(scores: pd.Series, h: pd.Series) -> dict:
    n_total = len(scores)
    valid_mask = scores.notna()
    s = scores[valid_mask].astype(int)
    hv = h[valid_mask].astype(float)
    n_valid = len(s)
    vc = s.value_counts()
    modal_share = float(vc.iloc[0] / n_valid) if n_valid > 0 else float("nan")
    probs = vc.to_numpy(dtype=float) / max(n_valid, 1)
    norm_ent = float(-(probs * np.log(probs)).sum() / np.log(5.0)) if n_valid > 0 else float("nan")
    rho = float(spearmanr(s, hv)[0]) if n_valid >= 3 and s.nunique() > 1 else float("nan")
    return {
        "n_items": n_total,
        "n_valid": n_valid,
        "parse_fail_pct": 100.0 * (n_total - n_valid) / max(n_total, 1),
        "rho_human": rho,
        "modal_share_pct": 100.0 * modal_share,
        "norm_entropy": norm_ent,
        "mean_score": float(s.mean()) if n_valid > 0 else float("nan"),
    }


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    SUB_DIR.mkdir(parents=True, exist_ok=True)
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(SEED_SUBSET)

    # 1. MOCHA (from human.parquet, N=4,009)
    hum = pd.read_parquet(E1_DIR / "human.parquet").reset_index(drop=True)
    idx_m = np.sort(rng.choice(len(hum), size=N_SUB, replace=False))
    df_m = hum.iloc[idx_m].copy().reset_index(drop=True)
    df_m["item_id"] = "mocha_" + df_m["text_id"].astype(str)
    df_m = df_m.rename(columns={"prediction": "candidate", "score": "h"})
    df_m[["item_id", "text_id", "unit", "constituent", "reference", "candidate", "h"]].to_parquet(
        SUB_DIR / "mocha_500.parquet", index=False
    )
    print(f"Saved mocha_500.parquet ({len(df_m)} rows, {df_m['unit'].nunique()} unique units)")

    # 2. SummEval (from mteb/summeval, N=1,600)
    ds = load_dataset("mteb/summeval", split="test")
    srows = []
    for idx, ex in enumerate(ds):
        ref = ex["human_summaries"][0]
        for j, cand in enumerate(ex["machine_summaries"]):
            h_val = float(np.mean([ex["coherence"][j], ex["consistency"][j], ex["fluency"][j], ex["relevance"][j]]))
            srows.append({"item_id": f"summeval_{idx}_{j}", "article_id": idx, "reference": ref, "candidate": cand, "h": h_val})
    df_s_all = pd.DataFrame(srows)
    idx_s = np.sort(rng.choice(len(df_s_all), size=N_SUB, replace=False))
    df_s = df_s_all.iloc[idx_s].copy().reset_index(drop=True)
    df_s.to_parquet(SUB_DIR / "summeval_500.parquet", index=False)
    print(f"Saved summeval_500.parquet ({len(df_s)} rows, {df_s['article_id'].nunique()} unique articles)")

    # 3. SEAHORSE VI (draw 500 from the exact 1,500-item pool already scored by local judges)
    raw = pd.read_parquet(ROOT / "data" / "interim" / "e5" / "seahorse_vi.parquet")
    raw["summary"] = raw["summary"].map(lambda x: _unesc(x) if pd.notna(x) else x)
    ref_df = raw[raw["model"].astype(str).str.lower() == "reference"][["gem_id", "summary"]].dropna().drop_duplicates("gem_id").rename(columns={"summary": "reference"})
    sys_df = raw[raw["model"].astype(str).str.lower() != "reference"].copy()
    sys_df["q4"] = _to_bin(sys_df["question4"])
    sys_df["q5"] = _to_bin(sys_df["question5"])
    sys_df = sys_df.dropna(subset=["summary", "q4", "q5"]).drop_duplicates(["gem_id", "model"])
    df_vi = sys_df.merge(ref_df, on="gem_id", how="inner")
    df_vi["h"] = 0.5 * (df_vi["q4"] + df_vi["q5"])
    df_vi["item_id"] = df_vi["gem_id"].astype(str) + "__" + df_vi["model"].astype(str)
    df_vi = df_vi.rename(columns={"summary": "candidate"})

    jq_vi = pd.read_parquet(P2_DIR / "judge_qwen25_7b_seahorse_vi.parquet")
    jl_vi = pd.read_parquet(P2_DIR / "judge_llama31_8b_seahorse_vi.parquet")
    common_vi_ids = sorted(set(jq_vi["item_id"]) & set(jl_vi["item_id"]) & set(df_vi["item_id"]))
    df_vi_pool = df_vi[df_vi["item_id"].isin(common_vi_ids)].sort_values("item_id").reset_index(drop=True)
    idx_v = np.sort(rng.choice(len(df_vi_pool), size=N_SUB, replace=False))
    df_v = df_vi_pool.iloc[idx_v].copy().reset_index(drop=True)
    df_v[["item_id", "gem_id", "model", "reference", "candidate", "h"]].to_parquet(
        SUB_DIR / "seahorse_vi_500.parquet", index=False
    )
    print(f"Saved seahorse_vi_500.parquet ({len(df_v)} rows from {len(df_vi_pool)}-item judge pool)")

    # Compute partial Table 15 local-judge cells (SummEval & SEAHORSE VI matched 500)
    jq_su = pd.read_parquet(P2_DIR / "judge_qwen25_7b_summeval.parquet")
    jl_su = pd.read_parquet(P2_DIR / "judge_llama31_8b_summeval.parquet")
    partial_rows = []
    for bench, df_sub, j_q, j_l in (
        ("SummEval", df_s, jq_su, jl_su),
        ("SEAHORSE VI", df_v, jq_vi, jl_vi),
    ):
        for jname, jdf in (("Qwen2.5-7B", j_q), ("Llama-3.1-8B", j_l)):
            m = df_sub[["item_id", "h"]].merge(jdf[["item_id", "judge_score"]], on="item_id", how="left")
            st = _judge_stats(m["judge_score"], m["h"])
            partial_rows.append({"benchmark": bench, "judge": jname, **st})
    df_part = pd.DataFrame(partial_rows)
    df_part.to_csv(OUT_DIR / "x7_local_matched500_partial.csv", index=False)
    print("\n=== X7 Partial Table 15 (Local Judges on Matched 500-Item Subsets) ===")
    print(df_part.round(3).to_string(index=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
