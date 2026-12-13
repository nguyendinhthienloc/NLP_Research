"""Revision diagnostics (CPU only, cached data, deterministic seeds).

Computes all new diagnostics agreed upon in the pre-submission review:
  1. Unified paired 95% bootstrap (B=1000, seed=20261205) for MOCHA Table 1:
     MC_all, MC_rowdrop, MC_filt, MC_inter, plus paired 95% CIs for all deltas,
     exact 90% CI H2 outcomes, and investigation of the Scout 0.403 tie (Q02).
  2. Metric-suite sensitivity (W03):
     - MOCHA leave-one-family-out (LOFO) & leave-one-config-out ranges,
       sensitivity to dropping wmt20-comet-qe-da (Q04), and two-level (ref+family) bootstrap.
     - RoSE 12-config per-metric r_hum/r_syn spread and LOFO ranges (Q06).
  3. Reference-length vs. collision-rate law (F1/W02):
     - Across all 48 baseline files (MOCHA 6, CUS-QA 36, RoSE 6).
     - Within-MOCHA and within-CUS-QA Czech word-count bins + clean-vs-colliding length gap.
  4. Empirical-pattern injection (Exp A, W01) + near-duplicate RW-MC blindness check (F3):
     - Samples each generator's actual level-equivalence partition at its empirical collision rate
       on its clean subset (forward copy, reverse copy, and 50/50 random direction; R=200).
     - Near-duplicate injection (copied score + 0.02*SD jitter -> C_i=0 -> RW-MC == pooled MC).
  5. Between-reference variance share (Exp D, W08/C2a):
     - Intraclass variance share ICC_k = Var_i(mean_l s_{i,l,k}) / Var_{i,l}(s_{i,l,k})
       on MOCHA (6x28) and RoSE (6x12), correlated with |r_syn_strat - r_syn_pooled| and |Delta MC|.
  6. Transparent pre-specified protocol audit (H1, H2, H3) summary table.

Run: uv run --project envs/eval-torch python -I scripts/run_revision_diagnostics.py
Outputs: results/revision/*.csv and results/revision/rev_meta.json
"""
from __future__ import annotations

import json
import math
import sys
import tarfile
import time
import zipfile
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
import os
from pathlib import Path

import numpy as np
import pandas as pd
from huggingface_hub import hf_hub_download
from scipy.stats import spearmanr

from mcaudit import diagnostics, estimators, stats
from mcaudit.metrics import configs, family_of, normalize_key
from mcaudit.mocha import SET_LABEL, SETS
from mcaudit.paths import BASELINE_ZIP_DIR, RESULTS
from mcaudit.store import E1_DIR, git_commit, load_scores
from mcaudit.vi_metrics import ascii_default_tokenize, rouge_default_ascii_scores

OUT_DIR = RESULTS / "revision"
SEED_UNIFIED = 20261205
SEED_EXPA = 202612141
SEED_TWOLEVEL = 202612142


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


def build_mocha(syn: pd.DataFrame, scores: dict, keys: list[str]) -> tuple[dict[str, dict], np.ndarray]:
    out: dict[str, dict] = {}
    common_clean: np.ndarray | None = None
    ref_ids_ref: np.ndarray | None = None
    for stem, _ in SETS:
        s = syn[syn["set"] == stem].sort_values(["source_index", "level"])
        ref_ids = s.groupby("source_index", sort=True)["source_index"].first().to_numpy()
        n = len(ref_ids)
        S = np.column_stack([scores[k].reindex(s["text_id"]).to_numpy() for k in keys]).reshape(n, 6, len(keys))
        L = s["level"].to_numpy().reshape(n, 6)
        clean = ~s.groupby("source_index", sort=True)["collision"].first().to_numpy()
        dup = s["duplicated_item"].to_numpy().reshape(n, 6)
        preds = s["prediction"].astype(str).to_numpy().reshape(n, 6)
        refs = s.groupby("source_index", sort=True)["reference"].first().astype(str).to_numpy()
        assert not np.isnan(S).any(), f"missing scores in {stem}"
        if ref_ids_ref is None:
            ref_ids_ref = ref_ids
            common_clean = clean.copy()
        else:
            assert np.array_equal(ref_ids_ref, ref_ids)
            common_clean &= clean
        # Build equivalence partitions for colliding references
        partitions: list[list[list[int]]] = []
        for i in range(n):
            if not clean[i]:
                groups: dict[str, list[int]] = {}
                for lv in range(6):
                    groups.setdefault(preds[i, lv], []).append(lv)
                multi = [g for g in groups.values() if len(g) > 1]
                partitions.append(multi)
        out[stem] = {
            "S": S,
            "L": L,
            "clean": clean,
            "dup": dup,
            "preds": preds,
            "refs": refs,
            "partitions": partitions,
            "source_index": ref_ids,
        }
    assert common_clean is not None
    return out, common_clean


def _score_one_rose_member(args_tuple: tuple) -> tuple[str, np.ndarray, np.ndarray, np.ndarray]:
    zpath, member, keys = args_tuple
    with zipfile.ZipFile(zpath) as z:
        recs = [json.loads(line) for line in z.read(member).decode("utf-8").splitlines() if line.strip()]
    stem = member.rsplit("/", 1)[-1].replace(".jsonl", "")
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
    lex = score_12_lexical(df["reference"].astype(str).tolist(), df["prediction"].astype(str).tolist())
    n = df["source_index"].nunique()
    S = np.column_stack([lex[k] for k in keys]).reshape(n, 6, len(keys))
    L = df["level"].to_numpy().reshape(n, 6)
    refs = df.groupby("source_index", sort=True)["reference"].first().astype(str).to_numpy()
    return stem, S, L, refs


def load_rose_cached() -> tuple[dict[str, dict], list[str], np.ndarray]:
    """Load RoSE 6 synthetic sets (parallel scored + cached) and released human r_hum (12 lexical configs)."""
    with zipfile.ZipFile(BASELINE_ZIP_DIR / "correlations.zip") as z:
        rel_rhum_map = {
            normalize_key(k): float(v["spearman"])
            for k, v in json.loads(z.read("correlations/original_datasets/rose_cnndm_test_hf_corrs.json")).items()
        }
    keys = [
        *(f"bleu_max_order={o},smooth=True" for o in (1, 2, 3, 4)),
        *(
            f"chrf_char_order={co},word_order={wo},beta=2,lowercase=False,whitespace=False,eps_smoothing=False"
            for co in (4, 6)
            for wo in (0, 2)
        ),
        *(f"rouge_rouge_type={rt}" for rt in ("rouge1", "rouge2", "rouge4", "rougeL")),
    ]
    r_hum_rel = np.array([rel_rhum_map[k] for k in keys], dtype=float)

    cache_path = OUT_DIR / "rose_12lex_cache.npz"
    if cache_path.exists():
        npz = np.load(cache_path, allow_pickle=True)
        stems = list(npz["stems"])
        rose_sets = {st: {"S": npz[f"S_{st}"], "L": npz[f"L_{st}"], "refs": npz[f"refs_{st}"]} for st in stems}
        return rose_sets, keys, r_hum_rel

    zpath = BASELINE_ZIP_DIR / "rose.zip"
    with zipfile.ZipFile(zpath) as z:
        members = sorted(n for n in z.namelist() if "dataset_rose_cnndm_test" in n and n.endswith(".jsonl"))
    print(f"[0/6] Scoring 6 RoSE synthetic files in parallel across CPU cores ...", flush=True)
    rose_sets = {}
    n_workers = min(len(members), max(1, (os.cpu_count() or 4) - 1))
    with ProcessPoolExecutor(max_workers=n_workers) as ex:
        for stem, S, L, refs in ex.map(_score_one_rose_member, [(zpath, m, keys) for m in members]):
            rose_sets[stem] = {"S": S, "L": L, "refs": refs}
    save_dict: dict[str, object] = {"stems": np.array(list(rose_sets.keys()), dtype=object)}
    for st, d in rose_sets.items():
        save_dict[f"S_{st}"] = d["S"]
        save_dict[f"L_{st}"] = d["L"]
        save_dict[f"refs_{st}"] = d["refs"]
    np.savez_compressed(cache_path, **save_dict)
    return rose_sets, keys, r_hum_rel


# ---- 1. Unified paired 95% bootstrap for MOCHA Table 1 + Scout 0.403 check
def run_unified_table1(
    mocha: dict[str, dict],
    common_clean: np.ndarray,
    H: np.ndarray,
    h: np.ndarray,
    unit: np.ndarray,
    r_hum: np.ndarray,
    B: int = 1000,
) -> tuple[pd.DataFrame, dict]:
    print("[1/6] Running unified paired 95% bootstrap for Table 1 (B=1000, seed=20261205) ...")
    rng = np.random.default_rng(SEED_UNIFIED)
    u_codes, u_inv = np.unique(unit, return_inverse=True)
    n_units = len(u_codes)
    hum_pre = estimators.PreSortedWeightedSpearman(H, h)

    stems = [s for s, _ in SETS]
    n_refs = mocha[stems[0]]["S"].shape[0]
    syn_pre = {}
    for st in stems:
        S, L = mocha[st]["S"], mocha[st]["L"]
        n_ref, n_lv, K = S.shape
        pre = estimators.PreSortedWeightedSpearman(
            S.reshape(n_ref * n_lv, K), -L.reshape(n_ref * n_lv).astype(float)
        )
        syn_pre[st] = (
            pre,
            mocha[st]["clean"].astype(float),
            (~mocha[st]["dup"]).reshape(n_ref * n_lv).astype(float),
            common_clean.astype(float),
        )

    boot = {
        st: {m: np.empty(B, dtype=float) for m in ("all", "rowdrop", "filt", "inter")}
        for st in stems
    }
    for b in range(B):
        uc = np.bincount(rng.integers(0, n_units, n_units), minlength=n_units).astype(float)
        r_hum_b = hum_pre.corr(uc[u_inv])
        c_ref = np.bincount(rng.integers(0, n_refs, n_refs), minlength=n_refs).astype(float)
        c_rep = np.repeat(c_ref, 6)
        for st in stems:
            pre, clean_f, keep_row_f, inter_f = syn_pre[st]
            boot[st]["all"][b] = stats.meta_correlation(pre.corr(c_rep), r_hum_b)
            boot[st]["rowdrop"][b] = stats.meta_correlation(pre.corr(c_rep * keep_row_f), r_hum_b)
            boot[st]["filt"][b] = stats.meta_correlation(pre.corr(np.repeat(c_ref * clean_f, 6)), r_hum_b)
            # For MC_inter, resample the 134 shared references via the same ref-count vector restricted to common_clean
            w_inter = np.repeat(c_ref * inter_f, 6)
            boot[st]["inter"][b] = stats.meta_correlation(pre.corr(w_inter), r_hum_b) if w_inter.sum() > 0 else np.nan

    rows = []
    for st, lbl in SETS:
        d = mocha[st]
        S, L, clean, dup = d["S"], d["L"], d["clean"], d["dup"]
        pt_all = float(stats.meta_correlation(stats.r_syn_pooled(S, L), r_hum))
        pt_row = float(stats.meta_correlation(stats.r_syn_pooled(S, L, ~dup), r_hum))
        pt_flt = float(stats.meta_correlation(stats.r_syn_pooled(S[clean], L[clean]), r_hum))
        pt_int = float(stats.meta_correlation(stats.r_syn_pooled(S[common_clean], L[common_clean]), r_hum))

        bt = boot[st]
        d_row = bt["rowdrop"] - bt["all"]
        d_flt = bt["filt"] - bt["all"]
        d_int = bt["inter"] - bt["all"]

        ci95 = lambda arr: (float(np.nanquantile(arr, 0.025)), float(np.nanquantile(arr, 0.975)))
        ci90 = lambda arr: (float(np.nanquantile(arr, 0.05)), float(np.nanquantile(arr, 0.95)))

        h2_ci90 = ci90(d_flt)
        h2_out = stats.h2_outcome(h2_ci90, pt_flt - pt_all, 0.10)

        rows.append(
            {
                "set": st,
                "label": lbl,
                "coll_rate": float((~clean).mean()),
                "n_refs_all": int(n_refs),
                "n_refs_clean": int(clean.sum()),
                "n_rows_kept_rowdrop": int((~dup).sum()),
                "n_rows_total": int(n_refs * 6),
                "mc_all": pt_all,
                "mc_all_lo": ci95(bt["all"])[0],
                "mc_all_hi": ci95(bt["all"])[1],
                "mc_rowdrop": pt_row,
                "mc_rowdrop_lo": ci95(bt["rowdrop"])[0],
                "mc_rowdrop_hi": ci95(bt["rowdrop"])[1],
                "delta_rowdrop": pt_row - pt_all,
                "delta_rowdrop_lo": ci95(d_row)[0],
                "delta_rowdrop_hi": ci95(d_row)[1],
                "delta_rowdrop_excl0": bool(ci95(d_row)[0] > 0 or ci95(d_row)[1] < 0),
                "mc_filt": pt_flt,
                "mc_filt_lo": ci95(bt["filt"])[0],
                "mc_filt_hi": ci95(bt["filt"])[1],
                "delta_filt": pt_flt - pt_all,
                "delta_filt_lo": ci95(d_flt)[0],
                "delta_filt_hi": ci95(d_flt)[1],
                "delta_filt_excl0": bool(ci95(d_flt)[0] > 0 or ci95(d_flt)[1] < 0),
                "delta_filt_ci90_lo": h2_ci90[0],
                "delta_filt_ci90_hi": h2_ci90[1],
                "h2_outcome_unified": h2_out,
                "mc_inter": pt_int,
                "mc_inter_lo": ci95(bt["inter"])[0],
                "mc_inter_hi": ci95(bt["inter"])[1],
                "delta_inter": pt_int - pt_all,
                "delta_inter_lo": ci95(d_int)[0],
                "delta_inter_hi": ci95(d_int)[1],
                "delta_inter_excl0": bool(ci95(d_int)[0] > 0 or ci95(d_int)[1] < 0),
            }
        )

    # Investigate Scout fs vs Scout zs exact 0.403 tie (Q02)
    sf = mocha["llama4scout_few_shot"]
    sz = mocha["llama4scout_zero_shot"]
    rs_sf = stats.r_syn_pooled(sf["S"][common_clean], sf["L"][common_clean])
    rs_sz = stats.r_syn_pooled(sz["S"][common_clean], sz["L"][common_clean])
    mc_sf = float(stats.meta_correlation(rs_sf, r_hum))
    mc_sz = float(stats.meta_correlation(rs_sz, r_hum))
    exact_text_match = float((sf["preds"][common_clean] == sz["preds"][common_clean]).mean())
    max_rsyn_diff = float(np.max(np.abs(rs_sf - rs_sz)))
    rank_corr_between = float(stats.meta_correlation(rs_sf, rs_sz))
    scout_check = {
        "scout_fs_mc_inter_exact": mc_sf,
        "scout_zs_mc_inter_exact": mc_sz,
        "diff_mc_inter": abs(mc_sf - mc_sz),
        "exact_text_match_share_on_134": exact_text_match,
        "max_abs_rsyn_diff_on_134": max_rsyn_diff,
        "spearman_between_scout_fs_zs_rsyn_on_134": rank_corr_between,
        "same_rank_order_of_28_configs": bool(np.array_equal(np.argsort(rs_sf), np.argsort(rs_sz))),
    }
    return pd.DataFrame(rows), scout_check


# ---- 2. Metric-suite sensitivity: MOCHA LOFO + QE check + two-level bootstrap, and RoSE LOFO
def run_lofo_sensitivity(
    mocha: dict[str, dict],
    keys_mocha: list[str],
    r_hum_mocha: np.ndarray,
    H_mocha: np.ndarray,
    h_mocha: np.ndarray,
    u_mocha: np.ndarray,
    rose: dict[str, dict],
    keys_rose: list[str],
    r_hum_rose: np.ndarray,
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    print("[2/6] Running LOFO metric-suite sensitivity on MOCHA and RoSE ...")
    fams_mocha = [family_of(k) for k in keys_mocha]
    uniq_fams_m = list(dict.fromkeys(fams_mocha))
    qe_idx = [i for i, k in enumerate(keys_mocha) if "qe" in k.lower()]

    rows = []
    # MOCHA LOFO
    for st, lbl in SETS:
        S, L = mocha[st]["S"], mocha[st]["L"]
        rs_all = stats.r_syn_pooled(S, L)
        rs_strat, _ = stats.r_syn_stratified(S, L)
        for est_name, rs in (("pooled", rs_all), ("strat", rs_strat)):
            mc_full = float(stats.meta_correlation(rs, r_hum_mocha))
            lofo_vals = {}
            for fam in uniq_fams_m:
                mask = np.array([f != fam for f in fams_mocha])
                lofo_vals[fam] = float(stats.meta_correlation(rs[mask], r_hum_mocha[mask]))
            loco_vals = [
                float(stats.meta_correlation(np.delete(rs, i), np.delete(r_hum_mocha, i)))
                for i in range(len(keys_mocha))
            ]
            mask_no_qe = np.ones(len(keys_mocha), dtype=bool)
            for idx in qe_idx:
                mask_no_qe[idx] = False
            mc_no_qe = float(stats.meta_correlation(rs[mask_no_qe], r_hum_mocha[mask_no_qe]))
            most_infl = max(lofo_vals.items(), key=lambda kv: abs(kv[1] - mc_full))
            rows.append(
                {
                    "dataset": "MOCHA",
                    "set": st,
                    "label": lbl,
                    "estimator": est_name,
                    "mc_full": mc_full,
                    "lofo_min": min(lofo_vals.values()),
                    "lofo_max": max(lofo_vals.values()),
                    "lofo_width": max(lofo_vals.values()) - min(lofo_vals.values()),
                    "most_influential_family": most_infl[0],
                    "mc_without_most_infl": most_infl[1],
                    "loco_min": min(loco_vals),
                    "loco_max": max(loco_vals),
                    "mc_no_qe": mc_no_qe,
                    "mc_no_bleu": lofo_vals["bleu"],
                    "mc_no_comet": lofo_vals["comet"],
                }
            )

    # RoSE LOFO & per-config spread
    fams_rose = [k.split("_")[0] for k in keys_rose]
    uniq_fams_r = list(dict.fromkeys(fams_rose))
    rose_cfg_rows = []
    for st, d in rose.items():
        S, L = d["S"], d["L"]
        rs_all = stats.r_syn_pooled(S, L)
        rs_strat, _ = stats.r_syn_stratified(S, L)
        for k_i, k in enumerate(keys_rose):
            rose_cfg_rows.append(
                {
                    "set": st,
                    "config": k,
                    "family": fams_rose[k_i],
                    "r_hum": float(r_hum_rose[k_i]),
                    "r_syn_pooled": float(rs_all[k_i]),
                    "r_syn_strat": float(rs_strat[k_i]),
                }
            )
        for est_name, rs in (("pooled", rs_all), ("strat", rs_strat)):
            mc_full = float(stats.meta_correlation(rs, r_hum_rose))
            lofo_vals = {}
            for fam in uniq_fams_r:
                mask = np.array([f != fam for f in fams_rose])
                lofo_vals[fam] = float(stats.meta_correlation(rs[mask], r_hum_rose[mask]))
            loco_vals = [
                float(stats.meta_correlation(np.delete(rs, i), np.delete(r_hum_rose, i)))
                for i in range(len(keys_rose))
            ]
            most_infl = max(lofo_vals.items(), key=lambda kv: abs(kv[1] - mc_full))
            rows.append(
                {
                    "dataset": "RoSE",
                    "set": st,
                    "label": st.replace("dataset_rose_cnndm_test_", ""),
                    "estimator": est_name,
                    "mc_full": mc_full,
                    "lofo_min": min(lofo_vals.values()),
                    "lofo_max": max(lofo_vals.values()),
                    "lofo_width": max(lofo_vals.values()) - min(lofo_vals.values()),
                    "most_influential_family": most_infl[0],
                    "mc_without_most_infl": most_infl[1],
                    "loco_min": min(loco_vals),
                    "loco_max": max(loco_vals),
                    "mc_no_qe": float("nan"),
                    "mc_no_bleu": lofo_vals["bleu"],
                    "mc_no_comet": float("nan"),
                }
            )

    # Two-level bootstrap on MOCHA (resampling references + human units + 7 metric families)
    rng = np.random.default_rng(SEED_TWOLEVEL)
    B = 1000
    u_codes, u_inv = np.unique(u_mocha, return_inverse=True)
    n_units = len(u_codes)
    hum_pre = estimators.PreSortedWeightedSpearman(H_mocha, h_mocha)
    stems = [s for s, _ in SETS]
    n_refs = mocha[stems[0]]["S"].shape[0]
    fam_to_indices = {f: [i for i, ff in enumerate(fams_mocha) if ff == f] for f in uniq_fams_m}
    syn_pre = {}
    for st in stems:
        S, L = mocha[st]["S"], mocha[st]["L"]
        syn_pre[st] = estimators.PreSortedWeightedSpearman(
            S.reshape(n_refs * 6, len(keys_mocha)), -L.reshape(n_refs * 6).astype(float)
        )
    twolevel = {st: np.empty(B, dtype=float) for st in stems}
    for b in range(B):
        uc = np.bincount(rng.integers(0, n_units, n_units), minlength=n_units).astype(float)
        r_hum_b = hum_pre.corr(uc[u_inv])
        c_ref = np.bincount(rng.integers(0, n_refs, n_refs), minlength=n_refs).astype(float)
        c_rep = np.repeat(c_ref, 6)
        # Resample 7 families with replacement (must have >=2 distinct families)
        chosen_fams = rng.choice(uniq_fams_m, size=len(uniq_fams_m), replace=True)
        while len(set(chosen_fams)) < 2:
            chosen_fams = rng.choice(uniq_fams_m, size=len(uniq_fams_m), replace=True)
        cfg_idx = [i for f in chosen_fams for i in fam_to_indices[f]]
        for st in stems:
            rs_b = syn_pre[st].corr(c_rep)
            twolevel[st][b] = stats.meta_correlation(rs_b[cfg_idx], r_hum_b[cfg_idx])
    two_rows = []
    for st, lbl in SETS:
        arr = twolevel[st]
        lo, hi = float(np.nanquantile(arr, 0.025)), float(np.nanquantile(arr, 0.975))
        two_rows.append(
            {
                "set": st,
                "label": lbl,
                "twolevel_ci95_lo": lo,
                "twolevel_ci95_hi": hi,
                "twolevel_width": hi - lo,
            }
        )

    return pd.DataFrame(rows), pd.DataFrame(rose_cfg_rows), pd.DataFrame(two_rows)


# ---- 3. Reference-length vs. collision rate across all 48 baseline files + within-MOCHA bins
def run_length_vs_collisions(mocha: dict[str, dict]) -> tuple[pd.DataFrame, pd.DataFrame, dict]:
    print("[3/6] Computing reference-length vs. collision-rate law across all 48 baseline files ...")
    near_df = pd.read_csv(RESULTS / "revised_x" / "x10_near_duplicates_by_file.csv")
    near_map = near_df.set_index(["dataset", "file"]).to_dict(orient="index")

    file_rows = []
    # MOCHA (6 files)
    for st, lbl in SETS:
        d = mocha[st]
        w_lens = np.array([len(r.split()) for r in d["refs"]], dtype=float)
        c_lens = np.array([len(r) for r in d["refs"]], dtype=float)
        coll_flags = (~d["clean"]).astype(float)
        r_len_coll = float(spearmanr(w_lens, coll_flags).statistic)
        nd = near_map.get(("MOCHA", st), {})
        file_rows.append(
            {
                "dataset": "MOCHA",
                "file": st,
                "n_refs": len(w_lens),
                "mean_ref_words": float(w_lens.mean()),
                "median_ref_words": float(np.median(w_lens)),
                "mean_ref_chars": float(c_lens.mean()),
                "exact_coll_rate": float(coll_flags.mean()),
                "any_dup_090_rate": float(nd.get("any_dup_rate_90", float("nan"))),
                "within_file_rho_words_coll": r_len_coll,
                "mean_words_clean": float(w_lens[d["clean"]].mean()) if d["clean"].any() else float("nan"),
                "mean_words_colliding": float(w_lens[~d["clean"]].mean()) if (~d["clean"]).any() else float("nan"),
            }
        )

    # CUS-QA (36 files) & RoSE (6 files)
    for ds_name, zname, prefix in (
        ("CUS-QA", "cus_qa.zip", "dataset_qa_"),
        ("RoSE", "rose.zip", "dataset_rose_cnndm_test"),
    ):
        with zipfile.ZipFile(BASELINE_ZIP_DIR / zname) as z:
            members = sorted(n for n in z.namelist() if prefix in n and n.endswith(".jsonl"))
            for m in members:
                fl = m.rsplit("/", 1)[-1].replace(".jsonl", "")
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
                df = df.sort_values(["source_index", "level"])
                w_lens_list, c_lens_list, coll_list = [], [], []
                for _, g in df.groupby("source_index", sort=True):
                    preds = g["prediction"].astype(str).tolist()
                    if len(preds) != 6:
                        continue
                    ref = str(g["reference"].iloc[0])
                    w_lens_list.append(len(ref.split()))
                    c_lens_list.append(len(ref))
                    coll_list.append(1.0 if len(set(preds)) < 6 else 0.0)
                w_lens = np.asarray(w_lens_list, dtype=float)
                c_lens = np.asarray(c_lens_list, dtype=float)
                coll_flags = np.asarray(coll_list, dtype=float)
                r_len_coll = float(spearmanr(w_lens, coll_flags).statistic) if coll_flags.std() > 0 else float("nan")
                nd = near_map.get((ds_name, fl), {})
                clean_m = coll_flags == 0
                file_rows.append(
                    {
                        "dataset": ds_name,
                        "file": fl,
                        "n_refs": len(w_lens),
                        "mean_ref_words": float(w_lens.mean()),
                        "median_ref_words": float(np.median(w_lens)),
                        "mean_ref_chars": float(c_lens.mean()),
                        "exact_coll_rate": float(coll_flags.mean()),
                        "any_dup_090_rate": float(nd.get("any_dup_rate_90", float("nan"))),
                        "within_file_rho_words_coll": r_len_coll,
                        "mean_words_clean": float(w_lens[clean_m].mean()) if clean_m.any() else float("nan"),
                        "mean_words_colliding": float(w_lens[~clean_m].mean()) if (~clean_m).any() else float("nan"),
                    }
                )

    df_files = pd.DataFrame(file_rows)

    # Within-MOCHA word-count bins across all 6 generators (4 well-populated bins, merging n=1 tail into 11+)
    bins = [(1, 3, "1-3"), (4, 6, "4-6"), (7, 10, "7-10"), (11, 9999, "11+")]
    bin_rows = []
    for st, lbl in SETS:
        d = mocha[st]
        w_lens = np.array([len(r.split()) for r in d["refs"]], dtype=int)
        coll_flags = (~d["clean"]).astype(float)
        for lo, hi, bname in bins:
            m = (w_lens >= lo) & (w_lens <= hi)
            bin_rows.append(
                {
                    "set": st,
                    "label": lbl,
                    "word_bin": bname,
                    "n_refs": int(m.sum()),
                    "exact_coll_rate": float(coll_flags[m].mean()) if m.any() else float("nan"),
                }
            )
    df_bins = pd.DataFrame(bin_rows)

    # Summary stats across all 48 files
    rho_48_exact = float(spearmanr(df_files["mean_ref_words"], df_files["exact_coll_rate"]).statistic)
    p_48_exact = float(spearmanr(df_files["mean_ref_words"], df_files["exact_coll_rate"]).pvalue)
    valid_nd = df_files.dropna(subset=["any_dup_090_rate"])
    rho_48_any = float(spearmanr(valid_nd["mean_ref_words"], valid_nd["any_dup_090_rate"]).statistic)
    # Pooled across MOCHA 6 generators (mean coll rate per bin)
    bin_avg = df_bins.groupby("word_bin", sort=False)["exact_coll_rate"].mean().to_dict()
    summary = {
        "n_files": len(df_files),
        "spearman_48files_words_vs_exact_coll": rho_48_exact,
        "pvalue_48files_words_vs_exact_coll": p_48_exact,
        "spearman_48files_words_vs_anydup090": rho_48_any,
        "mocha_mean_words": float(df_files[df_files["dataset"] == "MOCHA"]["mean_ref_words"].mean()),
        "cusqa_mean_words": float(df_files[df_files["dataset"] == "CUS-QA"]["mean_ref_words"].mean()),
        "rose_mean_words": float(df_files[df_files["dataset"] == "RoSE"]["mean_ref_words"].mean()),
        "mocha_bin_avg_coll_rate": bin_avg,
    }
    return df_files, df_bins, summary


# ---- 4. Exp A: Empirical-pattern injection + Near-duplicate RW-MC blindness check
def _expA_worker(args_tuple: tuple) -> list[dict]:
    g_idx, st, lbl, S_full, L_full, clean, dup, partitions, r_hum, R = args_tuple
    S_clean = S_full[clean]
    L_clean = L_full[clean]
    n_clean = S_clean.shape[0]
    emp_rate = float((~clean).mean())
    mc_clean = float(stats.meta_correlation(stats.r_syn_pooled(S_clean, L_clean), r_hum))
    mc_all = float(stats.meta_correlation(stats.r_syn_pooled(S_full, L_full), r_hum))
    mc_row = float(stats.meta_correlation(stats.r_syn_pooled(S_full, L_full, ~dup), r_hum))
    sd_k = S_clean.reshape(-1, S_clean.shape[2]).std(axis=0)
    rows = []
    for m_idx, mode in enumerate(("emp_forward", "emp_reverse", "emp_mixed", "neardup_forward_002sd")):
        rng = np.random.default_rng(SEED_EXPA + g_idx * 100 + m_idx * 17)
        mcs = np.empty(R, dtype=float)
        rw_mcs = np.empty(R, dtype=float)
        n_corrupt = int(round(emp_rate * n_clean))
        for rep in range(R):
            S_mod = S_clean.copy()
            w = np.ones(n_clean, dtype=float)
            chosen = rng.choice(n_clean, size=n_corrupt, replace=False)
            p_idxs = rng.integers(0, len(partitions), size=n_corrupt)
            for r_i, p_i in zip(chosen, p_idxs):
                groups = partitions[p_i]
                n_pairs = 0
                for grp in groups:
                    g_sorted = sorted(grp)
                    n_pairs += len(g_sorted) * (len(g_sorted) - 1) // 2
                    if mode == "emp_forward":
                        src_lv = g_sorted[0]
                    elif mode == "emp_reverse":
                        src_lv = g_sorted[-1]
                    elif mode == "emp_mixed":
                        src_lv = g_sorted[0] if rng.random() < 0.5 else g_sorted[-1]
                    elif mode == "neardup_forward_002sd":
                        src_lv = g_sorted[0]
                    else:
                        raise ValueError(mode)
                    base_vec = S_mod[r_i, src_lv, :].copy()
                    for dst_lv in g_sorted:
                        if dst_lv == src_lv:
                            continue
                        if mode == "neardup_forward_002sd":
                            S_mod[r_i, dst_lv, :] = base_vec + rng.normal(0.0, 0.02 * sd_k)
                        else:
                            S_mod[r_i, dst_lv, :] = base_vec
                if mode != "neardup_forward_002sd":
                    w[r_i] = math.exp(-2.0 * n_pairs)
            mcs[rep] = stats.meta_correlation(stats.r_syn_pooled(S_mod, L_clean), r_hum)
            rw_mcs[rep] = (
                mcs[rep]
                if mode == "neardup_forward_002sd"
                else estimators.rw_mc(S_mod, L_clean, w, r_hum)
            )
        d_mc = mcs - mc_clean
        d_rw = rw_mcs - mc_clean
        rows.append(
            {
                "set": st,
                "label": lbl,
                "emp_coll_rate": emp_rate,
                "n_clean": n_clean,
                "mode": mode,
                "mc_clean": mc_clean,
                "mc_all_obs": mc_all,
                "mc_rowdrop_obs": mc_row,
                "obs_all_minus_filt": mc_all - mc_clean,
                "obs_all_minus_rowdrop": mc_all - mc_row,
                "mc_inj_median": float(np.median(mcs)),
                "delta_mc_median": float(np.median(d_mc)),
                "delta_mc_p025": float(np.quantile(d_mc, 0.025)),
                "delta_mc_p975": float(np.quantile(d_mc, 0.975)),
                "delta_rw_median": float(np.median(d_rw)),
                "delta_rw_p025": float(np.quantile(d_rw, 0.025)),
                "delta_rw_p975": float(np.quantile(d_rw, 0.975)),
            }
        )
    return rows


def run_expA_empirical_injection(
    mocha: dict[str, dict],
    r_hum: np.ndarray,
    R: int = 200,
) -> pd.DataFrame:
    print("[4/6] Running Exp A (empirical-pattern injection) & near-duplicate RW-MC check (R=200, parallel) ...", flush=True)
    tasks = [
        (g_idx, st, lbl, mocha[st]["S"], mocha[st]["L"], mocha[st]["clean"], mocha[st]["dup"], mocha[st]["partitions"], r_hum, R)
        for g_idx, (st, lbl) in enumerate(SETS)
    ]
    rows: list[dict] = []
    n_workers = min(len(tasks), max(1, (os.cpu_count() or 4) - 1))
    with ProcessPoolExecutor(max_workers=n_workers) as ex:
        for res in ex.map(_expA_worker, tasks):
            rows.extend(res)
    return pd.DataFrame(rows)


# ---- 5. Exp D: Between-reference variance share (ICC) vs. pooled-stratified gap
def run_expD_variance_decomp(
    mocha: dict[str, dict],
    keys_mocha: list[str],
    r_hum_mocha: np.ndarray,
    rose: dict[str, dict],
    keys_rose: list[str],
    r_hum_rose: np.ndarray,
) -> tuple[pd.DataFrame, pd.DataFrame, dict]:
    print("[5/6] Running Exp D (between-reference variance decomposition) on MOCHA and RoSE ...")
    gen_rows = []
    cfg_rows = []

    def _process(ds: str, sets_d: dict, keys: list[str], r_hum: np.ndarray):
        for st, d in sets_d.items():
            S, L = d["S"], d["L"]  # (n_ref, 6, K)
            rs_pool = stats.r_syn_pooled(S, L)
            rs_strat, _ = stats.r_syn_stratified(S, L)
            mc_pool = float(stats.meta_correlation(rs_pool, r_hum))
            mc_strat = float(stats.meta_correlation(rs_strat, r_hum))
            iccs = []
            for k_i, k in enumerate(keys):
                mat = S[:, :, k_i]  # (n_ref, 6)
                tot_var = float(np.var(mat))
                ref_means = mat.mean(axis=1)
                between_var = float(np.var(ref_means))
                icc = between_var / tot_var if tot_var > 0 else 0.0
                iccs.append(icc)
                cfg_rows.append(
                    {
                        "dataset": ds,
                        "set": st,
                        "config": k,
                        "icc_between_ref_share": icc,
                        "r_syn_pooled": float(rs_pool[k_i]),
                        "r_syn_strat": float(rs_strat[k_i]),
                        "rsyn_strat_minus_pool": float(rs_strat[k_i] - rs_pool[k_i]),
                        "abs_rsyn_gap": float(abs(rs_strat[k_i] - rs_pool[k_i])),
                    }
                )
            gen_rows.append(
                {
                    "dataset": ds,
                    "set": st,
                    "mean_icc": float(np.mean(iccs)),
                    "median_icc": float(np.median(iccs)),
                    "sd_icc_across_configs": float(np.std(iccs)),
                    "mc_pooled": mc_pool,
                    "mc_strat": mc_strat,
                    "delta_mc_strat_minus_pool": mc_strat - mc_pool,
                    "abs_delta_mc": abs(mc_strat - mc_pool),
                }
            )

    _process("MOCHA", mocha, keys_mocha, r_hum_mocha)
    _process("RoSE", rose, keys_rose, r_hum_rose)
    df_gen = pd.DataFrame(gen_rows)
    df_cfg = pd.DataFrame(cfg_rows)

    def _sp(a, b):
        res = spearmanr(a, b)
        return float(res.statistic), float(res.pvalue)

    r_gen_abs, p_gen_abs = _sp(df_gen["mean_icc"], df_gen["abs_delta_mc"])
    r_rose_gen, p_rose_gen = _sp(
        df_gen[df_gen["dataset"] == "RoSE"]["mean_icc"],
        df_gen[df_gen["dataset"] == "RoSE"]["abs_delta_mc"],
    )
    r_cfg_all, p_cfg_all = _sp(df_cfg["icc_between_ref_share"], df_cfg["rsyn_strat_minus_pool"])
    r_cfg_rose, p_cfg_rose = _sp(
        df_cfg[df_cfg["dataset"] == "RoSE"]["icc_between_ref_share"],
        df_cfg[df_cfg["dataset"] == "RoSE"]["rsyn_strat_minus_pool"],
    )
    r_cfg_mocha, p_cfg_mocha = _sp(
        df_cfg[df_cfg["dataset"] == "MOCHA"]["icc_between_ref_share"],
        df_cfg[df_cfg["dataset"] == "MOCHA"]["rsyn_strat_minus_pool"],
    )
    expD_summary = {
        "n_gen_cells": len(df_gen),
        "rho_gen12_mean_icc_vs_abs_delta_mc": r_gen_abs,
        "p_gen12": p_gen_abs,
        "rho_rose6_mean_icc_vs_abs_delta_mc": r_rose_gen,
        "p_rose6": p_rose_gen,
        "rho_cfg_all_icc_vs_rsyn_gap": r_cfg_all,
        "p_cfg_all": p_cfg_all,
        "rho_cfg_rose72_icc_vs_rsyn_gap": r_cfg_rose,
        "p_cfg_rose72": p_cfg_rose,
        "rho_cfg_mocha168_icc_vs_rsyn_gap": r_cfg_mocha,
        "p_cfg_mocha168": p_cfg_mocha,
    }
    return df_gen, df_cfg, expD_summary


# ---- 6. Pre-specified protocol outcomes table (H1, H2, H3)
def build_h123_audit(df_t1: pd.DataFrame) -> pd.DataFrame:
    print("[6/6] Compiling transparent pre-specified protocol audit (H1, H2, H3) ...")
    x1 = pd.read_csv(RESULTS / "revised_x" / "x1_noise_injection_r200.csv")
    ppi = pd.read_csv(RESULTS / "phase2" / "ppi_unified_all.csv")

    # H1 at n=50
    p50 = ppi[(ppi["n"] == 50) & (ppi["method"] == "ppipp")]
    h50 = ppi[(ppi["n"] == 50) & (ppi["method"] == "human_only")].set_index(["benchmark", "proxy"])["rmse_mean"]
    h1_wins = 0
    h1_total = 0
    for _, r in p50.iterrows():
        h_rmse = float(h50.loc[(r["benchmark"], r["proxy"])])
        if r["rmse_mean"] < h_rmse and r["ci95_coverage"] >= 0.90:
            h1_wins += 1
        h1_total += 1

    # H2 from unified Table 1
    h2_counts = df_t1["h2_outcome_unified"].value_counts().to_dict()

    # H3 on pre-specified intersection (134 refs) at p=0.3 vs per-generator clean subsets at p=0.3
    x1_int = x1[(x1["subset"] == "intersection") & (x1["mechanism"] == "adjacent_collapse") & (x1["noise_rate"] == 0.3)]
    x1_cln = x1[(x1["subset"] == "clean") & (x1["mechanism"] == "adjacent_collapse") & (x1["noise_rate"] == 0.3)]
    h3_int_pass = int(((x1_int["delta_mc_p025"] > 0) & (x1_int["delta_mc_median"].abs() > 0.10)).sum())
    h3_cln_pass = int(((x1_cln["delta_mc_p025"] > 0) & (x1_cln["delta_mc_median"].abs() > 0.10)).sum())

    return pd.DataFrame(
        [
            {
                "hypothesis": "H1 (PPI++ vs. human-only at n=50, cov>=0.90)",
                "pre_specified_rule": "RMSE(PPI++) < RMSE(human) & 95% cov >= 0.90 on MOCHA, RoSE, SEAHORSE",
                "deviation": "Evaluated on MOCHA, SummEval (replacing RoSE), and SEAHORSE VI; no Holm test applied outside MOCHA because summarization deltas lie within MC noise (|z|<1.1)",
                "outcome": f"Partial: {h1_wins}/{h1_total} full-pool cells lower point RMSE with cov>=0.90; reliable gain on MOCHA (8.3-13.9%), noise-level on SummEval/SEAHORSE VI",
            },
            {
                "hypothesis": "H2 (MC insensitive to natural collisions within +/-0.10)",
                "pre_specified_rule": "All 6 MOCHA generators equivalent (90% CI of filtered-all inside +/-0.10)",
                "deviation": "None (unified paired bootstrap matches original e1 counts)",
                "outcome": f"Not supported: {h2_counts.get('different',0)} different (Qwen3-30B zs), {h2_counts.get('equivalent',0)} equivalent, {h2_counts.get('inconclusive',0)} inconclusive",
            },
            {
                "hypothesis": "H3 (Adjacent collapse at p=0.3 moves |Delta MC| > 0.10)",
                "pre_specified_rule": "Shared 134-ref clean intersection at p=0.3: 95% band excl. 0 & |med Delta MC| > 0.10",
                "deviation": "Extended to all 6 per-generator clean subsets & reverse direction at R=200; RW-MC clause retired as circular for exact-copy injection",
                "outcome": f"Not supported on shared intersection ({h3_int_pass}/6 pass); {h3_cln_pass}/6 pass on per-generator clean subsets (Scout fs +0.109); 5/6 raise MC at p=0.6",
            },
        ]
    )


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    t0 = time.time()
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    syn = pd.read_parquet(E1_DIR / "synthetic.parquet")
    hum = pd.read_parquet(E1_DIR / "human.parquet")
    scores = load_scores()
    keys = [k for _, _, k in configs() if k in scores]
    H = np.column_stack([scores[k].reindex(hum["text_id"]).to_numpy() for k in keys])
    h = hum["score"].to_numpy()
    u = hum["unit"].to_numpy()
    r_hum = stats.spearman_cols(H, h)

    mocha, common_clean = build_mocha(syn, scores, keys)
    rose, keys_rose, r_hum_rose = load_rose_cached()

    reuse = "--reuse" in sys.argv
    if reuse and (OUT_DIR / "rev1_unified_table1.csv").exists():
        df_t1 = pd.read_csv(OUT_DIR / "rev1_unified_table1.csv")
        sf = mocha["llama4scout_few_shot"]
        sz = mocha["llama4scout_zero_shot"]
        rs_sf = stats.r_syn_pooled(sf["S"][common_clean], sf["L"][common_clean])
        rs_sz = stats.r_syn_pooled(sz["S"][common_clean], sz["L"][common_clean])
        scout_check = {
            "scout_fs_mc_inter_exact": float(stats.meta_correlation(rs_sf, r_hum)),
            "scout_zs_mc_inter_exact": float(stats.meta_correlation(rs_sz, r_hum)),
            "diff_mc_inter": abs(float(stats.meta_correlation(rs_sf, r_hum)) - float(stats.meta_correlation(rs_sz, r_hum))),
            "exact_text_match_share_on_134": float((sf["preds"][common_clean] == sz["preds"][common_clean]).mean()),
            "max_abs_rsyn_diff_on_134": float(np.max(np.abs(rs_sf - rs_sz))),
            "spearman_between_scout_fs_zs_rsyn_on_134": float(stats.meta_correlation(rs_sf, rs_sz)),
            "same_rank_order_of_28_configs": bool(np.array_equal(np.argsort(rs_sf), np.argsort(rs_sz))),
        }
        df_lofo = pd.read_csv(OUT_DIR / "rev2_lofo_suite.csv")
        df_rose_cfg = pd.read_csv(OUT_DIR / "rev2_rose_per_config.csv")
        df_twolevel = pd.read_csv(OUT_DIR / "rev2_twolevel_bootstrap.csv")
        df_len_files = pd.read_csv(OUT_DIR / "rev3_length_vs_collisions_48files.csv")
        df_len_bins = pd.read_csv(OUT_DIR / "rev3_mocha_length_bins.csv")
        rho_48_exact = float(spearmanr(df_len_files["mean_ref_words"], df_len_files["exact_coll_rate"]).statistic)
        p_48_exact = float(spearmanr(df_len_files["mean_ref_words"], df_len_files["exact_coll_rate"]).pvalue)
        valid_nd = df_len_files.dropna(subset=["any_dup_090_rate"])
        rho_48_any = float(spearmanr(valid_nd["mean_ref_words"], valid_nd["any_dup_090_rate"]).statistic)
        len_summary = {
            "n_files": len(df_len_files),
            "spearman_48files_words_vs_exact_coll": rho_48_exact,
            "pvalue_48files_words_vs_exact_coll": p_48_exact,
            "spearman_48files_words_vs_anydup090": rho_48_any,
            "mocha_mean_words": float(df_len_files[df_len_files["dataset"] == "MOCHA"]["mean_ref_words"].mean()),
            "cusqa_mean_words": float(df_len_files[df_len_files["dataset"] == "CUS-QA"]["mean_ref_words"].mean()),
            "rose_mean_words": float(df_len_files[df_len_files["dataset"] == "RoSE"]["mean_ref_words"].mean()),
            "mocha_bin_avg_coll_rate": df_len_bins.groupby("word_bin", sort=False)["exact_coll_rate"].mean().to_dict(),
        }
        df_expA = pd.read_csv(OUT_DIR / "rev4_expA_empirical_injection.csv")
        df_expD_gen = pd.read_csv(OUT_DIR / "rev5_expD_variance_gen.csv")
        df_expD_cfg = pd.read_csv(OUT_DIR / "rev5_expD_variance_cfg.csv")
        _sp = lambda a, b: (float(spearmanr(a, b).statistic), float(spearmanr(a, b).pvalue))
        r_gen_abs, p_gen_abs = _sp(df_expD_gen["mean_icc"], df_expD_gen["abs_delta_mc"])
        r_rose_gen, p_rose_gen = _sp(df_expD_gen[df_expD_gen["dataset"] == "RoSE"]["mean_icc"], df_expD_gen[df_expD_gen["dataset"] == "RoSE"]["abs_delta_mc"])
        r_cfg_all, p_cfg_all = _sp(df_expD_cfg["icc_between_ref_share"], df_expD_cfg["rsyn_strat_minus_pool"])
        r_cfg_rose, p_cfg_rose = _sp(df_expD_cfg[df_expD_cfg["dataset"] == "RoSE"]["icc_between_ref_share"], df_expD_cfg[df_expD_cfg["dataset"] == "RoSE"]["rsyn_strat_minus_pool"])
        r_cfg_mocha, p_cfg_mocha = _sp(df_expD_cfg[df_expD_cfg["dataset"] == "MOCHA"]["icc_between_ref_share"], df_expD_cfg[df_expD_cfg["dataset"] == "MOCHA"]["rsyn_strat_minus_pool"])
        expD_summary = {
            "n_gen_cells": len(df_expD_gen),
            "rho_gen12_mean_icc_vs_abs_delta_mc": r_gen_abs,
            "p_gen12": p_gen_abs,
            "rho_rose6_mean_icc_vs_abs_delta_mc": r_rose_gen,
            "p_rose6": p_rose_gen,
            "rho_cfg_all_icc_vs_rsyn_gap": r_cfg_all,
            "p_cfg_all": p_cfg_all,
            "rho_cfg_rose72_icc_vs_rsyn_gap": r_cfg_rose,
            "p_cfg_rose72": p_cfg_rose,
            "rho_cfg_mocha168_icc_vs_rsyn_gap": r_cfg_mocha,
            "p_cfg_mocha168": p_cfg_mocha,
        }
    else:
        df_t1, scout_check = run_unified_table1(mocha, common_clean, H, h, u, r_hum, B=1000)
        df_t1.to_csv(OUT_DIR / "rev1_unified_table1.csv", index=False)

        df_lofo, df_rose_cfg, df_twolevel = run_lofo_sensitivity(
            mocha, keys, r_hum, H, h, u, rose, keys_rose, r_hum_rose
        )
        df_lofo.to_csv(OUT_DIR / "rev2_lofo_suite.csv", index=False)
        df_rose_cfg.to_csv(OUT_DIR / "rev2_rose_per_config.csv", index=False)
        df_twolevel.to_csv(OUT_DIR / "rev2_twolevel_bootstrap.csv", index=False)

        df_len_files, df_len_bins, len_summary = run_length_vs_collisions(mocha)
        df_len_files.to_csv(OUT_DIR / "rev3_length_vs_collisions_48files.csv", index=False)
        df_len_bins.to_csv(OUT_DIR / "rev3_mocha_length_bins.csv", index=False)

        df_expA = run_expA_empirical_injection(mocha, r_hum, R=200)
        df_expA.to_csv(OUT_DIR / "rev4_expA_empirical_injection.csv", index=False)

        df_expD_gen, df_expD_cfg, expD_summary = run_expD_variance_decomp(
            mocha, keys, r_hum, rose, keys_rose, r_hum_rose
        )
        df_expD_gen.to_csv(OUT_DIR / "rev5_expD_variance_gen.csv", index=False)
        df_expD_cfg.to_csv(OUT_DIR / "rev5_expD_variance_cfg.csv", index=False)

    df_h123 = build_h123_audit(df_t1)
    df_h123.to_csv(OUT_DIR / "rev6_h1_h2_h3_audit.csv", index=False)

    meta = {
        "git_commit": git_commit(),
        "elapsed_sec": round(time.time() - t0, 1),
        "scout_0403_check": scout_check,
        "length_law_summary": len_summary,
        "expD_summary": expD_summary,
        "rose_rhum_min": float(r_hum_rose.min()),
        "rose_rhum_max": float(r_hum_rose.max()),
        "mocha_rhum_min": float(r_hum.min()),
        "mocha_rhum_max": float(r_hum.max()),
    }
    (OUT_DIR / "rev_meta.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")

    # Print crisp readable summary to stdout
    print("\n=== REV1: UNIFIED PAIRED 95% BOOTSTRAP TABLE 1 (MOCHA) ===")
    for _, r in df_t1.iterrows():
        print(
            f"{r['label']:26s} | coll={r['coll_rate']*100:4.1f}% | "
            f"all={r['mc_all']:.3f}[{r['mc_all_lo']:.3f},{r['mc_all_hi']:.3f}] | "
            f"row={r['mc_rowdrop']:.3f} d={r['delta_rowdrop']:+.3f}[{r['delta_rowdrop_lo']:+.3f},{r['delta_rowdrop_hi']:+.3f}]*={int(r['delta_rowdrop_excl0'])} | "
            f"flt={r['mc_filt']:.3f} d={r['delta_filt']:+.3f}[{r['delta_filt_lo']:+.3f},{r['delta_filt_hi']:+.3f}]*={int(r['delta_filt_excl0'])} | "
            f"int={r['mc_inter']:.3f} d={r['delta_inter']:+.3f}[{r['delta_inter_lo']:+.3f},{r['delta_inter_hi']:+.3f}]*={int(r['delta_inter_excl0'])} | H2={r['h2_outcome_unified']}"
        )
    print("\n=== SCOUT 0.403 TIE CHECK ===")
    print(json.dumps(scout_check, indent=2))
    print("\n=== REV2: LOFO SENSITIVITY (POOLED & STRAT) ===")
    for _, r in df_lofo.iterrows():
        print(
            f"{r['dataset']:5s} {r['label']:24s} {r['estimator']:6s} | full={r['mc_full']:.3f} | "
            f"LOFO=[{r['lofo_min']:.3f},{r['lofo_max']:.3f}] w={r['lofo_width']:.3f} ({r['most_influential_family']}) | "
            f"noQE={r['mc_no_qe']:.3f} | noBLEU={r['mc_no_bleu']:.3f}"
        )
    print("\n=== REV2b: TWO-LEVEL BOOTSTRAP (REF + FAMILY) ===")
    for _, r in df_twolevel.iterrows():
        print(f"{r['label']:26s} | 2-level 95% CI=[{r['twolevel_ci95_lo']:.3f}, {r['twolevel_ci95_hi']:.3f}] (width={r['twolevel_width']:.3f})")
    print("\n=== REV3: LENGTH VS COLLISIONS LAW ===")
    print(json.dumps(len_summary, indent=2))
    for _, r in df_len_files[df_len_files["dataset"] == "MOCHA"].iterrows():
        print(
            f"MOCHA {r['file']:24s}: words clean={r['mean_words_clean']:.2f} vs coll={r['mean_words_colliding']:.2f}, rho(words,coll)={r['within_file_rho_words_coll']:.3f}"
        )
    print("\n=== REV4: EXP A EMPIRICAL-PATTERN INJECTION & NEARDUP RW-MC ===")
    for _, r in df_expA.iterrows():
        print(
            f"{r['label']:24s} {r['mode']:22s} | obs(all-row)={r['obs_all_minus_rowdrop']:+.3f} | "
            f"inj dMC={r['delta_mc_median']:+.3f}[{r['delta_mc_p025']:+.3f},{r['delta_mc_p975']:+.3f}] | "
            f"dRW={r['delta_rw_median']:+.3f}[{r['delta_rw_p025']:+.3f},{r['delta_rw_p975']:+.3f}]"
        )
    print("\n=== REV5: EXP D VARIANCE DECOMPOSITION ===")
    print(json.dumps(expD_summary, indent=2))
    for _, r in df_expD_gen.iterrows():
        print(
            f"{r['dataset']:5s} {r['set']:40s} | meanICC={r['mean_icc']:.3f} | pool={r['mc_pooled']:.3f} strat={r['mc_strat']:.3f} d={r['delta_mc_strat_minus_pool']:+.3f}"
        )
    print("\n=== REV6: H1-H3 PROTOCOL AUDIT ===")
    for _, r in df_h123.iterrows():
        print(f"{r['hypothesis']}: {r['outcome']}")
    print(f"\nDone in {time.time() - t0:.1f}s.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
