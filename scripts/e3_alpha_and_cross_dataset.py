"""Chặng 1A & 1B: MOCHA alpha sensitivity ablation + CUS-QA (Czech) & RoSE Tier 1 generalization.

1. MOCHA alpha ablation (all 28 configs, 6 generators): evaluates alpha in {0.5, 1.0, 2.0, 3.0, 5.0}
   for both pooled RW-MC (w_i = exp(-alpha * n_dup)) and Stratified RW-MC.
2. CUS-QA (Czech `cz_orig`, 6 generators) and RoSE (`cnndm_test`, 6 generators): scores 12 pure-Python
   lexical configs (BLEU 1-4, chrF 4/6 x 0/2, ROUGE 1/2/4/L) matching released `r_hum` keys in
   `correlations.zip` (no torch dependency), and compares MC_all, MC_filt, RW-MC (alpha=2),
   Stratified RW-MC (alpha=2), DHP Eff-All (RW), and Dual-Perspective Local-Acc (RW).

Run: uv run --project envs/eval-torch python -I scripts/e3_alpha_and_cross_dataset.py
"""
from __future__ import annotations

import json
import math
import sys
import zipfile
from collections import Counter

import numpy as np
import pandas as pd
from scipy.stats import rankdata

from mcaudit import diagnostics, estimators, stats
from mcaudit.metrics import configs, normalize_key
from mcaudit.mocha import SET_LABEL, SETS
from mcaudit.paths import BASELINE_ZIP_DIR, RESULTS
from mcaudit.store import E1_DIR, load_scores
from mcaudit.vi_metrics import ascii_default_tokenize, rouge_default_ascii_scores

OUT_DIR = RESULTS / "e3"


def stratified_rw_r_syn(S: np.ndarray, L: np.ndarray, ref_weights: np.ndarray) -> np.ndarray:
    R = rankdata(S, axis=1) - 3.5
    ry = rankdata(-L.astype(float), axis=1) - 3.5
    num = np.einsum("nik,ni->nk", R, ry)
    den = np.sqrt((R**2).sum(axis=1) * (ry**2).sum(axis=1)[:, None])
    const = den == 0
    with np.errstate(invalid="ignore", divide="ignore"):
        rho = np.where(const, 0.0, num / np.where(const, 1.0, den))
    w = np.asarray(ref_weights, dtype=float)
    w = w / w.sum()
    return (w[:, None] * rho).sum(axis=0)


# ---- Pure-Python BLEU & chrF matching baseline 12 lexical configs (zero torch dependency)
def _bleu_smooth(ref: str, pred: str, max_order: int) -> float:
    r_tok = ascii_default_tokenize(ref)
    p_tok = ascii_default_tokenize(pred)
    if not r_tok or not p_tok:
        return 0.0
    log_prec = 0.0
    for n in range(1, max_order + 1):
        r_ng = Counter(tuple(r_tok[i : i + n]) for i in range(max(0, len(r_tok) - n + 1)))
        p_ng = Counter(tuple(p_tok[i : i + n]) for i in range(max(0, len(p_tok) - n + 1)))
        matches = sum((r_ng & p_ng).values())
        possible = max(0, len(p_tok) - n + 1)
        prec = (matches + 1.0) / (possible + 1.0)
        log_prec += math.log(prec) / max_order
    bp = 1.0 if len(p_tok) > len(r_tok) else math.exp(1.0 - len(r_tok) / max(1, len(p_tok)))
    return bp * math.exp(log_prec)


def _chrf_single(ref: str, pred: str, char_order: int, word_order: int, beta: float = 2.0) -> float:
    if not ref or not pred:
        return 0.0
    r_c = "".join(ref.split())
    p_c = "".join(pred.split())
    tot_p, tot_r, n_orders = 0.0, 0.0, 0
    for n in range(1, char_order + 1):
        rn = Counter(r_c[i : i + n] for i in range(max(0, len(r_c) - n + 1)))
        pn = Counter(p_c[i : i + n] for i in range(max(0, len(p_c) - n + 1)))
        rt, pt = sum(rn.values()), sum(pn.values())
        if rt == 0 and pt == 0:
            continue
        ov = sum((rn & pn).values())
        tot_p += ov / pt if pt > 0 else 0.0
        tot_r += ov / rt if rt > 0 else 0.0
        n_orders += 1
    if word_order > 0:
        rw, pw = ref.split(), pred.split()
        for n in range(1, word_order + 1):
            rn = Counter(tuple(rw[i : i + n]) for i in range(max(0, len(rw) - n + 1)))
            pn = Counter(tuple(pw[i : i + n]) for i in range(max(0, len(pw) - n + 1)))
            rt, pt = sum(rn.values()), sum(pn.values())
            if rt == 0 and pt == 0:
                continue
            ov = sum((rn & pn).values())
            tot_p += ov / pt if pt > 0 else 0.0
            tot_r += ov / rt if rt > 0 else 0.0
            n_orders += 1
    if n_orders == 0:
        return 0.0
    avg_p, avg_r = tot_p / n_orders, tot_r / n_orders
    if avg_p + avg_r == 0:
        return 0.0
    b2 = beta * beta
    return (1.0 + b2) * avg_p * avg_r / (b2 * avg_p + avg_r)


def score_12_lexical(refs: list[str], preds: list[str]) -> dict[str, np.ndarray]:
    out: dict[str, np.ndarray] = {}
    for order in (1, 2, 3, 4):
        k = f"bleu_max_order={order},smooth=True"
        out[k] = np.array([_bleu_smooth(r, p, order) for r, p in zip(refs, preds)], dtype=float)
    for co in (4, 6):
        for wo in (0, 2):
            k = f"chrf_char_order={co},word_order={wo},beta=2,lowercase=False,whitespace=False,eps_smoothing=False"
            out[k] = np.array([_chrf_single(r, p, co, wo) for r, p in zip(refs, preds)], dtype=float)
    r_dict = rouge_default_ascii_scores(refs, preds, ("rouge1", "rouge2", "rouge4", "rougeL"))
    for rt in ("rouge1", "rouge2", "rouge4", "rougeL"):
        out[f"rouge_rouge_type={rt}"] = np.asarray(r_dict[rt], dtype=float)
    return out


def run_mocha_alpha_ablation() -> pd.DataFrame:
    syn = pd.read_parquet(E1_DIR / "synthetic.parquet")
    hum = pd.read_parquet(E1_DIR / "human.parquet")
    scores = load_scores()
    keys = [k for _, _, k in configs() if k in scores]
    H = np.column_stack([scores[k].reindex(hum["text_id"]).to_numpy() for k in keys])
    r_hum = stats.spearman_cols(H, hum["score"].to_numpy())
    diag = diagnostics.reference_diagnostics(syn)
    syn_m = syn.merge(diag, on=["set", "source_index"], how="left")

    alphas = (0.5, 1.0, 2.0, 3.0, 5.0)
    rows = []
    for stem, lbl in SETS:
        s = syn_m[syn_m["set"] == stem].sort_values(["source_index", "level"])
        n = s["source_index"].nunique()
        S = np.column_stack([scores[k].reindex(s["text_id"]).to_numpy() for k in keys]).reshape(n, 6, len(keys))
        L = s["level"].to_numpy().reshape(n, 6)
        g = s.groupby("source_index", sort=True).first()
        clean = ~g["collision"].to_numpy()
        n_dup = g["n_exact_dup_pairs"].to_numpy()
        mc_all = stats.meta_correlation(stats.r_syn_pooled(S, L), r_hum)
        mc_filt = stats.meta_correlation(stats.r_syn_pooled(S[clean], L[clean]), r_hum)
        for a in alphas:
            w = np.exp(-a * n_dup)
            rw_mc = estimators.rw_mc(S, L, w, r_hum)
            srw_mc = stats.meta_correlation(stratified_rw_r_syn(S, L, w), r_hum)
            rows.append(
                {
                    "set": stem,
                    "label": lbl,
                    "alpha": a,
                    "mc_all": mc_all,
                    "mc_filt": mc_filt,
                    "rw_mc": rw_mc,
                    "strat_rw_mc": srw_mc,
                }
            )
    return pd.DataFrame(rows)


def _load_released_rhum(corr_member: str) -> dict[str, float]:
    with zipfile.ZipFile(BASELINE_ZIP_DIR / "correlations.zip") as z:
        d = json.loads(z.read(corr_member))
    return {normalize_key(k): float(v["spearman"]) for k, v in d.items()}


def run_cross_dataset_tier1(zip_name: str, member_filter: str, corr_member: str, dataset_label: str) -> pd.DataFrame:
    rel_rhum = _load_released_rhum(corr_member)
    rows = []
    with zipfile.ZipFile(BASELINE_ZIP_DIR / zip_name) as z:
        members = sorted(n for n in z.namelist() if member_filter in n and n.endswith(".jsonl"))
        for m in members:
            recs = [json.loads(line) for line in z.read(m).decode("utf-8").splitlines() if line.strip()]
            df = pd.DataFrame(recs)
            # Extract source_index & level from extra or id
            if "source_index" not in df.columns:
                df["source_index"] = df["extra"].map(lambda e: e.get("source_index") if isinstance(e, dict) else None)
            if "level" not in df.columns:
                df["level"] = df["extra"].map(lambda e: e.get("damage_level") if isinstance(e, dict) else None)
            if df["level"].isna().any():
                df["level"] = df["original_human_score"].astype(int).clip(0, 5)
            if df["source_index"].isna().any():
                df["source_index"] = df["id"].astype(str).str.rsplit("_", n=1).str[0]
            # Keep only complete 6-level groups
            counts = df.groupby("source_index")["level"].nunique()
            valid_idx = counts[counts == 6].index
            df = df[df["source_index"].isin(valid_idx)].drop_duplicates(subset=["source_index", "level"])
            df = df.sort_values(["source_index", "level"]).reset_index(drop=True)
            df["set"] = Path_stem(m)

            diag = diagnostics.reference_diagnostics(df)
            df = df.merge(diag, on=["set", "source_index"], how="left")

            lex = score_12_lexical(df["reference"].astype(str).tolist(), df["prediction"].astype(str).tolist())
            keys = [k for k in lex if k in rel_rhum]
            r_hum = np.array([rel_rhum[k] for k in keys], dtype=float)

            n = df["source_index"].nunique()
            S = np.column_stack([lex[k] for k in keys]).reshape(n, 6, len(keys))
            L = df["level"].to_numpy().reshape(n, 6)
            g = df.groupby("source_index", sort=True).first()
            n_dup = g["n_exact_dup_pairs"].to_numpy()
            clean = n_dup == 0
            w_exp2 = np.exp(-2.0 * n_dup)

            mc_all = stats.meta_correlation(stats.r_syn_pooled(S, L), r_hum)
            mc_filt = stats.meta_correlation(stats.r_syn_pooled(S[clean], L[clean]), r_hum) if clean.sum() >= 10 else float("nan")
            mc_rw = estimators.rw_mc(S, L, w_exp2, r_hum)
            mc_srw = stats.meta_correlation(stratified_rw_r_syn(S, L, w_exp2), r_hum)
            dhp_rw = estimators.dhp_discernment(S, L, ref_weights=w_exp2)
            mc_dhp = stats.meta_correlation(dhp_rw["mean_effect_all"], r_hum)
            dual_rw = estimators.dual_perspective_local_acc(S, L, ref_weights=w_exp2)
            mc_dual = stats.meta_correlation(dual_rw["local_acc"], r_hum)

            rows.append(
                {
                    "dataset": dataset_label,
                    "generator": Path_stem(m),
                    "n_refs": n,
                    "coll_rate": float((~clean).mean()),
                    "n_configs": len(keys),
                    "mc_all": mc_all,
                    "mc_filt": mc_filt,
                    "rw_mc_exp2": mc_rw,
                    "strat_rw_mc": mc_srw,
                    "dhp_eff_rw_mc": mc_dhp,
                    "dual_local_rw_mc": mc_dual,
                }
            )
    return pd.DataFrame(rows)


def Path_stem(member: str) -> str:
    return member.rsplit("/", 1)[-1].replace(".jsonl", "")


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    print("Running MOCHA alpha sensitivity ablation (28 configs)...")
    ab = run_mocha_alpha_ablation()
    ab.to_csv(OUT_DIR / "alpha_ablation.csv", index=False)
    piv_rw = ab.pivot(index="label", columns="alpha", values="rw_mc")
    piv_srw = ab.pivot(index="label", columns="alpha", values="strat_rw_mc")
    print("\n=== MOCHA RW-MC across alpha ===")
    print(piv_rw.round(3).to_string())
    print("\n=== MOCHA Stratified RW-MC across alpha ===")
    print(piv_srw.round(3).to_string())

    print("\nRunning CUS-QA (Czech) Tier 1 generalization (12 lexical configs)...")
    cz = run_cross_dataset_tier1(
        "cus_qa.zip",
        "cz_orig",
        "correlations/original_datasets/qa_text-CZ_dev_orig_hf_corrs.json",
        "CUS-QA (Czech)",
    )
    print("\nRunning RoSE (CNN/DM test) Tier 1 generalization (12 lexical configs)...")
    rose = run_cross_dataset_tier1(
        "rose.zip",
        "dataset_rose_cnndm_test",
        "correlations/original_datasets/rose_cnndm_test_hf_corrs.json",
        "RoSE (EN Sum)",
    )
    cross = pd.concat([cz, rose], ignore_index=True)
    cross.to_csv(OUT_DIR / "cross_dataset_tier1.csv", index=False)
    print("\n=== Cross-Dataset Tier 1 (CUS-QA Czech & RoSE) ===")
    print(cross[["dataset", "generator", "coll_rate", "mc_all", "mc_filt", "rw_mc_exp2", "strat_rw_mc", "dhp_eff_rw_mc"]].to_string(index=False))

    md = [
        "# E3 Chặng 1: Alpha Sensitivity Ablation & Cross-Dataset Tier 1 Generalization",
        "",
        "## 1. MOCHA Sensitivity Ablation for alpha in w_i = exp(-alpha * n_dup) (28 configs)",
        "",
        "### Pooled RW-MC",
        piv_rw.reset_index().to_markdown(index=False, floatfmt=".3f"),
        "",
        "### Stratified RW-MC",
        piv_srw.reset_index().to_markdown(index=False, floatfmt=".3f"),
        "",
        "## 2. Cross-Dataset Tier 1 Generalization (CUS-QA Czech & RoSE, 12 lexical configs)",
        "",
        cross[["dataset", "generator", "n_refs", "coll_rate", "mc_all", "mc_filt", "rw_mc_exp2", "strat_rw_mc", "dhp_eff_rw_mc", "dual_local_rw_mc"]].to_markdown(index=False, floatfmt=".3f"),
    ]
    (OUT_DIR / "alpha_and_cross_summary.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
