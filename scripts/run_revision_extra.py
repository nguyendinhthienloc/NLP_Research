"""Extra revision checks on cached data (CPU only, fixed seeds). Follows Review v2 (notes/Opus_review_v2_2026-12-14.md).

  1. Collision vs. reference length without pseudo-replication: within-QA and within-CUS-QA Spearman,
     number of distinct length values, and R^2 of generator vs. length group across the 42 QA files.
  2. Row-drop variants on MOCHA under the SAME unified paired bootstrap as Table 1 (B=1000, seed 20261205):
     all-colliding-rows dropped (Table 1), keep-lowest-level row per collision group, keep-highest-level row.
  3. Headline differences under metric-suite uncertainty: two-level bootstrap (references + families;
     MOCHA also human units) and leave-one-family-out (LOFO) jackknife for
     MOCHA Qwen3-30B zs row-drop minus all, and RoSE stratified minus pooled (all 6 generators).
     RoSE uses the released per-config r_hum (fixed; no human-unit resampling available).
  4. Mixed / forward / reverse empirical-pattern injection table (from rev4) for the paper.

Run: uv run --project envs/eval-torch python -I scripts/run_revision_extra.py
Outputs: results/revision/extra_*.csv and results/revision/extra_summary.json
"""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import spearmanr

sys.path.insert(0, str(Path(__file__).resolve().parent))
import run_revision_diagnostics as rd  # noqa: E402  (reuses data loaders)

from mcaudit import estimators, stats  # noqa: E402
from mcaudit.metrics import configs, family_of  # noqa: E402
from mcaudit.mocha import SETS  # noqa: E402
from mcaudit.store import E1_DIR, git_commit, load_scores  # noqa: E402

OUT = rd.OUT_DIR
SEED_UNIFIED = 20261205  # identical to Table 1 so the all/row-drop columns reproduce exactly
SEED_TWOLEVEL_DELTA = 202612143
B = 1000
GENS = [
    "llama4scout_few_shot",
    "llama4scout_zero_shot",
    "llama70b_few_shot",
    "llama70b_zero_shot",
    "qwen3_30b_few_shot",
    "qwen3_30b_zero_shot",
]


def ci95(a: np.ndarray) -> tuple[float, float]:
    return float(np.nanquantile(a, 0.025)), float(np.nanquantile(a, 0.975))


# ---------------------------------------------------------------- 1. length vs collisions
def length_checks() -> tuple[pd.DataFrame, dict]:
    d = pd.read_csv(OUT / "rev3_length_vs_collisions_48files.csv")
    d["gen"] = d["file"].str.extract("(" + "|".join(GENS) + ")", expand=False)
    out: dict = {"n_files": int(len(d)), "n_distinct_lengths_all": int(d["mean_ref_words"].nunique())}
    r = spearmanr(d["mean_ref_words"], d["exact_coll_rate"])
    out["rho_all48"], out["p_all48_naive"] = float(r.statistic), float(r.pvalue)
    qa = d[d["dataset"] != "RoSE"].copy()
    out["n_qa_files"] = int(len(qa))
    out["n_distinct_lengths_qa"] = int(qa["mean_ref_words"].nunique())
    r = spearmanr(qa["mean_ref_words"], qa["exact_coll_rate"])
    out["rho_qa42"], out["p_qa42"] = float(r.statistic), float(r.pvalue)
    cz = d[d["dataset"] == "CUS-QA"]
    r = spearmanr(cz["mean_ref_words"], cz["exact_coll_rate"])
    out["rho_cusqa36"], out["p_cusqa36"] = float(r.statistic), float(r.pvalue)
    y = qa["exact_coll_rate"]
    tot = float(((y - y.mean()) ** 2).sum())
    for name, key in (("generator", "gen"), ("length_group", "mean_ref_words")):
        fit = qa.groupby(key)["exact_coll_rate"].transform("mean")
        out[f"r2_qa_{name}"] = 1.0 - float(((y - fit) ** 2).sum()) / tot
    gen_tab = (
        qa.groupby("gen")["exact_coll_rate"].agg(["min", "max", "mean"]).reset_index().rename(columns={"gen": "generator"})
    )
    return gen_tab, out


# ---------------------------------------------------------------- 2. row-drop variants (unified bootstrap)
def keep_masks(m: dict) -> dict[str, np.ndarray]:
    """Row keep-masks (n*6,) for: all rows, Table-1 row-drop, keep-lowest, keep-highest per collision group."""
    n = m["S"].shape[0]
    preds = m["preds"]
    low = np.ones((n, 6), dtype=bool)
    high = np.ones((n, 6), dtype=bool)
    for i in range(n):
        groups: dict[str, list[int]] = {}
        for lv in range(6):
            groups.setdefault(preds[i, lv], []).append(lv)
        for g in groups.values():
            if len(g) > 1:
                for lv in g:
                    if lv != min(g):
                        low[i, lv] = False
                    if lv != max(g):
                        high[i, lv] = False
    return {
        "all": np.ones(n * 6, dtype=float),
        "rowdrop": (~m["dup"]).reshape(-1).astype(float),
        "keep_low": low.reshape(-1).astype(float),
        "keep_high": high.reshape(-1).astype(float),
    }


def rowdrop_variants(mocha: dict, H: np.ndarray, h: np.ndarray, u: np.ndarray, r_hum: np.ndarray) -> pd.DataFrame:
    print("[2/4] Row-drop variants under the unified paired bootstrap ...", flush=True)
    rng = np.random.default_rng(SEED_UNIFIED)
    u_codes, u_inv = np.unique(u, return_inverse=True)
    n_units = len(u_codes)
    hum_pre = estimators.PreSortedWeightedSpearman(H, h)
    n_refs = mocha[GENS[0]]["S"].shape[0]
    pre, masks = {}, {}
    for st in GENS:
        S, L = mocha[st]["S"], mocha[st]["L"]
        pre[st] = estimators.PreSortedWeightedSpearman(S.reshape(n_refs * 6, S.shape[2]), -L.reshape(-1).astype(float))
        masks[st] = keep_masks(mocha[st])
    variants = ["all", "rowdrop", "keep_low", "keep_high"]
    boot = {st: {v: np.empty(B) for v in variants} for st in GENS}
    for b in range(B):
        # Same draw order as run_unified_table1: human units, then references.
        uc = np.bincount(rng.integers(0, n_units, n_units), minlength=n_units).astype(float)
        r_hum_b = hum_pre.corr(uc[u_inv])
        c_ref = np.bincount(rng.integers(0, n_refs, n_refs), minlength=n_refs).astype(float)
        c_rep = np.repeat(c_ref, 6)
        for st in GENS:
            for v in variants:
                boot[st][v][b] = stats.meta_correlation(pre[st].corr(c_rep * masks[st][v]), r_hum_b)
    rows = []
    for st in GENS:
        label = dict(SETS)[st]
        pt = {v: float(stats.meta_correlation(pre[st].corr(masks[st][v]), r_hum)) for v in variants}
        for v in variants:
            lo, hi = ci95(boot[st][v])
            row = {"set": st, "label": label, "variant": v, "rows_kept": int(masks[st][v].sum()), "mc": pt[v], "mc_lo": lo, "mc_hi": hi}
            if v != "all":
                dl, dh = ci95(boot[st][v] - boot[st]["all"])
                row.update({"delta": pt[v] - pt["all"], "delta_lo": dl, "delta_hi": dh, "delta_excl0": bool(dl > 0 or dh < 0)})
            rows.append(row)
    return pd.DataFrame(rows)


# ---------------------------------------------------------------- 3. headline deltas under suite uncertainty
def _weighted_strat(rho_ref: np.ndarray, w: np.ndarray) -> np.ndarray:
    return (rho_ref * w[:, None]).sum(axis=0) / w.sum()


def _per_ref_rho(S: np.ndarray, L: np.ndarray) -> np.ndarray:
    from scipy.stats import rankdata

    R = rankdata(S, axis=1) - 3.5
    ry = rankdata(-L.astype(float), axis=1) - 3.5
    num = np.einsum("nik,ni->nk", R, ry)
    den = np.sqrt((R**2).sum(axis=1) * (ry**2).sum(axis=1)[:, None])
    with np.errstate(invalid="ignore", divide="ignore"):
        return np.where(den == 0, 0.0, num / np.where(den == 0, 1.0, den))


def suite_deltas(mocha, keys_m, H, h, u, r_hum_m, rose, keys_r, r_hum_r) -> pd.DataFrame:
    print("[3/4] Headline deltas: two-level bootstrap + LOFO jackknife ...", flush=True)
    rng = np.random.default_rng(SEED_TWOLEVEL_DELTA)
    rows = []

    # MOCHA Qwen3-30B zs: row-drop minus all (refs + human units + 7 families)
    st = "qwen3_30b_zero_shot"
    m = mocha[st]
    n_refs = m["S"].shape[0]
    fams = [family_of(k) for k in keys_m]
    ufams = list(dict.fromkeys(fams))
    f2i = {f: [i for i, x in enumerate(fams) if x == f] for f in ufams}
    pre = estimators.PreSortedWeightedSpearman(m["S"].reshape(n_refs * 6, len(keys_m)), -m["L"].reshape(-1).astype(float))
    keep = (~m["dup"]).reshape(-1).astype(float)
    hum_pre = estimators.PreSortedWeightedSpearman(H, h)
    u_codes, u_inv = np.unique(u, return_inverse=True)
    rs_all, rs_row = pre.corr(np.ones(n_refs * 6)), pre.corr(keep)
    pt = stats.meta_correlation(rs_row, r_hum_m) - stats.meta_correlation(rs_all, r_hum_m)
    lofo = []
    for f in ufams:
        k = np.array([x != f for x in fams])
        lofo.append(stats.meta_correlation(rs_row[k], r_hum_m[k]) - stats.meta_correlation(rs_all[k], r_hum_m[k]))
    d = np.empty(B)
    for b in range(B):
        uc = np.bincount(rng.integers(0, len(u_codes), len(u_codes)), minlength=len(u_codes)).astype(float)
        rh = hum_pre.corr(uc[u_inv])
        c = np.repeat(np.bincount(rng.integers(0, n_refs, n_refs), minlength=n_refs).astype(float), 6)
        ch = rng.choice(ufams, size=len(ufams), replace=True)
        while len(set(ch)) < 2:
            ch = rng.choice(ufams, size=len(ufams), replace=True)
        idx = [i for f in ch for i in f2i[f]]
        d[b] = stats.meta_correlation(pre.corr(c * keep)[idx], rh[idx]) - stats.meta_correlation(pre.corr(c)[idx], rh[idx])
    lo, hi = ci95(d)
    rows.append({"dataset": "MOCHA", "set": st, "contrast": "rowdrop_minus_all", "delta": pt, "twolevel_lo": lo, "twolevel_hi": hi,
                 "twolevel_excl0": bool(lo > 0 or hi < 0), "lofo_min": min(lofo), "lofo_max": max(lofo),
                 "lofo_same_sign_all": bool(all(np.sign(x) == np.sign(pt) for x in lofo)), "human_side": "resampled units"})

    # RoSE: stratified minus pooled, all 6 generators (refs + 3 families; released r_hum fixed)
    fr = [k.split("_")[0] for k in keys_r]
    ufr = list(dict.fromkeys(fr))
    f2r = {f: [i for i, x in enumerate(fr) if x == f] for f in ufr}
    for st_r, dd in rose.items():
        S, L = dd["S"], dd["L"]
        n = S.shape[0]
        pre_r = estimators.PreSortedWeightedSpearman(S.reshape(n * 6, len(keys_r)), -L.reshape(-1).astype(float))
        rho_ref = _per_ref_rho(S, L)
        rp, rs_ = pre_r.corr(np.ones(n * 6)), rho_ref.mean(axis=0)
        pt = stats.meta_correlation(rs_, r_hum_r) - stats.meta_correlation(rp, r_hum_r)
        lofo = []
        for f in ufr:
            k = np.array([x != f for x in fr])
            lofo.append(stats.meta_correlation(rs_[k], r_hum_r[k]) - stats.meta_correlation(rp[k], r_hum_r[k]))
        d = np.empty(B)
        for b in range(B):
            w = np.bincount(rng.integers(0, n, n), minlength=n).astype(float)
            ch = rng.choice(ufr, size=len(ufr), replace=True)
            while len(set(ch)) < 2:
                ch = rng.choice(ufr, size=len(ufr), replace=True)
            idx = [i for f in ch for i in f2r[f]]
            d[b] = stats.meta_correlation(_weighted_strat(rho_ref, w)[idx], r_hum_r[idx]) - stats.meta_correlation(
                pre_r.corr(np.repeat(w, 6))[idx], r_hum_r[idx]
            )
        lo, hi = ci95(d)
        rows.append({"dataset": "RoSE", "set": st_r.replace("dataset_rose_cnndm_test_", ""), "contrast": "strat_minus_pooled",
                     "delta": pt, "twolevel_lo": lo, "twolevel_hi": hi, "twolevel_excl0": bool(lo > 0 or hi < 0),
                     "lofo_min": min(lofo), "lofo_max": max(lofo),
                     "lofo_same_sign_all": bool(all(np.sign(x) == np.sign(pt) for x in lofo)), "human_side": "released r_hum fixed"})
    return pd.DataFrame(rows)


# ---------------------------------------------------------------- 4. injection table
def injection_table() -> pd.DataFrame:
    d = pd.read_csv(OUT / "rev4_expA_empirical_injection.csv")
    d = d[d["mode"].isin(["emp_forward", "emp_reverse", "emp_mixed"])]
    d = d[["set", "label", "emp_coll_rate", "mode", "delta_mc_median", "delta_mc_p025", "delta_mc_p975"]].copy()
    d["band_excl0"] = (d["delta_mc_p025"] > 0) | (d["delta_mc_p975"] < 0)
    return d


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    t0 = time.time()
    print("[1/4] Length vs collisions ...", flush=True)
    gen_tab, len_sum = length_checks()
    gen_tab.to_csv(OUT / "extra_length_generator_qa.csv", index=False)

    syn = pd.read_parquet(E1_DIR / "synthetic.parquet")
    hum = pd.read_parquet(E1_DIR / "human.parquet")
    scores = load_scores()
    keys = [k for _, _, k in configs() if k in scores]
    H = np.column_stack([scores[k].reindex(hum["text_id"]).to_numpy() for k in keys])
    h = hum["score"].to_numpy()
    u = hum["unit"].to_numpy()
    r_hum = stats.spearman_cols(H, h)
    mocha, _ = rd.build_mocha(syn, scores, keys)
    rose, keys_r, r_hum_r = rd.load_rose_cached()

    df_row = rowdrop_variants(mocha, H, h, u, r_hum)
    df_row.to_csv(OUT / "extra_rowdrop_variants.csv", index=False)
    # Sanity: all/rowdrop must reproduce Table 1 (rev1) exactly.
    t1 = pd.read_csv(OUT / "rev1_unified_table1.csv").set_index("set")
    chk = df_row[df_row["variant"] == "rowdrop"].set_index("set")
    max_diff = float(max(abs(chk.loc[s, "mc"] - t1.loc[s, "mc_rowdrop"]) + abs(chk.loc[s, "delta_lo"] - t1.loc[s, "delta_rowdrop_lo"]) for s in GENS))

    df_suite = suite_deltas(mocha, keys, H, h, u, r_hum, rose, keys_r, r_hum_r)
    df_suite.to_csv(OUT / "extra_headline_deltas_suite.csv", index=False)

    print("[4/4] Injection table ...", flush=True)
    injection_table().to_csv(OUT / "extra_injection_modes.csv", index=False)

    summary = {
        "git_commit": git_commit(),
        "elapsed_sec": round(time.time() - t0, 1),
        "seeds": {"unified": SEED_UNIFIED, "twolevel_delta": SEED_TWOLEVEL_DELTA},
        "length": len_sum,
        "rowdrop_reproduces_table1_max_abs_diff": max_diff,
    }
    (OUT / "extra_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps(summary, indent=2))
    print(df_row.round(3).to_string())
    print(df_suite.round(3).to_string())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
