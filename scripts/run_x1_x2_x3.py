"""Run X1, X2, and X3 experiments for revised.pdf (CPU only, deterministic seeds).

X1:
  - Noise injection replication at R=200 with 95% (p2.5-p97.5) and 90% (p05-p95) empirical bands
    across ALL 6 MOCHA generators (both per-generator clean subset and 134-ref shared intersection).
  - Mechanisms: adjacent_collapse (j -> j+1), adjacent_collapse_rev (j+1 -> j), random_swap, verbatim_copy.
  - Evaluates BOTH pooled MC and RW-MC (alpha=2, tracking injected collision count C_i) per replicate (H3 clause 2).
  - Random-subset null (R=1000) for MC_filt - MC_all and MC_inter - MC_all across all 6 generators.

X2:
  - Per-family original vs. noisy r_syn and delta_r_syn (noisy minus original) under adjacent_collapse
    at p=0.3 and p=0.6 (R=200) across all 6 generators (and Llama 3.3 70B fs clean for Fig. 2b).
  - Flipped metric pairs analysis: pairs whose ordering flips toward vs. away from r_hum.

X3:
  - Reference-offset stress test (Proposition 1 verification): adds reference-specific offsets
    of strength s in {0, 0.25, 0.5, 1.0, 2.0} * SD(config) to cached MOCHA scores (R=100) and
    tracks pooled MC vs. stratified MC (both independent-per-metric and shared-across-metric offsets).

Run: uv run --project envs/eval-torch python -I scripts/run_x1_x2_x3.py
Outputs: results/revised_x/x1_*.csv, x2_*.csv, x3_*.csv, summary_x1_x2_x3.md
"""
from __future__ import annotations

from concurrent.futures import ProcessPoolExecutor
import os
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

from mcaudit import estimators, stats
from mcaudit.metrics import configs, family_of
from mcaudit.mocha import SET_LABEL, SETS
from mcaudit.paths import RESULTS
from mcaudit.store import E1_DIR, git_commit, load_scores

OUT_DIR = RESULTS / "revised_x"
SEED_X1 = 202612131
SEED_X1_NULL = 202612132
SEED_X2 = 202612133
SEED_X3 = 202612134

FAMILIES_ORDER = ["bleu", "rouge", "chrf", "meteor", "bertscore", "bleurt", "comet"]


def build_arrays(syn: pd.DataFrame, scores: dict, keys: list[str]) -> tuple[dict[str, dict], np.ndarray]:
    arrays: dict[str, dict] = {}
    ref_ids_ref: np.ndarray | None = None
    common_clean: np.ndarray | None = None
    for stem, _ in SETS:
        s = syn[syn["set"] == stem].sort_values(["source_index", "level"])
        ref_ids = s.groupby("source_index", sort=True)["source_index"].first().to_numpy()
        n = len(ref_ids)
        S = np.column_stack([scores[k].reindex(s["text_id"]).to_numpy() for k in keys]).reshape(n, 6, len(keys))
        L = s["level"].to_numpy().reshape(n, 6)
        clean = ~s.groupby("source_index", sort=True)["collision"].first().to_numpy()
        assert not np.isnan(S).any(), f"missing scores in {stem}"
        if ref_ids_ref is None:
            ref_ids_ref = ref_ids
            common_clean = clean.copy()
        else:
            assert np.array_equal(ref_ids_ref, ref_ids)
            common_clean &= clean
        arrays[stem] = {"S": S, "L": L, "clean": clean, "source_index": ref_ids}
    assert common_clean is not None
    return arrays, common_clean


def inject_with_weights(
    S_clean: np.ndarray,
    mechanism: str,
    rate: float,
    rng: np.random.Generator,
    alpha: float = 2.0,
) -> tuple[np.ndarray, np.ndarray]:
    """Return (S_mod, ref_weights) where ref_weights = exp(-alpha * C_i_injected)."""
    S_mod = S_clean.copy()
    n_ref = S_mod.shape[0]
    w = np.ones(n_ref, dtype=float)
    n_corrupt = int(round(rate * n_ref))
    if n_corrupt == 0:
        return S_mod, w

    chosen = rng.choice(n_ref, size=n_corrupt, replace=False)
    if mechanism == "adjacent_collapse":
        lvl = rng.integers(0, 5, size=n_corrupt)
        S_mod[chosen, lvl + 1, :] = S_mod[chosen, lvl, :]
        w[chosen] = np.exp(-alpha * 1.0)
    elif mechanism == "adjacent_collapse_rev":
        lvl = rng.integers(0, 5, size=n_corrupt)
        S_mod[chosen, lvl, :] = S_mod[chosen, lvl + 1, :]
        w[chosen] = np.exp(-alpha * 1.0)
    elif mechanism == "random_swap":
        # Swapping two distinct levels creates 0 collisions (all 6 texts remain distinct)
        for r_idx in chosen:
            i, j = rng.choice(6, size=2, replace=False)
            tmp = S_mod[r_idx, i, :].copy()
            S_mod[r_idx, i, :] = S_mod[r_idx, j, :]
            S_mod[r_idx, j, :] = tmp
    elif mechanism == "verbatim_copy":
        lvl = rng.integers(1, 6, size=n_corrupt)
        S_mod[chosen, lvl, :] = S_mod[chosen, 0, :]
        w[chosen] = np.exp(-alpha * 1.0)
    else:
        raise ValueError(f"Unknown mechanism: {mechanism}")
    return S_mod, w


def _x1_worker(args_tuple: tuple) -> tuple[str, list[dict]]:
    stem, lbl, S_full, L_full, clean_mask, common_clean, r_hum, R, seed_gen = args_tuple
    rng = np.random.default_rng(seed_gen)
    rates = [0.0, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6]
    mechs = ("adjacent_collapse", "adjacent_collapse_rev", "random_swap", "verbatim_copy")
    rows: list[dict] = []

    for sub_name, mask in (("clean", clean_mask), ("intersection", common_clean)):
        S_base = S_full[mask]
        L_base = L_full[mask]
        n_refs = int(S_base.shape[0])
        mc_base = float(stats.meta_correlation(stats.r_syn_pooled(S_base, L_base), r_hum))
        for mech in mechs:
            for p in rates:
                if p == 0.0:
                    mcs = np.full(R, mc_base, dtype=float)
                    rw_mcs = np.full(R, mc_base, dtype=float)
                else:
                    mcs = np.empty(R, dtype=float)
                    rw_mcs = np.empty(R, dtype=float)
                    for rep in range(R):
                        S_mod, w = inject_with_weights(S_base, mech, p, rng, alpha=2.0)
                        mc_val = stats.meta_correlation(stats.r_syn_pooled(S_mod, L_base), r_hum)
                        mcs[rep] = mc_val
                        if mech == "random_swap":
                            # No duplicate pairs created -> w == 1 identically -> RW-MC == pooled MC
                            rw_mcs[rep] = mc_val
                        else:
                            rw_mcs[rep] = estimators.rw_mc(S_mod, L_base, w, r_hum)
                d_mc = mcs - mc_base
                d_rw = rw_mcs - mc_base
                rows.append(
                    {
                        "set": stem,
                        "label": lbl,
                        "subset": sub_name,
                        "n_refs": n_refs,
                        "mechanism": mech,
                        "noise_rate": p,
                        "R": R,
                        "mc_base": mc_base,
                        "mc_median": float(np.median(mcs)),
                        "mc_mean": float(np.mean(mcs)),
                        "mc_p025": float(np.quantile(mcs, 0.025)),
                        "mc_p975": float(np.quantile(mcs, 0.975)),
                        "mc_p05": float(np.quantile(mcs, 0.05)),
                        "mc_p95": float(np.quantile(mcs, 0.95)),
                        "delta_mc_median": float(np.median(d_mc)),
                        "delta_mc_p025": float(np.quantile(d_mc, 0.025)),
                        "delta_mc_p975": float(np.quantile(d_mc, 0.975)),
                        "rw_mc_median": float(np.median(rw_mcs)),
                        "rw_mc_p025": float(np.quantile(rw_mcs, 0.025)),
                        "rw_mc_p975": float(np.quantile(rw_mcs, 0.975)),
                        "delta_rw_median": float(np.median(d_rw)),
                        "delta_rw_p025": float(np.quantile(d_rw, 0.025)),
                        "delta_rw_p975": float(np.quantile(d_rw, 0.975)),
                    }
                )
    return lbl, rows


def run_x1_injection(arrays: dict[str, dict], common_clean: np.ndarray, r_hum: np.ndarray, R: int = 200) -> pd.DataFrame:
    tasks = []
    for i, (stem, lbl) in enumerate(SETS):
        d = arrays[stem]
        tasks.append((stem, lbl, d["S"], d["L"], d["clean"], common_clean, r_hum, R, SEED_X1 + i * 1000))
    rows: list[dict] = []
    n_workers = min(len(tasks), max(1, (os.cpu_count() or 4) - 1))
    with ProcessPoolExecutor(max_workers=n_workers) as ex:
        for lbl, gen_rows in ex.map(_x1_worker, tasks):
            rows.extend(gen_rows)
            print(f"  [X1] finished {lbl}", flush=True)
    return pd.DataFrame(rows)


def run_x1_random_subset_null(
    arrays: dict[str, dict], common_clean: np.ndarray, r_hum: np.ndarray, R: int = 1000
) -> pd.DataFrame:
    """Test whether observed MC_filt - MC_all and MC_inter - MC_all could arise from random subsampling."""
    rng = np.random.default_rng(SEED_X1_NULL)
    n_inter = int(common_clean.sum())
    rows: list[dict] = []
    for stem, lbl in SETS:
        d = arrays[stem]
        S, L, clean = d["S"], d["L"], d["clean"]
        n_all = S.shape[0]
        n_clean = int(clean.sum())
        mc_all = float(stats.meta_correlation(stats.r_syn_pooled(S, L), r_hum))
        mc_filt = float(stats.meta_correlation(stats.r_syn_pooled(S[clean], L[clean]), r_hum))
        mc_inter = float(stats.meta_correlation(stats.r_syn_pooled(S[common_clean], L[common_clean]), r_hum))

        for target_name, m_size, obs_mc in (("filtered", n_clean, mc_filt), ("intersection", n_inter, mc_inter)):
            null_mcs = np.empty(R, dtype=float)
            for rep in range(R):
                idx = rng.choice(n_all, size=m_size, replace=False)
                null_mcs[rep] = stats.meta_correlation(stats.r_syn_pooled(S[idx], L[idx]), r_hum)
            null_d = null_mcs - mc_all
            obs_d = obs_mc - mc_all
            # Two-sided empirical p-value relative to null median
            med_d = float(np.median(null_d))
            p_two = float((np.sum(np.abs(null_d - med_d) >= abs(obs_d - med_d)) + 1) / (R + 1))
            rows.append(
                {
                    "set": stem,
                    "label": lbl,
                    "target": target_name,
                    "n_sub": m_size,
                    "R": R,
                    "mc_all": mc_all,
                    "mc_obs": obs_mc,
                    "delta_obs": obs_d,
                    "null_mc_median": float(np.median(null_mcs)),
                    "null_delta_median": med_d,
                    "null_delta_p025": float(np.quantile(null_d, 0.025)),
                    "null_delta_p975": float(np.quantile(null_d, 0.975)),
                    "p_two_sided": p_two,
                }
            )
    return pd.DataFrame(rows)


def run_x2_per_family_and_flips(
    arrays: dict[str, dict], keys: list[str], r_hum: np.ndarray, R: int = 200
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Compute per-family delta r_syn under adjacent_collapse injection and flipped metric pairs."""
    rng = np.random.default_rng(SEED_X2)
    fams = np.array([family_of(k) for k in keys])
    K = len(keys)

    fam_rows: list[dict] = []
    flip_rows: list[dict] = []

    for stem, lbl in SETS:
        d = arrays[stem]
        S_base = d["S"][d["clean"]]
        L_base = d["L"][d["clean"]]
        r_orig = stats.r_syn_pooled(S_base, L_base)
        mc_orig = float(stats.meta_correlation(r_orig, r_hum))

        for p in (0.3, 0.6):
            rs_mat = np.empty((R, K), dtype=float)
            n_toward = np.empty(R, dtype=float)
            n_away = np.empty(R, dtype=float)
            n_flips = np.empty(R, dtype=float)
            pair_toward_counts = np.zeros((K, K), dtype=int)
            pair_away_counts = np.zeros((K, K), dtype=int)

            # Pairwise signs of r_hum and r_orig (upper triangle i < j)
            ii, jj = np.triu_indices(K, k=1)
            hum_sign = np.sign(r_hum[ii] - r_hum[jj])
            orig_sign = np.sign(r_orig[ii] - r_orig[jj])

            for rep in range(R):
                S_mod, _ = inject_with_weights(S_base, "adjacent_collapse", p, rng)
                r_new = stats.r_syn_pooled(S_mod, L_base)
                rs_mat[rep] = r_new
                new_sign = np.sign(r_new[ii] - r_new[jj])
                flipped = (new_sign != orig_sign) & (orig_sign != 0) & (new_sign != 0)
                toward = flipped & (new_sign == hum_sign)
                away = flipped & (orig_sign == hum_sign)
                n_flips[rep] = float(flipped.sum())
                n_toward[rep] = float(toward.sum())
                n_away[rep] = float(away.sum())
                for idx_p in np.flatnonzero(toward):
                    pair_toward_counts[ii[idx_p], jj[idx_p]] += 1
                for idx_p in np.flatnonzero(away):
                    pair_away_counts[ii[idx_p], jj[idx_p]] += 1

            r_mean = rs_mat.mean(axis=0)
            delta_mat = rs_mat - r_orig[None, :]
            for fam in FAMILIES_ORDER:
                fmask = fams == fam
                orig_f = float(r_orig[fmask].mean())
                noisy_f_reps = rs_mat[:, fmask].mean(axis=1)
                delta_f_reps = delta_mat[:, fmask].mean(axis=1)
                fam_rows.append(
                    {
                        "set": stem,
                        "label": lbl,
                        "noise_rate": p,
                        "R": R,
                        "family": fam,
                        "r_syn_orig": orig_f,
                        "r_syn_noisy_mean": float(noisy_f_reps.mean()),
                        "delta_mean": float(delta_f_reps.mean()),
                        "delta_median": float(np.median(delta_f_reps)),
                        "delta_p025": float(np.quantile(delta_f_reps, 0.025)),
                        "delta_p975": float(np.quantile(delta_f_reps, 0.975)),
                    }
                )

            # Top flipped pairs (net toward r_hum)
            top_pairs = []
            for a, b in zip(ii, jj):
                tw, aw = int(pair_toward_counts[a, b]), int(pair_away_counts[a, b])
                if tw + aw >= int(0.5 * R):
                    top_pairs.append((tw - aw, tw, aw, keys[a], keys[b], fams[a], fams[b]))
            top_pairs.sort(key=lambda t: abs(t[0]), reverse=True)
            top_str = "; ".join(
                f"{fa}:{ka.split('=')[0]} vs {fb}:{kb.split('=')[0]} (+{tw}/-{aw})"
                for _, tw, aw, ka, kb, fa, fb in top_pairs[:6]
            )
            mc_mean_noisy = float(stats.meta_correlation(r_mean, r_hum))
            flip_rows.append(
                {
                    "set": stem,
                    "label": lbl,
                    "noise_rate": p,
                    "R": R,
                    "mc_orig": mc_orig,
                    "mc_of_mean_rsyn": mc_mean_noisy,
                    "mean_total_flips_of_378": float(n_flips.mean()),
                    "mean_flips_toward_rhum": float(n_toward.mean()),
                    "mean_flips_away_rhum": float(n_away.mean()),
                    "net_toward_rhum": float((n_toward - n_away).mean()),
                    "frequent_flipped_pairs_ge50pct": len(top_pairs),
                    "top_pairs": top_str,
                }
            )
    return pd.DataFrame(fam_rows), pd.DataFrame(flip_rows)


def run_x3_offset_stress_test(arrays: dict[str, dict], r_hum: np.ndarray, R: int = 100) -> pd.DataFrame:
    """Add reference-specific score offsets s * SD(config) and compare pooled MC vs. stratified MC."""
    rng = np.random.default_rng(SEED_X3)
    strengths = [0.0, 0.25, 0.5, 1.0, 2.0]
    rows: list[dict] = []

    for stem, lbl in SETS:
        S = arrays[stem]["S"]  # (n_ref, 6, K)
        L = arrays[stem]["L"]
        n_ref, _, K = S.shape
        sd_k = S.reshape(n_ref * 6, K).std(axis=0)  # (K,)
        w_ones = np.ones(n_ref, dtype=float)

        base_pooled = float(stats.meta_correlation(stats.r_syn_pooled(S, L), r_hum))
        base_strat = float(stats.meta_correlation(estimators.stratified_rw_r_syn(S, L, w_ones), r_hum))

        for offset_mode in ("independent_per_metric", "shared_across_metrics"):
            for s in strengths:
                if s == 0.0:
                    p_mcs = np.full(R, base_pooled, dtype=float)
                    st_mcs = np.full(R, base_strat, dtype=float)
                    max_strat_diff = 0.0
                else:
                    p_mcs = np.empty(R, dtype=float)
                    st_mcs = np.empty(R, dtype=float)
                    max_strat_diff = 0.0
                    for rep in range(R):
                        if offset_mode == "independent_per_metric":
                            offsets = rng.normal(0.0, 1.0, size=(n_ref, 1, K)) * (s * sd_k[None, None, :])
                        else:
                            # Same latent reference difficulty b_i scaled by each config's SD
                            offsets = rng.normal(0.0, 1.0, size=(n_ref, 1, 1)) * (s * sd_k[None, None, :])
                        S_off = S + offsets
                        p_mcs[rep] = stats.meta_correlation(stats.r_syn_pooled(S_off, L), r_hum)
                        st_val = stats.meta_correlation(estimators.stratified_rw_r_syn(S_off, L, w_ones), r_hum)
                        st_mcs[rep] = st_val
                        max_strat_diff = max(max_strat_diff, abs(st_val - base_strat))
                rows.append(
                    {
                        "set": stem,
                        "label": lbl,
                        "offset_mode": offset_mode,
                        "strength_s": s,
                        "R": R,
                        "pooled_mc_median": float(np.median(p_mcs)),
                        "pooled_mc_p025": float(np.quantile(p_mcs, 0.025)),
                        "pooled_mc_p975": float(np.quantile(p_mcs, 0.975)),
                        "strat_mc_median": float(np.median(st_mcs)),
                        "strat_mc_p025": float(np.quantile(st_mcs, 0.025)),
                        "strat_mc_p975": float(np.quantile(st_mcs, 0.975)),
                        "max_abs_strat_drift": float(max_strat_diff),
                    }
                )
    return pd.DataFrame(rows)


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    t0 = time.time()
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    syn = pd.read_parquet(E1_DIR / "synthetic.parquet")
    hum = pd.read_parquet(E1_DIR / "human.parquet")
    scores = load_scores()
    keys = [k for _, _, k in configs() if k in scores]
    assert len(keys) == 28

    H = np.column_stack([scores[k].reindex(hum["text_id"]).to_numpy() for k in keys])
    r_hum = stats.spearman_cols(H, hum["score"].to_numpy())
    arrays, common_clean = build_arrays(syn, scores, keys)

    print("=== Running X1 (R=200 injection across all 6 generators + RW-MC) ===")
    df_x1 = run_x1_injection(arrays, common_clean, r_hum, R=200)
    df_x1.to_csv(OUT_DIR / "x1_noise_injection_r200.csv", index=False)

    print("=== Running X1 random-subset null (R=1000) ===")
    df_null = run_x1_random_subset_null(arrays, common_clean, r_hum, R=1000)
    df_null.to_csv(OUT_DIR / "x1_random_subset_null.csv", index=False)

    print("=== Running X2 (per-family shifts & flipped metric pairs, R=200) ===")
    df_x2_fam, df_x2_flips = run_x2_per_family_and_flips(arrays, keys, r_hum, R=200)
    df_x2_fam.to_csv(OUT_DIR / "x2_per_family_shifts.csv", index=False)
    df_x2_flips.to_csv(OUT_DIR / "x2_flipped_pairs.csv", index=False)

    print("=== Running X3 (reference-offset stress test, R=100) ===")
    df_x3 = run_x3_offset_stress_test(arrays, r_hum, R=100)
    df_x3.to_csv(OUT_DIR / "x3_offset_stress_test.csv", index=False)

    # Print key summaries
    print("\n--- X1 Summary: adjacent_collapse at p=0.3 and p=0.6 (clean subset, R=200) ---")
    sub1 = df_x1[(df_x1["subset"] == "clean") & (df_x1["mechanism"] == "adjacent_collapse") & (df_x1["noise_rate"].isin([0.3, 0.6]))]
    print(sub1[["label", "noise_rate", "mc_base", "mc_median", "delta_mc_median", "delta_mc_p025", "delta_mc_p975", "rw_mc_median", "delta_rw_median"]].round(3).to_string(index=False))

    print("\n--- X1 Random-Subset Null (R=1000) ---")
    print(df_null[["label", "target", "n_sub", "delta_obs", "null_delta_median", "null_delta_p025", "null_delta_p975", "p_two_sided"]].round(4).to_string(index=False))

    print("\n--- X2 Per-Family Delta r_syn (Llama 3.3 70B fs clean, adjacent_collapse p=0.6) ---")
    sub2 = df_x2_fam[(df_x2_fam["set"] == "llama70b_few_shot") & (df_x2_fam["noise_rate"] == 0.6)]
    print(sub2[["family", "r_syn_orig", "r_syn_noisy_mean", "delta_mean", "delta_p025", "delta_p975"]].round(4).to_string(index=False))

    print("\n--- X2 Flipped Pairs Summary (p=0.6) ---")
    print(df_x2_flips[df_x2_flips["noise_rate"] == 0.6][["label", "mc_orig", "mc_of_mean_rsyn", "mean_total_flips_of_378", "mean_flips_toward_rhum", "mean_flips_away_rhum", "net_toward_rhum"]].round(3).to_string(index=False))

    print("\n--- X3 Offset Stress Test (Qwen3-30B zs & Llama 3.3 fs, independent_per_metric) ---")
    sub3 = df_x3[(df_x3["set"].isin(["qwen3_30b_zero_shot", "llama70b_few_shot"])) & (df_x3["offset_mode"] == "independent_per_metric")]
    print(sub3[["label", "strength_s", "pooled_mc_median", "pooled_mc_p025", "pooled_mc_p975", "strat_mc_median", "max_abs_strat_drift"]].round(4).to_string(index=False))

    print(f"\nCompleted X1/X2/X3 in {time.time() - t0:.1f}s (commit {git_commit()})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
