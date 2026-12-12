"""Unified recomputation of all paper tables from fixed `src/mcaudit/` modules.

1. MOCHA Unified Tier 1 (B=1000 paired bootstrap CIs for RW-MC exp2, Strat. RW-MC exp2,
   Family-MC N=7, plus DHP_RW and Dual_RW under unified w_exp = exp(-2 * n_dup)).
2. Unified cross-fitted Tier 2 PPI++ across MOCHA (K=24), SummEval (12 real EN lexical metrics,
   dropping duplicate VI-ROUGE), and SEAHORSE VI (Qwen2.5-7B, Llama-3.1-8B, char_f1_4) across
   all budgets n in {20, 50, 100, 200} (R=200).
3. SEAHORSE VI fixed vi_metrics.py verification (both full N=4,887 and matched N=1,500).
4. Reproducible public audit CSV for DHP Benchmark & Dual-Perspective (`results/e6/`).

Run: uv run --project envs/eval-torch python -I scripts/recompute_unified_tables.py
"""
from __future__ import annotations

import io
import math
import re
import sys
from collections import Counter

import numpy as np
import pandas as pd
import requests
from datasets import load_dataset
from scipy.stats import spearmanr

from mcaudit import diagnostics, estimators, ppi_meta, stats
from mcaudit.metrics import configs, family_of
from mcaudit.mocha import SET_LABEL, SETS
from mcaudit.paths import RESULTS, ROOT
from mcaudit.store import E1_DIR, load_scores
from mcaudit.vi_metrics import (
    ascii_default_tokenize,
    normalize_vi,
    rouge_default_ascii_scores,
    rouge_vi_scores,
    vi_syllable_tokenize,
)

_U = re.compile(r"\\u([0-9a-fA-F]{4})")


def _unesc(x: object) -> str:
    s = str(x)
    return _U.sub(lambda m: chr(int(m.group(1), 16)), s) if "\\u" in s else s


def _to_bin(ser: pd.Series) -> pd.Series:
    return ser.astype(str).str.strip().str.lower().map(
        {"yes": 1.0, "1": 1.0, "1.0": 1.0, "true": 1.0, "no": 0.0, "0": 0.0, "0.0": 0.0, "false": 0.0}
    )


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


def _jaccard(refs: list[str], preds: list[str], tok_fn) -> np.ndarray:
    return np.array(
        [len(set(tok_fn(r)) & set(tok_fn(p))) / max(1, len(set(tok_fn(r)) | set(tok_fn(p)))) for r, p in zip(refs, preds)],
        dtype=float,
    )


def _len_ratio(refs: list[str], preds: list[str]) -> np.ndarray:
    return np.array([min(len(p), len(r)) / max(1, max(len(p), len(r))) for r, p in zip(refs, preds)], dtype=float)


def verify_vi_fixes() -> None:
    assert normalize_vi("quý ba toán học khuỷu tay buýt huỳnh") == "quý ba toán học khuỷu tay buýt huỳnh"
    assert vi_syllable_tokenize("HOÀ BÌNH") == vi_syllable_tokenize("Hòa bình") == ["hòa", "bình"]
    assert normalize_vi(float("nan")) == ""
    print("[PASS] vi_metrics.py unit assertions (uppercase, closed syllables, qu-, NaN)")


def run_mocha_unified_tier1() -> pd.DataFrame:
    syn = pd.read_parquet(E1_DIR / "synthetic.parquet")
    hum = pd.read_parquet(E1_DIR / "human.parquet")
    scores = load_scores()
    keys = [k for _, _, k in configs() if k in scores]
    fams = [family_of(k) for k in keys]
    H = np.column_stack([scores[k].reindex(hum["text_id"]).to_numpy() for k in keys])
    h = hum["score"].to_numpy()
    r_hum = stats.spearman_cols(H, h)

    diag = diagnostics.reference_diagnostics(syn, alpha=2.0)
    syn_m = syn.merge(diag, on=["set", "source_index"], how="left")

    sets_dict = {}
    for stem, _ in SETS:
        s = syn_m[syn_m["set"] == stem].sort_values(["source_index", "level"])
        n = s["source_index"].nunique()
        g = s.groupby("source_index", sort=True).first()
        sets_dict[stem] = {
            "S": np.column_stack([scores[k].reindex(s["text_id"]).to_numpy() for k in keys]).reshape(n, 6, len(keys)),
            "L": s["level"].to_numpy().reshape(n, 6),
            "clean": (g["n_exact_dup_pairs"].to_numpy() == 0),
            "w_exp": g["w_exp"].to_numpy(),
            "w_rel": g["w_rel"].to_numpy(),
            "mean_dup_pairs": float(g["n_exact_dup_pairs"].mean()),
        }

    print("Running MOCHA unified Tier 1 paired bootstrap (B=1000, w_exp alpha=2)...")
    boot = estimators.bootstrap_rw_and_family(
        sets_dict, H, h, hum["unit"].to_numpy(), fams, B=1000, seed=20261205, weight_key="w_exp", paired_sets=True
    )

    rows = []
    for stem, lbl in SETS:
        d = sets_dict[stem]
        S, L, clean, w = d["S"], d["L"], d["clean"], d["w_exp"]
        rs_all = stats.r_syn_pooled(S, L)
        rs_filt = stats.r_syn_pooled(S[clean], L[clean])
        rs_rw = estimators.rw_r_syn(S, L, w)
        rs_srw = estimators.stratified_rw_r_syn(S, L, w)

        dhp = estimators.dhp_discernment(S, L, ref_weights=w, r_hum=r_hum)
        dual = estimators.dual_perspective_local_acc(S, L, ref_weights=w, r_hum=r_hum)
        bt = boot[stem]

        def ci(arr):
            return stats.percentile_ci(arr, 0.95)

        r = {
            "set": stem,
            "label": lbl,
            "coll_rate": float((~clean).mean()),
            "mean_dup_pairs": d["mean_dup_pairs"],
            "mc_all": stats.meta_correlation(rs_all, r_hum),
            "mc_all_lo": ci(bt["mc_all"])[0], "mc_all_hi": ci(bt["mc_all"])[1],
            "mc_filt": stats.meta_correlation(rs_filt, r_hum),
            "mc_filt_lo": ci(bt["mc_filtered"])[0], "mc_filt_hi": ci(bt["mc_filtered"])[1],
            "rw_mc": stats.meta_correlation(rs_rw, r_hum),
            "rw_mc_lo": ci(bt["mc_rw"])[0], "rw_mc_hi": ci(bt["mc_rw"])[1],
            "strat_rw_mc": stats.meta_correlation(rs_srw, r_hum),
            "strat_rw_lo": ci(bt["mc_strat_rw"])[0], "strat_rw_hi": ci(bt["mc_strat_rw"])[1],
            "fam_all": estimators.family_mc(rs_all, r_hum, fams),
            "fam_rw": estimators.family_mc(rs_rw, r_hum, fams),
            "fam_rw_lo": ci(bt["fam_rw"])[0], "fam_rw_hi": ci(bt["fam_rw"])[1],
            "fam_strat_rw": estimators.family_mc(rs_srw, r_hum, fams),
            "fam_strat_rw_lo": ci(bt["fam_strat_rw"])[0], "fam_strat_rw_hi": ci(bt["fam_strat_rw"])[1],
            "dhp_eff_rw_mc": float(dhp["mc_effect_all"]),
            "dual_local_rw_mc": float(dual["mc_local_acc"]),
        }
        rows.append(r)

    df = pd.DataFrame(rows)
    df.to_csv(RESULTS / "e3" / "unified_tier1_mocha.csv", index=False)
    print("\n=== MOCHA UNIFIED TIER 1 (w_exp alpha=2, B=1000) ===")
    print(df[["label", "mean_dup_pairs", "rw_mc", "rw_mc_lo", "rw_mc_hi", "strat_rw_mc", "strat_rw_lo", "strat_rw_hi", "fam_rw", "fam_strat_rw", "dhp_eff_rw_mc", "dual_local_rw_mc"]].round(3).to_string(index=False))
    return df


def run_unified_ppi_and_vi() -> None:
    p2 = RESULTS / "phase2"
    all_rows = []

    # 1. MOCHA (N=4,009, K=24, BLEURT-large & COMET-22) with cross-fitted ppi_meta.py
    hum = pd.read_parquet(E1_DIR / "human.parquet")
    scores = load_scores()
    keys = [k for _, _, k in configs() if k in scores]
    H = np.column_stack([scores[k].reindex(hum["text_id"]).to_numpy() for k in keys])
    h_mocha = hum["score"].to_numpy()
    for pkey, pfam, plabel in [
        ("bleurt_checkpoint=bleurt-large-512", "bleurt", "BLEURT-large"),
        ("comet_model_name=Unbabel/wmt22-comet-da", "comet", "COMET-22"),
    ]:
        pidx = keys.index(pkey)
        eidx = [i for i, k in enumerate(keys) if family_of(k) != pfam]
        proxy = H[:, pidx]
        rho = float(spearmanr(proxy, h_mocha)[0])
        res = ppi_meta.simulate_ppi_budgets(H[:, eidx], proxy, h_mocha, budgets=(20, 50, 100, 200), R=200, seed=20261205)
        for row in res["summary_rows"]:
            all_rows.append({"benchmark": "MOCHA", "N": len(h_mocha), "K": len(eidx), "proxy": plabel, "proxy_rho": rho, **row})

    # 2. SummEval (real human N=1,600, 12 real EN lexical metrics: BLEU 1-4, chrF 4/6 x 0/2, ROUGE 1/2/4/L)
    ds = load_dataset("mteb/summeval", split="test")
    srows = []
    for idx, ex in enumerate(ds):
        ref = ex["human_summaries"][0]
        for j, cand in enumerate(ex["machine_summaries"]):
            h_val = float(np.mean([ex["coherence"][j], ex["consistency"][j], ex["fluency"][j], ex["relevance"][j]]))
            srows.append({"item_id": f"summeval_{idx}_{j}", "reference": ref, "candidate": cand, "h": h_val})
    df_summ = pd.DataFrame(srows)
    srefs, spreds = df_summ["reference"].tolist(), df_summ["candidate"].tolist()
    sr = rouge_default_ascii_scores(srefs, spreds, ("rouge1", "rouge2", "rouge4", "rougeL"))
    M_summ_all = np.column_stack(
        [
            [_bleu_smooth(r, p, o) for r, p in zip(srefs, spreds)] for o in (1, 2, 3, 4)
        ] + [
            [_chrf(r, p, co, wo) for r, p in zip(srefs, spreds)] for co in (4, 6) for wo in (0, 2)
        ] + [sr["rouge1"], sr["rouge2"], sr["rouge4"], sr["rougeL"]]
    )
    df_summ["_row"] = np.arange(len(df_summ))

    for jf, plabel in [
        ("judge_qwen25_7b_summeval.parquet", "Qwen2.5-7B"),
        ("judge_llama31_8b_summeval.parquet", "Llama-3.1-8B"),
    ]:
        j = pd.read_parquet(p2 / jf).dropna()
        m = df_summ.merge(j, on="item_id", how="inner")
        M_sub = M_summ_all[m["_row"].to_numpy()]
        proxy = m["judge_score"].to_numpy()
        hv = m["h"].to_numpy()
        rho = float(spearmanr(proxy, hv)[0])
        res = ppi_meta.simulate_ppi_budgets(M_sub, proxy, hv, budgets=(20, 50, 100, 200), R=200, seed=20261212)
        for row in res["summary_rows"]:
            all_rows.append({"benchmark": "SummEval", "N": len(m), "K": M_sub.shape[1], "proxy": plabel, "proxy_rho": rho, **row})

    # 3. SEAHORSE VI (fixed vi_metrics.py + matched & full table + cross-fitted PPI++)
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
    bs = pd.read_parquet(p2 / "seahorse_vi_bertscore.parquet")
    df_vi = df_vi.merge(bs, on="item_id", how="inner")

    vrefs, vpreds = df_vi["reference"].astype(str).tolist(), df_vi["candidate"].astype(str).tolist()
    vi_r = rouge_vi_scores(vrefs, vpreds, ("rouge1", "rouge2", "rouge4", "rougeL"))
    asc_r = rouge_default_ascii_scores(vrefs, vpreds, ("rouge1", "rouge2", "rouge4", "rougeL"))
    for rt in ("rouge1", "rouge2", "rouge4", "rougeL"):
        df_vi[f"vi_{rt}"] = vi_r[rt]
        df_vi[f"asc_{rt}"] = asc_r[rt]

    # Matched N=1,500 & full N=4,887 SEAHORSE VI table
    j_q = pd.read_parquet(p2 / "judge_qwen25_7b_seahorse_vi.parquet").dropna()
    j_l = pd.read_parquet(p2 / "judge_llama31_8b_seahorse_vi.parquet").dropna()
    m_q = df_vi.merge(j_q, on="item_id", how="inner")
    m_l = df_vi.merge(j_l, on="item_id", how="inner")
    eval_cols = ["vi_rouge1", "vi_rouge2", "vi_rouge4", "vi_rougeL", "asc_rouge1", "asc_rouge2", "asc_rouge4", "asc_rougeL", "bertscore_mbert", "bertscore_xlmr_base"]
    vrows = []
    for c in eval_cols:
        vrows.append({
            "metric": c,
            "mean_4887": float(df_vi[c].mean()),
            "r_hum_4887": float(spearmanr(df_vi[c], df_vi["h"])[0]),
            "r_hum_1500_qwen_sub": float(spearmanr(m_q[c], m_q["h"])[0]),
            "r_hum_1462_llama_sub": float(spearmanr(m_l[c], m_l["h"])[0]),
        })
    vrows.append({"metric": "qwen25_7b_judge", "mean_4887": float(m_q["judge_score"].mean()), "r_hum_4887": np.nan, "r_hum_1500_qwen_sub": float(spearmanr(m_q["judge_score"], m_q["h"])[0]), "r_hum_1462_llama_sub": np.nan})
    vrows.append({"metric": "llama31_8b_judge", "mean_4887": float(m_l["judge_score"].mean()), "r_hum_4887": np.nan, "r_hum_1500_qwen_sub": np.nan, "r_hum_1462_llama_sub": float(spearmanr(m_l["judge_score"], m_l["h"])[0])})
    vdf = pd.DataFrame(vrows)
    vdf.to_csv(RESULTS / "e5" / "seahorse_vi_verified_eval.csv", index=False)
    print("\n=== SEAHORSE VI VERIFIED (fixed vi_metrics.py, full 4887 vs matched 1500/1462) ===")
    print(vdf.round(4).to_string(index=False))

    # PPI++ on SEAHORSE VI (Qwen2.5-7B, Llama-3.1-8B, char_f1_4)
    for m_sub, plabel in [(m_q, "Qwen2.5-7B"), (m_l, "Llama-3.1-8B")]:
        M_vi = m_sub[eval_cols].to_numpy()
        proxy = m_sub["judge_score"].to_numpy()
        hv = m_sub["h"].to_numpy()
        rho = float(spearmanr(proxy, hv)[0])
        res = ppi_meta.simulate_ppi_budgets(M_vi, proxy, hv, budgets=(20, 50, 100, 200), R=200, seed=20261212)
        for row in res["summary_rows"]:
            all_rows.append({"benchmark": "SEAHORSE VI", "N": len(m_sub), "K": M_vi.shape[1], "proxy": plabel, "proxy_rho": rho, **row})

    # Zero-leakage char_f1_4 proxy on full N=4,887
    proxy_cf = _char_f1(vrefs, vpreds, 4)
    M_cf = np.column_stack([
        df_vi["vi_rouge1"], df_vi["vi_rouge2"], df_vi["vi_rouge4"], df_vi["vi_rougeL"],
        df_vi["asc_rouge1"], df_vi["asc_rouge2"], df_vi["asc_rouge4"], df_vi["asc_rougeL"],
        _jaccard(vrefs, vpreds, vi_syllable_tokenize), _jaccard(vrefs, vpreds, ascii_default_tokenize), _len_ratio(vrefs, vpreds),
    ])
    rho_cf = float(spearmanr(proxy_cf, df_vi["h"])[0])
    res_cf = ppi_meta.simulate_ppi_budgets(M_cf, proxy_cf, df_vi["h"].to_numpy(), budgets=(20, 50, 100, 200), R=200, seed=20261212)
    for row in res_cf["summary_rows"]:
        all_rows.append({"benchmark": "SEAHORSE VI", "N": len(df_vi), "K": M_cf.shape[1], "proxy": "char_f1_4", "proxy_rho": rho_cf, **row})

    ppi_all = pd.DataFrame(all_rows)
    ppi_all.to_csv(p2 / "ppi_unified_all.csv", index=False)
    print("\n=== UNIFIED CROSS-FITTED PPI++ (n=20, 50, 100, 200) ===")
    for (bm, px), g in ppi_all.groupby(["benchmark", "proxy"], sort=False):
        print(f"\n-- {bm} | {px} (N={g['N'].iloc[0]}, K={g['K'].iloc[0]}, rho={g['proxy_rho'].iloc[0]:.3f}) --")
        print(g[["n", "method", "rmse_mean", "mc_mean", "ci95_coverage", "ci95_width_mean", "lambda_mean"]].round(3).to_string(index=False))


def run_public_benchmark_audit() -> None:
    rows = []
    # DHP Benchmark (4 splits)
    dhp_files = [
        ("QA_Answer_Equivalence.csv", "answer"),
        ("Summarization_SummEval.csv", "summary"),
        ("Summarization_SumPubMed.csv", "summary"),
        ("Completion_Story_Cloze.csv", "ending"),
    ]
    for fname, ref_col in dhp_files:
        url = f"https://huggingface.co/datasets/YCWANGVINCE/DHP_Benchmark/resolve/main/{fname}"
        df = pd.read_csv(io.StringIO(requests.get(url, timeout=30).text))
        pcols = [c for c in df.columns if c.startswith(("token_", "word_", "sentence_"))]
        n_coll, n_eq = 0, 0
        for _, row in df.iterrows():
            ref = str(row[ref_col]).strip()
            vals = [str(row[c]).strip() if pd.notna(row[c]) else "" for c in pcols]
            if any(v == ref for v in vals):
                n_eq += 1
            if len(set(vals)) < len(vals):
                n_coll += 1
        rows.append({"benchmark": "DHP", "split": fname, "n_sources": len(df), "n_variants": len(pcols), "coll_rate": n_coll / len(df), "eq_ref_rate": n_eq / len(df), "notes": "hybrid rule+LLM edits"})

    # Dual-Perspective Global (2 files)
    for fname in ("SummEval_Global.json", "Topicalchat_Global.json"):
        url = f"https://raw.githubusercontent.com/PKU-ONELab/NLG-DualEval/main/benchmark/{fname}"
        data = requests.get(url, timeout=30).json()
        for dim, items in data.items():
            df = pd.DataFrame(items)
            n_src = df["source"].nunique()
            dup_src = int(df.groupby("source")["target"].apply(lambda s: s.nunique() < len(s)).sum())
            vc = df["rating"].value_counts().to_dict()
            rows.append({"benchmark": "Dual-Perspective", "split": f"{fname}:{dim}", "n_sources": n_src, "n_variants": len(df) // max(1, n_src), "coll_rate": dup_src / n_src, "eq_ref_rate": np.nan, "notes": f"synthetic balanced ratings {vc}"})

    out_df = pd.DataFrame(rows)
    out_df.to_csv(RESULTS / "e6" / "public_benchmark_audit.csv", index=False)
    print("\n=== PUBLIC BENCHMARK AUDIT SAVED -> results/e6/public_benchmark_audit.csv ===")
    print(out_df[["benchmark", "split", "n_sources", "coll_rate", "eq_ref_rate"]].to_string(index=False))


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    verify_vi_fixes()
    run_mocha_unified_tier1()
    run_unified_ppi_and_vi()
    run_public_benchmark_audit()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
