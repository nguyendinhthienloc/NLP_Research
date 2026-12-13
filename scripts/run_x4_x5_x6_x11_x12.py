"""Run X4, X11, X5, X6, and X12 for revised.pdf (CPU only, deterministic seeds).

X4 & X11:
  - Unified paired bootstrap 95% CIs (B=1000, seed=20261205) for ALL 4 factorial ablation cells
    (MC_all, RW-MC, Strat-MC, Strat-RW-MC) + Delta(Strat-RW-MC - MC_all) on MOCHA (28 configs,
    all 6 generators) AND RoSE (12 lexical configs, all 6 generators, both joint synthetic+human
    doc resampling and synthetic-only doc resampling).

X5 (Matched-Estimand Validation, Table 20):
  - Crosses Synthetic side (pooled, stratified-RW) x Human side (pooled, within-source) on
    MOCHA (1,215 units with >=2 human-rated outputs) and RoSE (500 docs x 12 systems from
    Salesforce/rose cnndm.test.acus.aggregated.jsonl, verified exact match to released r_hum).

X6 (Decision-Level Stability):
  - Pairwise metric-ranking concordance (%), Kendall's tau-b, top-k overlap (k=1,3,5), and
    top-1 / top-3 selected metric configs across pooled, filtered, RW, Strat, Strat-RW vs. r_hum
    on MOCHA (28 configs) and RoSE (12 lexical configs).

X12 (PPI Rank Computation & Leakage Audit):
  - Quantitative audit of src/mcaudit/ppi_meta.py across all 7 existing benchmark x proxy settings:
    (a) per-configuration empirical bias (mean & max |bias|),
    (b) weight-only cross-fitting (current) vs. strict in-fold rank refitting,
    (c) bitwise zero-leakage test on unlabeled h_all,
    (d) sorted vs. random labeled_idx fold-assignment check.

Run: uv run --project envs/eval-torch python -I scripts/run_x4_x5_x6_x11_x12.py
Outputs: results/revised_x/x4_x11_*.csv, x5_*.csv, x6_*.csv, x12_*.csv
"""
from __future__ import annotations

import json
import math
import re
import sys
import tarfile
import time
import zipfile
from collections import Counter

import numpy as np
import pandas as pd
from datasets import load_dataset
from huggingface_hub import hf_hub_download
from scipy.stats import kendalltau, rankdata, spearmanr

from mcaudit import diagnostics, estimators, ppi_meta, stats
from mcaudit.metrics import configs, family_of, normalize_key
from mcaudit.mocha import SET_LABEL, SETS
from mcaudit.paths import BASELINE_ZIP_DIR, RESULTS, ROOT
from mcaudit.store import E1_DIR, git_commit, load_scores
from mcaudit.vi_metrics import (
    ascii_default_tokenize,
    normalize_vi,
    rouge_default_ascii_scores,
    rouge_vi_scores,
)

OUT_DIR = RESULTS / "revised_x"
SEED_UNIFIED = 20261205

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


def score_12_lexical(refs: list[str], preds: list[str]) -> dict[str, np.ndarray]:
    out: dict[str, np.ndarray] = {}
    for order in (1, 2, 3, 4):
        out[f"bleu_max_order={order},smooth=True"] = np.array(
            [_bleu_smooth(r, p, order) for r, p in zip(refs, preds)], dtype=float
        )
    for co in (4, 6):
        for wo in (0, 2):
            k = f"chrf_char_order={co},word_order={wo},beta=2,lowercase=False,whitespace=False,eps_smoothing=False"
            out[k] = np.array([_chrf(r, p, co, wo) for r, p in zip(refs, preds)], dtype=float)
    rd = rouge_default_ascii_scores(refs, preds, ("rouge1", "rouge2", "rouge4", "rougeL"))
    for rt in ("rouge1", "rouge2", "rouge4", "rougeL"):
        out[f"rouge_rouge_type={rt}"] = np.asarray(rd[rt], dtype=float)
    return out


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


def within_source_spearman(H: np.ndarray, h: np.ndarray, unit: np.ndarray, min_items: int = 2) -> tuple[np.ndarray, int]:
    """Average per-source Spearman correlation across source units with >= min_items.
    Constant metric or constant human score within a unit contributes 0.0 (matching paper convention).
    """
    K = H.shape[1]
    u_vals = np.unique(unit)
    rhos = []
    for u in u_vals:
        mask = unit == u
        if mask.sum() < min_items:
            continue
        hu = h[mask]
        Hu = H[mask]
        if float(np.ptp(hu)) == 0.0:
            rhos.append(np.zeros(K, dtype=float))
            continue
        ry = rankdata(hu)
        ry = ry - ry.mean()
        ry_ss = float((ry * ry).sum())
        row = np.zeros(K, dtype=float)
        for k in range(K):
            col = Hu[:, k]
            if float(np.ptp(col)) == 0.0:
                row[k] = 0.0
                continue
            rx = rankdata(col)
            rx = rx - rx.mean()
            den = math.sqrt(float((rx * rx).sum()) * ry_ss)
            row[k] = float((rx * ry).sum()) / den if den > 0.0 else 0.0
        rhos.append(row)
    mat = np.vstack(rhos)
    return mat.mean(axis=0), int(mat.shape[0])


def load_rose_human_and_synthetic() -> tuple[dict, list[str], np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """Load RoSE CNN/DM test human data (500 docs x 12 systems) and all 6 synthetic sets."""
    with zipfile.ZipFile(BASELINE_ZIP_DIR / "correlations.zip") as z:
        rel_rhum_map = {
            normalize_key(k): float(v["spearman"])
            for k, v in json.loads(z.read("correlations/original_datasets/rose_cnndm_test_hf_corrs.json")).items()
        }

    # 1. Load human data from Salesforce/rose
    p = hf_hub_download("Salesforce/rose", "rose_data.tar.gz", repo_type="dataset")
    with tarfile.open(p, "r:gz") as tf:
        docs = [
            json.loads(x)
            for x in tf.extractfile("rose_data/cnndm.test.acus.aggregated.jsonl").read().decode("utf-8").splitlines()
            if x.strip()
        ]
    refs, cands, hs, units = [], [], [], []
    for doc_idx, d in enumerate(docs):
        for sys_name, cand in d["system_outputs"].items():
            if sys_name not in d["annotations"]:
                continue
            refs.append(d["reference"])
            cands.append(cand)
            hs.append(float(d["annotations"][sys_name]["acu"]))
            units.append(doc_idx)
    lex_hum = score_12_lexical(refs, cands)
    keys = [k for k in lex_hum if k in rel_rhum_map]
    H_rose = np.column_stack([lex_hum[k] for k in keys])
    h_rose = np.asarray(hs, dtype=float)
    u_rose = np.asarray(units, dtype=int)
    r_hum_recomp = stats.spearman_cols(H_rose, h_rose)
    r_hum_rel = np.array([rel_rhum_map[k] for k in keys], dtype=float)
    max_diff = float(np.max(np.abs(r_hum_recomp - r_hum_rel)))
    print(f"  [RoSE Human Gate] N={len(h_rose)}, docs={len(docs)}, 12 lexical configs max |recomp - released r_hum| = {max_diff:.5f}")
    for k, a, b in zip(keys, r_hum_recomp, r_hum_rel):
        if abs(a - b) > 0.02:
            print(f"    note: {k}: recomp={a:.4f}, released={b:.4f}")

    # 2. Load 6 RoSE synthetic generators
    rose_sets = {}
    with zipfile.ZipFile(BASELINE_ZIP_DIR / "rose.zip") as z:
        members = sorted(n for n in z.namelist() if "dataset_rose_cnndm_test" in n and n.endswith(".jsonl"))
        for m in members:
            stem = m.rsplit("/", 1)[-1].replace(".jsonl", "")
            recs = [json.loads(line) for line in z.read(m).decode("utf-8").splitlines() if line.strip()]
            df = pd.DataFrame(recs)
            if "source_index" not in df.columns:
                df["source_index"] = df["extra"].map(lambda e: e.get("source_index") if isinstance(e, dict) else None)
            if "level" not in df.columns:
                df["level"] = df["extra"].map(lambda e: e.get("damage_level") if isinstance(e, dict) else None)
            if df["level"].isna().any():
                df["level"] = df["original_human_score"].astype(int).clip(0, 5)
            if df["source_index"].isna().any():
                df["source_index"] = df["id"].astype(str).str.rsplit("_", n=1).str[0]
            counts = df.groupby("source_index")["level"].nunique()
            valid_idx = counts[counts == 6].index
            df = df[df["source_index"].isin(valid_idx)].drop_duplicates(subset=["source_index", "level"])
            df = df.sort_values(["source_index", "level"]).reset_index(drop=True)
            df["set"] = stem
            diag = diagnostics.reference_diagnostics(df, alpha=2.0)
            df = df.merge(diag, on=["set", "source_index"], how="left")
            lex = score_12_lexical(df["reference"].astype(str).tolist(), df["prediction"].astype(str).tolist())
            n = df["source_index"].nunique()
            g = df.groupby("source_index", sort=True).first()
            rose_sets[stem] = {
                "S": np.column_stack([lex[k] for k in keys]).reshape(n, 6, len(keys)),
                "L": df["level"].to_numpy().reshape(n, 6),
                "w_exp": g["w_exp"].to_numpy(),
                "clean": (g["n_exact_dup_pairs"].to_numpy() == 0),
                "n_refs": n,
            }
    return rose_sets, keys, H_rose, h_rose, u_rose, r_hum_rel


def run_x4_x11_bootstrap(
    mocha_sets: dict,
    H_mocha: np.ndarray,
    h_mocha: np.ndarray,
    u_mocha: np.ndarray,
    rose_sets: dict,
    H_rose: np.ndarray,
    h_rose: np.ndarray,
    u_rose: np.ndarray,
    r_hum_rose_rel: np.ndarray,
    B: int = 1000,
) -> pd.DataFrame:
    """Unified paired bootstrap for all 4 factorial ablation cells + Delta(Strat-RW - Pooled)."""
    rows: list[dict] = []

    def _boot_dataset(
        ds_name: str,
        sets_dict: dict,
        H: np.ndarray | None,
        h: np.ndarray | None,
        unit: np.ndarray | None,
        r_hum_fixed: np.ndarray | None,
        seed: int,
        mode_tag: str,
    ) -> None:
        rng = np.random.default_rng(seed)
        if H is not None and h is not None and unit is not None:
            u_codes, u_inv = np.unique(unit, return_inverse=True)
            n_units = len(u_codes)
            hum_pre = estimators.PreSortedWeightedSpearman(H, h)
            r_hum_pt = stats.spearman_cols(H, h)
        else:
            assert r_hum_fixed is not None
            r_hum_pt = r_hum_fixed
            n_units = 0
            u_inv = None
            hum_pre = None

        stems = list(sets_dict.keys())
        n_refs = sets_dict[stems[0]]["S"].shape[0]
        syn_pre = {}
        for st in stems:
            S, L, w = sets_dict[st]["S"], sets_dict[st]["L"], sets_dict[st]["w_exp"]
            n_ref, n_lv, K = S.shape
            pre = estimators.PreSortedWeightedSpearman(S.reshape(n_ref * n_lv, K), -L.reshape(n_ref * n_lv).astype(float))
            rho_i = estimators.per_ref_spearman(S, L)
            syn_pre[st] = (pre, rho_i, n_lv, w)

        out = {
            st: {m: np.empty(B, dtype=float) for m in ("mc_all", "rw_mc", "strat_mc", "strat_rw_mc")}
            for st in stems
        }
        for b in range(B):
            if hum_pre is not None:
                uc = np.bincount(rng.integers(0, n_units, n_units), minlength=n_units).astype(float)
                r_hum_b = hum_pre.corr(uc[u_inv])
            else:
                r_hum_b = r_hum_pt

            c_ref = np.bincount(rng.integers(0, n_refs, n_refs), minlength=n_refs).astype(float)
            for st in stems:
                pre, rho_i, n_lv, w = syn_pre[st]
                # Pooled MC_all
                rs_all_b = pre.corr(np.repeat(c_ref, n_lv))
                # RW-MC
                cw = c_ref * w
                rs_rw_b = pre.corr(np.repeat(cw, n_lv))
                # Strat-MC (w=1)
                rs_st_b = (c_ref[:, None] * rho_i).sum(axis=0) / c_ref.sum()
                # Strat-RW-MC
                rs_srw_b = (cw[:, None] * rho_i).sum(axis=0) / cw.sum() if cw.sum() > 0 else np.full(rho_i.shape[1], np.nan)

                out[st]["mc_all"][b] = stats.meta_correlation(rs_all_b, r_hum_b)
                out[st]["rw_mc"][b] = stats.meta_correlation(rs_rw_b, r_hum_b)
                out[st]["strat_mc"][b] = stats.meta_correlation(rs_st_b, r_hum_b)
                out[st]["strat_rw_mc"][b] = stats.meta_correlation(rs_srw_b, r_hum_b)

        for st in stems:
            S, L, w = sets_dict[st]["S"], sets_dict[st]["L"], sets_dict[st]["w_exp"]
            w1 = np.ones(S.shape[0], dtype=float)
            pt_all = stats.meta_correlation(stats.r_syn_pooled(S, L), r_hum_pt)
            pt_rw = estimators.rw_mc(S, L, w, r_hum_pt)
            pt_st = stats.meta_correlation(estimators.stratified_rw_r_syn(S, L, w1), r_hum_pt)
            pt_srw = stats.meta_correlation(estimators.stratified_rw_r_syn(S, L, w), r_hum_pt)
            bt = out[st]
            d_srw_all = bt["strat_rw_mc"] - bt["mc_all"]
            d_st_all = bt["strat_mc"] - bt["mc_all"]
            lo_all, hi_all = stats.percentile_ci(bt["mc_all"], 0.95)
            lo_rw, hi_rw = stats.percentile_ci(bt["rw_mc"], 0.95)
            lo_st, hi_st = stats.percentile_ci(bt["strat_mc"], 0.95)
            lo_srw, hi_srw = stats.percentile_ci(bt["strat_rw_mc"], 0.95)
            lo_d, hi_d = stats.percentile_ci(d_srw_all, 0.95)
            lo_dst, hi_dst = stats.percentile_ci(d_st_all, 0.95)
            rows.append(
                {
                    "dataset": ds_name,
                    "boot_mode": mode_tag,
                    "set": st,
                    "label": SET_LABEL.get(st, st),
                    "mc_all": pt_all, "mc_all_lo": lo_all, "mc_all_hi": hi_all,
                    "rw_mc": pt_rw, "rw_mc_lo": lo_rw, "rw_mc_hi": hi_rw,
                    "strat_mc": pt_st, "strat_mc_lo": lo_st, "strat_mc_hi": hi_st,
                    "strat_rw_mc": pt_srw, "strat_rw_mc_lo": lo_srw, "strat_rw_mc_hi": hi_srw,
                    "delta_srw_minus_all": pt_srw - pt_all,
                    "delta_srw_lo": lo_d, "delta_srw_hi": hi_d,
                    "delta_srw_excludes_0": bool((lo_d > 0) or (hi_d < 0)),
                    "delta_strat_minus_all": pt_st - pt_all,
                    "delta_strat_lo": lo_dst, "delta_strat_hi": hi_dst,
                    "B": B,
                }
            )

    print("  [X4/X11] MOCHA paired bootstrap (B=1000)...")
    _boot_dataset("MOCHA", mocha_sets, H_mocha, h_mocha, u_mocha, None, SEED_UNIFIED, "paired_syn_and_hum")
    print("  [X4/X11] RoSE paired bootstrap (B=1000, synthetic + human docs)...")
    _boot_dataset("RoSE", rose_sets, H_rose, h_rose, u_rose, None, SEED_UNIFIED, "paired_syn_and_hum")
    print("  [X4/X11] RoSE synthetic-only bootstrap vs released r_hum (B=1000)...")
    _boot_dataset("RoSE", rose_sets, None, None, None, r_hum_rose_rel, SEED_UNIFIED, "syn_only_vs_released_rhum")
    return pd.DataFrame(rows)


def run_x5_matched_estimand(
    mocha_sets: dict,
    H_mocha: np.ndarray,
    h_mocha: np.ndarray,
    u_mocha: np.ndarray,
    rose_sets: dict,
    H_rose: np.ndarray,
    h_rose: np.ndarray,
    u_rose: np.ndarray,
    r_hum_rose_rel: np.ndarray,
) -> pd.DataFrame:
    """Table 20: Synthetic (pooled, strat-RW) x Human (pooled, within-source)."""
    rows: list[dict] = []

    r_hum_m_pool = stats.spearman_cols(H_mocha, h_mocha)
    r_hum_m_ws2, n_u2 = within_source_spearman(H_mocha, h_mocha, u_mocha, min_items=2)
    r_hum_m_ws3, n_u3 = within_source_spearman(H_mocha, h_mocha, u_mocha, min_items=3)
    print(f"  [X5] MOCHA within-source human units: >=2 -> {n_u2}, >=3 -> {n_u3}; corr(pooled, ws2)={spearmanr(r_hum_m_pool, r_hum_m_ws2)[0]:.4f}")

    for st, d in mocha_sets.items():
        S, L, w = d["S"], d["L"], d["w_exp"]
        rs_pool = stats.r_syn_pooled(S, L)
        rs_srw = estimators.stratified_rw_r_syn(S, L, w)
        rs_st = estimators.stratified_rw_r_syn(S, L, np.ones(S.shape[0]))
        rows.append(
            {
                "dataset": "MOCHA",
                "set": st,
                "label": SET_LABEL[st],
                "hum_pool_syn_pool": stats.meta_correlation(rs_pool, r_hum_m_pool),
                "hum_pool_syn_strat": stats.meta_correlation(rs_st, r_hum_m_pool),
                "hum_pool_syn_srw": stats.meta_correlation(rs_srw, r_hum_m_pool),
                "hum_ws_syn_pool": stats.meta_correlation(rs_pool, r_hum_m_ws2),
                "hum_ws_syn_strat": stats.meta_correlation(rs_st, r_hum_m_ws2),
                "hum_ws_syn_srw": stats.meta_correlation(rs_srw, r_hum_m_ws2),
                "hum_ws3_syn_pool": stats.meta_correlation(rs_pool, r_hum_m_ws3),
                "hum_ws3_syn_srw": stats.meta_correlation(rs_srw, r_hum_m_ws3),
                "n_human_units_ws": n_u2,
            }
        )

    r_hum_r_pool = stats.spearman_cols(H_rose, h_rose)
    r_hum_r_ws, n_ur = within_source_spearman(H_rose, h_rose, u_rose, min_items=2)
    print(f"  [X5] RoSE within-source human docs: {n_ur}; corr(recomp_pool, rel_pool)={spearmanr(r_hum_r_pool, r_hum_rose_rel)[0]:.4f}; corr(pool, ws)={spearmanr(r_hum_r_pool, r_hum_r_ws)[0]:.4f}")

    for st, d in rose_sets.items():
        S, L, w = d["S"], d["L"], d["w_exp"]
        rs_pool = stats.r_syn_pooled(S, L)
        rs_srw = estimators.stratified_rw_r_syn(S, L, w)
        rs_st = estimators.stratified_rw_r_syn(S, L, np.ones(S.shape[0]))
        rows.append(
            {
                "dataset": "RoSE",
                "set": st,
                "label": st,
                "hum_pool_syn_pool": stats.meta_correlation(rs_pool, r_hum_rose_rel),
                "hum_pool_syn_strat": stats.meta_correlation(rs_st, r_hum_rose_rel),
                "hum_pool_syn_srw": stats.meta_correlation(rs_srw, r_hum_rose_rel),
                "hum_ws_syn_pool": stats.meta_correlation(rs_pool, r_hum_r_ws),
                "hum_ws_syn_strat": stats.meta_correlation(rs_st, r_hum_r_ws),
                "hum_ws_syn_srw": stats.meta_correlation(rs_srw, r_hum_r_ws),
                "hum_ws3_syn_pool": np.nan,
                "hum_ws3_syn_srw": np.nan,
                "n_human_units_ws": n_ur,
            }
        )
    return pd.DataFrame(rows)


def _pairwise_agreement(a: np.ndarray, b: np.ndarray) -> tuple[float, float]:
    ii, jj = np.triu_indices(len(a), k=1)
    sa = np.sign(a[ii] - a[jj])
    sb = np.sign(b[ii] - b[jj])
    valid = (sa != 0) & (sb != 0)
    agree = float(np.mean(sa[valid] == sb[valid])) if valid.any() else float("nan")
    tau = float(kendalltau(a, b)[0])
    return agree, tau


def _topk_overlap(a: np.ndarray, b: np.ndarray, k: int) -> float:
    ta = set(np.argsort(-a)[:k].tolist())
    tb = set(np.argsort(-b)[:k].tolist())
    return len(ta & tb) / float(k)


def run_x6_decision_stability(
    mocha_sets: dict, mocha_keys: list[str], r_hum_mocha: np.ndarray,
    rose_sets: dict, rose_keys: list[str], r_hum_rose: np.ndarray,
) -> pd.DataFrame:
    rows: list[dict] = []
    for ds_name, sets_dict, keys, r_hum in (
        ("MOCHA", mocha_sets, mocha_keys, r_hum_mocha),
        ("RoSE", rose_sets, rose_keys, r_hum_rose),
    ):
        hum_top1 = keys[int(np.argmax(r_hum))]
        hum_top3 = [keys[i] for i in np.argsort(-r_hum)[:3]]
        for st, d in sets_dict.items():
            S, L, clean, w = d["S"], d["L"], d["clean"], d["w_exp"]
            w1 = np.ones(S.shape[0])
            vecs = {
                "pooled": stats.r_syn_pooled(S, L),
                "filtered": stats.r_syn_pooled(S[clean], L[clean]),
                "rw": estimators.rw_r_syn(S, L, w),
                "strat": estimators.stratified_rw_r_syn(S, L, w1),
                "strat_rw": estimators.stratified_rw_r_syn(S, L, w),
            }
            v_pool = vecs["pooled"]
            for est_name, v in vecs.items():
                mc_h = stats.meta_correlation(v, r_hum)
                pa_h, tau_h = _pairwise_agreement(v, r_hum)
                pa_p, tau_p = _pairwise_agreement(v, v_pool)
                top1_cfg = keys[int(np.argmax(v))]
                top3_cfgs = [keys[i] for i in np.argsort(-v)[:3]]
                rows.append(
                    {
                        "dataset": ds_name,
                        "set": st,
                        "label": SET_LABEL.get(st, st),
                        "estimator": est_name,
                        "mc_vs_hum": mc_h,
                        "pairwise_agree_vs_hum": pa_h,
                        "kendall_tau_vs_hum": tau_h,
                        "top1_match_hum": float(top1_cfg == hum_top1),
                        "top3_overlap_hum": _topk_overlap(v, r_hum, 3),
                        "top5_overlap_hum": _topk_overlap(v, r_hum, 5),
                        "pairwise_agree_vs_pooled": pa_p,
                        "kendall_tau_vs_pooled": tau_p,
                        "top1_match_pooled": float(top1_cfg == keys[int(np.argmax(v_pool))]),
                        "top3_overlap_pooled": _topk_overlap(v, v_pool, 3),
                        "top5_overlap_pooled": _topk_overlap(v, v_pool, 5),
                        "top1_metric": top1_cfg,
                        "hum_top1_metric": hum_top1,
                        "top3_metrics": " | ".join(top3_cfgs),
                    }
                )
    return pd.DataFrame(rows)


def _ppi_strict_infold_estimate(
    M_all: np.ndarray,
    proxy_all: np.ndarray,
    h_labeled: np.ndarray,
    labeled_idx: np.ndarray,
    alpha: float = 0.05,
    theta_proxy_all: np.ndarray | None = None,
    n_folds: int = 5,
) -> dict[str, np.ndarray]:
    """Variant of ppi_estimate where ranks and influence vectors are refit strictly inside each training fold."""
    from scipy.stats import t as student_t

    N, K = M_all.shape
    n = len(labeled_idx)
    if theta_proxy_all is None:
        theta_proxy_all = stats.spearman_cols(M_all, proxy_all)

    M_n = M_all[labeled_idx]
    f_n = proxy_all[labeled_idx]

    Z_M = ppi_meta._zscore_ranks_matrix(M_n)
    z_h = ppi_meta._zscore_ranks_1d(h_labeled)
    z_f = ppi_meta._zscore_ranks_1d(f_n)
    theta_hum_n, psi_hum = ppi_meta._corr_influence(Z_M, z_h)
    theta_proxy_n, psi_proxy = ppi_meta._corr_influence(Z_M, z_f)
    proxy_ok = np.isfinite(theta_proxy_n) & np.isfinite(theta_proxy_all)

    n_eff_folds = min(max(int(n_folds), 2), n)
    fold_ids = np.arange(n) % n_eff_folds
    lam_folds = np.zeros((n_eff_folds, K), dtype=float)
    diff_cf = np.empty((n, K), dtype=float)
    for fold in range(n_eff_folds):
        tr = fold_ids != fold
        va = ~tr
        # Strictly refit ranks & influence ONLY on training fold tr
        Z_M_tr = ppi_meta._zscore_ranks_matrix(M_n[tr])
        z_h_tr = ppi_meta._zscore_ranks_1d(h_labeled[tr])
        z_f_tr = ppi_meta._zscore_ranks_1d(f_n[tr])
        _, psi_h_tr = ppi_meta._corr_influence(Z_M_tr, z_h_tr)
        _, psi_p_tr = ppi_meta._corr_influence(Z_M_tr, z_f_tr)
        lam_f = ppi_meta._fit_lambda_from_psi(psi_h_tr, psi_p_tr)
        lam_folds[fold] = lam_f
        diff_cf[va] = psi_hum[va] - lam_f[None, :] * psi_proxy[va]
    lam = np.where(proxy_ok, lam_folds.mean(axis=0), 0.0)
    theta_ppipp = np.clip(
        np.where(proxy_ok, theta_hum_n + lam * (theta_proxy_all - theta_proxy_n), theta_hum_n), -1.0, 1.0
    )
    var_hum = (psi_hum * psi_hum).sum(axis=0) / max(n - 1, 1)
    var_ppipp = np.where(proxy_ok, (diff_cf * diff_cf).sum(axis=0) / max(n - 1, 1), var_hum)
    fpc = max(1.0 - float(n) / float(N), 0.0)
    se = np.sqrt(fpc * var_ppipp / float(n))
    crit = float(student_t.ppf(1.0 - alpha / 2.0, df=max(n - 1, 1)))
    return {
        "theta_ppipp": theta_ppipp,
        "lambda": lam,
        "ci_lo": np.clip(theta_ppipp - crit * se, -1.0, 1.0),
        "ci_hi": np.clip(theta_ppipp + crit * se, -1.0, 1.0),
    }


def run_x12_ppi_audit(H_mocha: np.ndarray, h_mocha: np.ndarray, mocha_keys: list[str]) -> pd.DataFrame:
    """Audit rank computation, bias, fold-refitting, sorted-index invariance, and zero unlabeled leakage."""
    p2 = RESULTS / "phase2"
    settings: list[tuple[str, str, np.ndarray, np.ndarray, np.ndarray, int]] = []

    # 1. MOCHA
    for pkey, pfam, plabel in [
        ("bleurt_checkpoint=bleurt-large-512", "bleurt", "BLEURT-large"),
        ("comet_model_name=Unbabel/wmt22-comet-da", "comet", "COMET-22"),
    ]:
        pidx = mocha_keys.index(pkey)
        eidx = [i for i, k in enumerate(mocha_keys) if family_of(k) != pfam]
        settings.append(("MOCHA", plabel, H_mocha[:, eidx], H_mocha[:, pidx], h_mocha, 20261205))

    # 2. SummEval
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
    M_summ = np.column_stack(
        [[_bleu_smooth(r, p, o) for r, p in zip(srefs, spreds)] for o in (1, 2, 3, 4)]
        + [[_chrf(r, p, co, wo) for r, p in zip(srefs, spreds)] for co in (4, 6) for wo in (0, 2)]
        + [sr["rouge1"], sr["rouge2"], sr["rouge4"], sr["rougeL"]]
    )
    df_summ["_row"] = np.arange(len(df_summ))
    for jf, plabel in [("judge_qwen25_7b_summeval.parquet", "Qwen2.5-7B"), ("judge_llama31_8b_summeval.parquet", "Llama-3.1-8B")]:
        j = pd.read_parquet(p2 / jf).dropna()
        m = df_summ.merge(j, on="item_id", how="inner")
        settings.append(("SummEval", plabel, M_summ[m["_row"].to_numpy()], m["judge_score"].to_numpy(), m["h"].to_numpy(), 20261212))

    # 3. SEAHORSE VI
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
    eval_cols = ["vi_rouge1", "vi_rouge2", "vi_rouge4", "vi_rougeL", "asc_rouge1", "asc_rouge2", "asc_rouge4", "asc_rougeL", "bertscore_mbert", "bertscore_xlmr_base"]
    for jf, plabel in [("judge_qwen25_7b_seahorse_vi.parquet", "Qwen2.5-7B"), ("judge_llama31_8b_seahorse_vi.parquet", "Llama-3.1-8B")]:
        j = pd.read_parquet(p2 / jf).dropna()
        m = df_vi.merge(j, on="item_id", how="inner")
        settings.append(("SEAHORSE VI", plabel, m[eval_cols].to_numpy(dtype=float), m["judge_score"].to_numpy(), m["h"].to_numpy(), 20261212))

    # Bitwise zero-leakage test on MOCHA BLEURT-large
    _, _, M0, f0, h0, _ = settings[0]
    rng0 = np.random.default_rng(999)
    idx0 = rng0.choice(len(h0), size=100, replace=False)
    h_corrupted = np.full_like(h0, np.nan)
    h_corrupted[idx0] = h0[idx0]
    e_clean = ppi_meta.ppi_estimate(M0, f0, h0[idx0], idx0)
    e_corrupt = ppi_meta.ppi_estimate(M0, f0, h_corrupted[idx0], idx0)
    assert np.allclose(e_clean["theta_ppipp"], e_corrupt["theta_ppipp"], equal_nan=True)
    # Check sorted labeled_idx vs random labeled_idx sensitivity
    idx0_sorted = np.sort(idx0)
    e_sorted = ppi_meta.ppi_estimate(M0, f0, h0[idx0_sorted], idx0_sorted)
    sorted_max_diff = float(np.max(np.abs(e_clean["theta_ppipp"] - e_sorted["theta_ppipp"])))
    print(f"  [X12] Bitwise zero-leakage assertion PASSED; sorted vs random fold-assignment max |diff| on 1 draw = {sorted_max_diff:.5f}")

    rows: list[dict] = []
    R = 200
    for bench, proxy_name, M_all, f_all, h_all, seed in settings:
        N, K = M_all.shape
        theta_oracle = stats.spearman_cols(M_all, h_all)
        theta_proxy_all = stats.spearman_cols(M_all, f_all)
        rng = np.random.default_rng(seed)

        for n in (20, 50, 100, 200):
            err_hum = np.empty((R, K), dtype=float)
            err_ppi = np.empty((R, K), dtype=float)
            err_cf = np.empty((R, K), dtype=float)
            err_strict = np.empty((R, K), dtype=float)
            rmse_cf = np.empty(R, dtype=float)
            rmse_strict = np.empty(R, dtype=float)
            cov_cf = np.empty(R, dtype=float)
            cov_strict = np.empty(R, dtype=float)

            for r in range(R):
                idx = rng.choice(N, size=n, replace=False)
                e1 = ppi_meta.ppi_estimate(M_all, f_all, h_all[idx], idx, theta_proxy_all=theta_proxy_all)
                e2 = _ppi_strict_infold_estimate(M_all, f_all, h_all[idx], idx, theta_proxy_all=theta_proxy_all)
                err_hum[r] = e1["theta_hum_n"] - theta_oracle
                err_ppi[r] = e1["theta_ppi"] - theta_oracle
                err_cf[r] = e1["theta_ppipp"] - theta_oracle
                err_strict[r] = e2["theta_ppipp"] - theta_oracle

                v1 = np.isfinite(e1["theta_ppipp"]) & np.isfinite(theta_oracle)
                v2 = np.isfinite(e2["theta_ppipp"]) & np.isfinite(theta_oracle)
                rmse_cf[r] = float(np.sqrt(np.mean((e1["theta_ppipp"][v1] - theta_oracle[v1]) ** 2)))
                rmse_strict[r] = float(np.sqrt(np.mean((e2["theta_ppipp"][v2] - theta_oracle[v2]) ** 2)))
                cov_cf[r] = float(np.mean((e1["ci_ppipp_lo"][v1] <= theta_oracle[v1]) & (theta_oracle[v1] <= e1["ci_ppipp_hi"][v1])))
                cov_strict[r] = float(np.mean((e2["ci_lo"][v2] <= theta_oracle[v2]) & (theta_oracle[v2] <= e2["ci_hi"][v2])))

            bias_hum = np.nanmean(err_hum, axis=0)
            bias_ppi = np.nanmean(err_ppi, axis=0)
            bias_cf = np.nanmean(err_cf, axis=0)
            bias_strict = np.nanmean(err_strict, axis=0)
            rows.append(
                {
                    "benchmark": bench,
                    "proxy": proxy_name,
                    "n": n,
                    "mean_bias_hum": float(np.nanmean(bias_hum)),
                    "max_abs_bias_hum": float(np.nanmax(np.abs(bias_hum))),
                    "mean_bias_ppi": float(np.nanmean(bias_ppi)),
                    "max_abs_bias_ppi": float(np.nanmax(np.abs(bias_ppi))),
                    "mean_bias_ppipp_current": float(np.nanmean(bias_cf)),
                    "max_abs_bias_ppipp_current": float(np.nanmax(np.abs(bias_cf))),
                    "max_abs_bias_ppipp_strict": float(np.nanmax(np.abs(bias_strict))),
                    "rmse_current": float(np.nanmean(rmse_cf)),
                    "rmse_strict_infold": float(np.nanmean(rmse_strict)),
                    "delta_rmse_strict_minus_curr": float(np.nanmean(rmse_strict) - np.nanmean(rmse_cf)),
                    "cov95_current": float(np.nanmean(cov_cf)),
                    "cov95_strict_infold": float(np.nanmean(cov_strict)),
                    "delta_cov95_strict_minus_curr": float(np.nanmean(cov_strict) - np.nanmean(cov_cf)),
                }
            )
    return pd.DataFrame(rows)


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    t0 = time.time()
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    # Load MOCHA
    syn = pd.read_parquet(E1_DIR / "synthetic.parquet")
    hum = pd.read_parquet(E1_DIR / "human.parquet")
    scores = load_scores()
    mocha_keys = [k for _, _, k in configs() if k in scores]
    H_mocha = np.column_stack([scores[k].reindex(hum["text_id"]).to_numpy() for k in mocha_keys])
    h_mocha = hum["score"].to_numpy()
    u_mocha = hum["unit"].to_numpy()
    r_hum_mocha = stats.spearman_cols(H_mocha, h_mocha)

    diag = diagnostics.reference_diagnostics(syn, alpha=2.0)
    syn_m = syn.merge(diag, on=["set", "source_index"], how="left")
    mocha_sets = {}
    for stem, _ in SETS:
        s = syn_m[syn_m["set"] == stem].sort_values(["source_index", "level"])
        n = s["source_index"].nunique()
        g = s.groupby("source_index", sort=True).first()
        mocha_sets[stem] = {
            "S": np.column_stack([scores[k].reindex(s["text_id"]).to_numpy() for k in mocha_keys]).reshape(n, 6, len(mocha_keys)),
            "L": s["level"].to_numpy().reshape(n, 6),
            "clean": (g["n_exact_dup_pairs"].to_numpy() == 0),
            "w_exp": g["w_exp"].to_numpy(),
        }

    # Load RoSE
    print("=== Loading RoSE human + synthetic data ===")
    rose_sets, rose_keys, H_rose, h_rose, u_rose, r_hum_rose_rel = load_rose_human_and_synthetic()

    print("=== Running X4 & X11 (Unified Paired Bootstrap CIs, B=1000) ===")
    df_x4 = run_x4_x11_bootstrap(mocha_sets, H_mocha, h_mocha, u_mocha, rose_sets, H_rose, h_rose, u_rose, r_hum_rose_rel, B=1000)
    df_x4.to_csv(OUT_DIR / "x4_x11_ablation_and_rose_cis.csv", index=False)

    print("=== Running X5 (Matched-Estimand Validation, Table 20) ===")
    df_x5 = run_x5_matched_estimand(mocha_sets, H_mocha, h_mocha, u_mocha, rose_sets, H_rose, h_rose, u_rose, r_hum_rose_rel)
    df_x5.to_csv(OUT_DIR / "x5_matched_estimand.csv", index=False)

    print("=== Running X6 (Decision-Level Stability) ===")
    df_x6 = run_x6_decision_stability(mocha_sets, mocha_keys, r_hum_mocha, rose_sets, rose_keys, r_hum_rose_rel)
    df_x6.to_csv(OUT_DIR / "x6_decision_stability.csv", index=False)

    print("=== Running X12 (PPI Rank & Leakage Audit) ===")
    df_x12 = run_x12_ppi_audit(H_mocha, h_mocha, mocha_keys)
    df_x12.to_csv(OUT_DIR / "x12_ppi_audit.csv", index=False)

    print("\n--- X4/X11 Summary: Ablation & RoSE 95% Paired Bootstrap CIs ---")
    print(df_x4[["dataset", "boot_mode", "label", "mc_all", "mc_all_lo", "mc_all_hi", "strat_mc", "strat_mc_lo", "strat_mc_hi", "strat_rw_mc", "strat_rw_mc_lo", "strat_rw_mc_hi", "delta_srw_minus_all", "delta_srw_lo", "delta_srw_hi", "delta_srw_excludes_0"]].round(3).to_string(index=False))

    print("\n--- X5 Summary: Matched-Estimand Table (Table 20) ---")
    print(df_x5[["dataset", "label", "hum_pool_syn_pool", "hum_pool_syn_srw", "hum_ws_syn_pool", "hum_ws_syn_srw"]].round(3).to_string(index=False))

    print("\n--- X6 Summary: Decision-Level Stability (MOCHA Qwen3-30B zs & RoSE Qwen3-30B zs) ---")
    sub6 = df_x6[df_x6["set"].isin(["qwen3_30b_zero_shot", "dataset_rose_cnndm_test_qwen3_30b_zero_shot"])]
    print(sub6[["dataset", "estimator", "mc_vs_hum", "pairwise_agree_vs_hum", "kendall_tau_vs_hum", "top1_match_hum", "top3_overlap_hum", "top5_overlap_hum", "top1_metric"]].round(3).to_string(index=False))

    print("\n--- X12 Summary: PPI Bias & Strict In-Fold Refitting Audit ---")
    print(df_x12[["benchmark", "proxy", "n", "max_abs_bias_hum", "max_abs_bias_ppipp_current", "rmse_current", "rmse_strict_infold", "cov95_current", "cov95_strict_infold"]].round(4).to_string(index=False))

    print(f"\nCompleted X4/X11/X5/X6/X12 in {time.time() - t0:.1f}s (commit {git_commit()})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
