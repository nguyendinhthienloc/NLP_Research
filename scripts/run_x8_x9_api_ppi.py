"""Run X8 & X9 + build full Table 15 (X7), Table 17 (X8), and X9 cross-cell analysis
from any completed judge parquets in results/revised_x/x7_judges/ and results/phase2/.

Run: uv run --project envs/eval-torch python -I scripts/run_x8_x9_api_ppi.py
Outputs:
  results/revised_x/x7_table15_matched500.csv
  results/revised_x/x8_table17_api_ppi.csv
  results/revised_x/x9_reliability_vs_efficiency.csv
"""
from __future__ import annotations

import math
import sys
from collections import Counter

import numpy as np
import pandas as pd
from scipy.stats import spearmanr

from mcaudit import ppi_meta
from mcaudit.metrics import configs
from mcaudit.paths import RESULTS, ROOT
from mcaudit.store import E1_DIR, load_scores
from mcaudit.vi_metrics import ascii_default_tokenize, rouge_default_ascii_scores, rouge_vi_scores

SUB_DIR = ROOT / "data" / "interim" / "x7_matched_500"
JUDGE_DIR = RESULTS / "revised_x" / "x7_judges"
P2_DIR = RESULTS / "phase2"
OUT_DIR = RESULTS / "revised_x"


def _bleu_smooth(ref: str, pred: str, max_order: int) -> float:
    rt, pt = ascii_default_tokenize(ref), ascii_default_tokenize(pred)
    if not rt or not pt:
        return 0.0
    lp = 0.0
    for n in range(1, max_order + 1):
        rn = Counter(tuple(rt[i : i + n]) for i in range(max(0, len(rt) - n + 1)))
        pn = Counter(tuple(pt[i : i + n]) for i in range(max(0, len(pt) - n + 1)))
        lp += math.log((sum((rn & pn).values()) + 1.0) / (max(0, len(pt) - n + 1) + 1.0)) / max_order
    bp = 1.0 if len(pt) > len(rt) else math.exp(1.0 - len(rt) / max(1, len(pt)))
    return bp * math.exp(lp)


def _chrf(ref: str, pred: str, co: int, wo: int, beta: float = 2.0) -> float:
    if not ref or not pred:
        return 0.0
    rc, pc = "".join(ref.split()), "".join(pred.split())
    tp, tr, k = 0.0, 0.0, 0
    for n in range(1, co + 1):
        rn = Counter(rc[i : i + n] for i in range(max(0, len(rc) - n + 1)))
        pn = Counter(pc[i : i + n] for i in range(max(0, len(pc) - n + 1)))
        rt, pt = sum(rn.values()), sum(pn.values())
        if rt or pt:
            ov = sum((rn & pn).values())
            tp += ov / pt if pt else 0.0
            tr += ov / rt if rt else 0.0
            k += 1
    if wo > 0:
        rw, pw = ref.split(), pred.split()
        for n in range(1, wo + 1):
            rn = Counter(tuple(rw[i : i + n]) for i in range(max(0, len(rw) - n + 1)))
            pn = Counter(tuple(pw[i : i + n]) for i in range(max(0, len(pw) - n + 1)))
            rt, pt = sum(rn.values()), sum(pn.values())
            if rt or pt:
                ov = sum((rn & pn).values())
                tp += ov / pt if pt else 0.0
                tr += ov / rt if rt else 0.0
                k += 1
    if k == 0 or (tp + tr) == 0:
        return 0.0
    ap, ar = tp / k, tr / k
    b2 = beta * beta
    return (1.0 + b2) * ap * ar / (b2 * ap + ar)


def load_benchmark_matrices() -> dict[str, tuple[pd.DataFrame, np.ndarray]]:
    out: dict[str, tuple[pd.DataFrame, np.ndarray]] = {}

    # MOCHA 500 (all 28 cached metric configs)
    df_m = pd.read_parquet(SUB_DIR / "mocha_500.parquet")
    scores = load_scores()
    m_keys = [k for _, _, k in configs() if k in scores]
    M_m = np.column_stack([scores[k].reindex(df_m["text_id"]).to_numpy() for k in m_keys])
    out["mocha"] = (df_m, M_m)

    # SummEval 500 (12 EN lexical configs)
    df_s = pd.read_parquet(SUB_DIR / "summeval_500.parquet")
    srefs, spreds = df_s["reference"].astype(str).tolist(), df_s["candidate"].astype(str).tolist()
    sr = rouge_default_ascii_scores(srefs, spreds, ("rouge1", "rouge2", "rouge4", "rougeL"))
    M_s = np.column_stack(
        [[_bleu_smooth(r, p, o) for r, p in zip(srefs, spreds)] for o in (1, 2, 3, 4)]
        + [[_chrf(r, p, co, wo) for r, p in zip(srefs, spreds)] for co in (4, 6) for wo in (0, 2)]
        + [sr["rouge1"], sr["rouge2"], sr["rouge4"], sr["rougeL"]]
    )
    out["summeval"] = (df_s, M_s)

    # SEAHORSE VI 500 (10 configs: 4 VI ROUGE + 4 ASCII ROUGE + mBERT + XLM-R)
    df_v = pd.read_parquet(SUB_DIR / "seahorse_vi_500.parquet")
    bs = pd.read_parquet(P2_DIR / "seahorse_vi_bertscore.parquet")
    df_v = df_v.merge(bs, on="item_id", how="inner")
    vrefs, vpreds = df_v["reference"].astype(str).tolist(), df_v["candidate"].astype(str).tolist()
    vi_r = rouge_vi_scores(vrefs, vpreds, ("rouge1", "rouge2", "rouge4", "rougeL"))
    asc_r = rouge_default_ascii_scores(vrefs, vpreds, ("rouge1", "rouge2", "rouge4", "rougeL"))
    M_v = np.column_stack(
        [vi_r[rt] for rt in ("rouge1", "rouge2", "rouge4", "rougeL")]
        + [asc_r[rt] for rt in ("rouge1", "rouge2", "rouge4", "rougeL")]
        + [df_v["bertscore_mbert"].to_numpy(), df_v["bertscore_xlmr_base"].to_numpy()]
    )
    out["seahorse_vi"] = (df_v, M_v)
    return out


def find_judge_parquet(tag: str, bench: str):
    p1 = JUDGE_DIR / f"judge_{tag}_{bench}.parquet"
    if p1.exists():
        return p1
    p2 = P2_DIR / f"judge_{tag}_{bench}.parquet"
    if p2.exists():
        return p2
    return None


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    benches = load_benchmark_matrices()

    judges = [
        ("qwen25_7b", "Qwen2.5-7B (4-bit)"),
        ("llama31_8b", "Llama-3.1-8B (4-bit)"),
        ("llama31_8b_bf16", "Llama-3.1-8B (bf16)"),
        ("gpt_oss_20b", "gpt-oss-20b (OpenAI)"),
        ("gpt_oss_120b", "gpt-oss-120b (OpenAI)"),
        ("gemma4_26b", "Gemma-4-26B-A4B (Google)"),
        ("gemma4_31b", "Gemma-4-31B (Google)"),
        ("gemma2_27b", "Gemma-2-27B (Google)"),
        ("mistral_24b", "Mistral-Small-24B (Mistral)"),
        ("qwen25_32b", "Qwen2.5-32B (Qwen)"),
        ("llama33_70b", "Llama-3.3-70B (Llama)"),
        ("vulcan_qwen38_27b", "Qwen3.8-27B (Vulcan)"),
        ("vulcan_gpt_oss_120b", "gpt-oss-120b (Vulcan)"),
        ("vulcan_gemma4_31b", "Gemma-4-31B (Vulcan)"),
        ("gpt_mini", "GPT mini"),
        ("claude_sonnet", "Claude Sonnet"),
        ("gemini_flash", "Gemini Flash"),
    ]

    t15_rows = []
    t17_rows = []
    x9_rows = []

    for jtag, jlabel in judges:
        for bench in ("mocha", "summeval", "seahorse_vi"):
            jp = find_judge_parquet(jtag, bench)
            if jp is None:
                continue
            df_sub, M_full = benches[bench]
            df_sub = df_sub.copy()
            df_sub["_row"] = np.arange(len(df_sub))
            jdf = pd.read_parquet(jp)[["item_id", "judge_score"]].drop_duplicates("item_id")
            m = df_sub.merge(jdf, on="item_id", how="left")
            n_total = len(m)
            mv = m.dropna(subset=["judge_score"]).copy()
            s = mv["judge_score"].astype(int)
            hv = mv["h"].astype(float)
            vc = s.value_counts()
            modal_share = float(vc.iloc[0] / len(s)) if len(s) else float("nan")
            probs = vc.to_numpy(dtype=float) / max(len(s), 1)
            norm_ent = float(-(probs * np.log(probs)).sum() / np.log(5.0)) if len(s) else float("nan")
            rho = float(spearmanr(s, hv)[0]) if len(s) >= 3 and s.nunique() > 1 else float("nan")
            t15_rows.append(
                {
                    "judge": jlabel,
                    "benchmark": bench,
                    "n_items": n_total,
                    "n_valid": len(s),
                    "parse_fail_pct": 100.0 * (n_total - len(s)) / max(n_total, 1),
                    "rho_human": rho,
                    "modal_share_pct": 100.0 * modal_share,
                    "norm_entropy": norm_ent,
                }
            )

            # Run X8 PPI++ simulation on matched valid subset
            M_sub = M_full[mv["_row"].to_numpy()]
            res = ppi_meta.simulate_ppi_budgets(
                M_sub, s.to_numpy(dtype=float), hv.to_numpy(dtype=float),
                budgets=(20, 50, 100, 200), R=200, seed=202612138,
            )
            df_res = pd.DataFrame(res["summary_rows"])
            for n_val, g in df_res.groupby("n"):
                gm = g.set_index("method")
                hum_rmse = float(gm.loc["human_only", "rmse_mean"])
                pp_rmse = float(gm.loc["ppipp", "rmse_mean"])
                row_x8 = {
                    "benchmark": bench,
                    "judge": jlabel,
                    "N_valid": len(s),
                    "K": M_sub.shape[1],
                    "n": int(n_val),
                    "proxy_only_rmse": float(gm.loc["proxy_only", "rmse_mean"]),
                    "human_only_rmse": hum_rmse,
                    "ppi_rmse": float(gm.loc["ppi", "rmse_mean"]),
                    "power_tuned_rmse": pp_rmse,
                    "cov95_pct": 100.0 * float(gm.loc["ppipp", "ci95_coverage"]),
                    "width_hum": float(gm.loc["human_only", "ci95_width_mean"]),
                    "width_ppipp": float(gm.loc["ppipp", "ci95_width_mean"]),
                    "lambda_mean": float(gm.loc["ppipp", "lambda_mean"]),
                    "rmse_red_pct": 100.0 * (hum_rmse - pp_rmse) / hum_rmse,
                }
                t17_rows.append(row_x8)
                x9_rows.append(
                    {
                        **row_x8,
                        "rho_human": rho,
                        "modal_share_pct": 100.0 * modal_share,
                        "norm_entropy": norm_ent,
                    }
                )

    df_t15 = pd.DataFrame(t15_rows)
    df_t17 = pd.DataFrame(t17_rows)
    df_x9 = pd.DataFrame(x9_rows)
    df_t15.to_csv(OUT_DIR / "x7_table15_matched500.csv", index=False)
    df_t17.to_csv(OUT_DIR / "x8_table17_api_ppi.csv", index=False)
    df_x9.to_csv(OUT_DIR / "x9_reliability_vs_efficiency.csv", index=False)
    print(f"Saved X7 ({len(df_t15)} rows), X8 ({len(df_t17)} rows), X9 ({len(df_x9)} rows)")
    print("\n=== TABLE 15 (X7): 5-Family Matched 500-Item Judge Reliability ===")
    print(df_t15[["judge", "benchmark", "n_valid", "parse_fail_pct", "rho_human", "modal_share_pct", "norm_entropy"]].round(3).to_string(index=False))
    print("\n=== TABLE 17 (X8): Power-Tuned PPI++ at n=20 and n=100 ===")
    print(df_t17[df_t17["n"].isin([20, 100])][["benchmark", "judge", "n", "proxy_only_rmse", "human_only_rmse", "ppi_rmse", "power_tuned_rmse", "cov95_pct", "lambda_mean", "rmse_red_pct"]].round(3).to_string(index=False))
    print("\n=== X9: Reliability vs. PPI++ Efficiency (n=100) ===")
    s100 = df_x9[df_x9["n"] == 100]
    print("  All 15 cells Spearman(rho_human, rmse_red_pct):", round(float(spearmanr(s100["rho_human"], s100["rmse_red_pct"])[0]), 3))
    print("  All 15 cells Spearman(rho_human, lambda_mean): ", round(float(spearmanr(s100["rho_human"], s100["lambda_mean"])[0]), 3))
    print("  All 15 cells Spearman(norm_entropy, rmse_red): ", round(float(spearmanr(s100["norm_entropy"], s100["rmse_red_pct"])[0]), 3))
    for b, g in s100.groupby("benchmark"):
        rv = float(spearmanr(g["rho_human"], g["rmse_red_pct"])[0])
        bi = g["rmse_red_pct"].idxmax()
        print(f"  [{b}] Spearman(rho, rmse_red)={rv:.3f} | best={g.loc[bi, 'judge']} ({g.loc[bi, 'rmse_red_pct']:.1f}% RMSE red, lambda={g.loc[bi, 'lambda_mean']:.2f})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
