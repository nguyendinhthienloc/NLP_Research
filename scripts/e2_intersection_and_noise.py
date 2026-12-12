"""E2: Common Clean Intersection & Controlled Noise Injection (0% - 60%).

Part 1: Evaluates all 6 synthetic generators on the exact intersection of references
        that have zero collisions across ALL 6 generators simultaneously, comparing
        against unfiltered (`all`) and generator-specific clean (`filtered`) MC with
        paired cluster bootstrap 95% CIs (B=1000).
Part 2: Injects controlled noise rates p in {0.0, 0.1, ..., 0.6} across 3 mechanisms
        (adjacent_collapse, random_swap, verbatim_copy) with R=50 replicates per cell
        starting from Llama 3.3 70B few-shot clean references (and common intersection).

Run: uv run --project envs/eval-torch python -I scripts/e2_intersection_and_noise.py [--B 1000] [--R 50]
Outputs in results/e2/: intersection_mc.csv, noise_injection.csv, summary.md
"""
from __future__ import annotations

import argparse
import sys

import numpy as np
import pandas as pd

from mcaudit import estimators, stats
from mcaudit.metrics import configs
from mcaudit.mocha import SET_LABEL, SETS
from mcaudit.paths import RESULTS
from mcaudit.store import E1_DIR, git_commit, load_scores


def build_arrays(syn: pd.DataFrame, scores: dict, keys: list[str]) -> tuple[dict[str, dict], np.ndarray]:
    """Build per-set (S, L, clean, source_index) arrays and the common clean source_index mask."""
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
            assert np.array_equal(ref_ids_ref, ref_ids), f"source_index mismatch in {stem}"
            common_clean &= clean

        arrays[stem] = {"S": S, "L": L, "clean": clean, "source_index": ref_ids}

    assert common_clean is not None
    return arrays, common_clean


def bootstrap_intersection(
    arrays: dict[str, dict],
    common_clean: np.ndarray,
    H: np.ndarray,
    h: np.ndarray,
    unit: np.ndarray,
    B: int,
    seed: int,
) -> dict[str, dict[str, np.ndarray]]:
    """Paired cluster bootstrap for all / filtered / common_intersection across all 6 sets.

    Uses `PreSortedWeightedSpearman` with bootstrap multiplicity weights (exact <= 1e-12).
    """
    rng = np.random.default_rng(seed)
    u_codes, u_inv = np.unique(unit, return_inverse=True)
    n_units = len(u_codes)
    hum_pre = estimators.PreSortedWeightedSpearman(H, h)

    n_total = len(common_clean)
    n_inter = int(common_clean.sum())
    inter_idx = np.flatnonzero(common_clean)

    syn_pre = {}
    for name, d in arrays.items():
        n_ref, n_lv, K = d["S"].shape
        pre = estimators.PreSortedWeightedSpearman(
            d["S"].reshape(n_ref * n_lv, K),
            -d["L"].reshape(n_ref * n_lv).astype(float),
        )
        syn_pre[name] = (pre, n_lv, d["clean"].astype(float))

    out = {
        name: {v: np.empty(B, dtype=float) for v in ("all", "filtered", "intersection")}
        for name in arrays
    }
    for b in range(B):
        u_counts = np.bincount(rng.integers(0, n_units, n_units), minlength=n_units).astype(float)
        r_hum = hum_pre.corr(u_counts[u_inv])

        # Shared reference multiplicities for the common intersection (generators are paired)
        c_inter_sub = np.bincount(rng.integers(0, n_inter, n_inter), minlength=n_inter).astype(float)
        c_inter_full = np.zeros(n_total, dtype=float)
        c_inter_full[inter_idx] = c_inter_sub

        for name, (pre, n_lv, clean_f) in syn_pre.items():
            c_all = np.bincount(rng.integers(0, n_total, n_total), minlength=n_total).astype(float)
            out[name]["all"][b] = stats.meta_correlation(pre.corr(np.repeat(c_all, n_lv)), r_hum)
            out[name]["filtered"][b] = stats.meta_correlation(
                pre.corr(np.repeat(c_all * clean_f, n_lv)), r_hum
            )
            out[name]["intersection"][b] = stats.meta_correlation(
                pre.corr(np.repeat(c_inter_full, n_lv)), r_hum
            )
    return out


def inject_noise_once(
    S_clean: np.ndarray,
    mechanism: str,
    rate: float,
    rng: np.random.Generator,
) -> np.ndarray:
    """Apply controlled score-level perturbation corresponding to text-level noise mechanism."""
    S_mod = S_clean.copy()
    n_ref = S_mod.shape[0]
    n_corrupt = int(round(rate * n_ref))
    if n_corrupt == 0:
        return S_mod

    chosen = rng.choice(n_ref, size=n_corrupt, replace=False)
    if mechanism == "adjacent_collapse":
        # Pick random adjacent pair (i, i+1) and copy L_i score to L_{i+1}
        lvl = rng.integers(0, 5, size=n_corrupt)
        for r_idx, i in zip(chosen, lvl):
            S_mod[r_idx, i + 1, :] = S_mod[r_idx, i, :]
    elif mechanism == "random_swap":
        # Pick two distinct levels and swap their scores
        for r_idx in chosen:
            i, j = rng.choice(6, size=2, replace=False)
            tmp = S_mod[r_idx, i, :].copy()
            S_mod[r_idx, i, :] = S_mod[r_idx, j, :]
            S_mod[r_idx, j, :] = tmp
    elif mechanism == "verbatim_copy":
        # Replace a random damaged level j in 1..5 with L0 verbatim
        lvl = rng.integers(1, 6, size=n_corrupt)
        for r_idx, j in zip(chosen, lvl):
            S_mod[r_idx, j, :] = S_mod[r_idx, 0, :]
    else:
        raise ValueError(f"Unknown mechanism: {mechanism}")
    return S_mod


def run_noise_injection(
    S_base: np.ndarray,
    L_base: np.ndarray,
    r_hum: np.ndarray,
    base_label: str,
    rates: list[float],
    R: int,
    seed: int,
) -> list[dict]:
    rng = np.random.default_rng(seed)
    mc_clean = stats.meta_correlation(stats.r_syn_pooled(S_base, L_base), r_hum)
    rows: list[dict] = []
    for mech in ("adjacent_collapse", "random_swap", "verbatim_copy"):
        for p in rates:
            mcs = np.empty(R, dtype=float)
            for rep in range(R):
                S_mod = inject_noise_once(S_base, mech, p, rng)
                mcs[rep] = stats.meta_correlation(stats.r_syn_pooled(S_mod, L_base), r_hum)
            med = float(np.median(mcs))
            mean = float(np.mean(mcs))
            p05, p95 = float(np.quantile(mcs, 0.05)), float(np.quantile(mcs, 0.95))
            rows.append(
                {
                    "base_subset": base_label,
                    "n_refs": int(S_base.shape[0]),
                    "mechanism": mech,
                    "noise_rate": float(p),
                    "R": int(R),
                    "mc_clean_baseline": float(mc_clean),
                    "mc_median": med,
                    "mc_mean": mean,
                    "delta_mc_median": med - float(mc_clean),
                    "mc_p05": p05,
                    "mc_p95": p95,
                }
            )
    return rows


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser()
    ap.add_argument("--B", type=int, default=1000, help="bootstrap replicates for Part 1")
    ap.add_argument("--R", type=int, default=50, help="noise-injection replicates per (rate, mechanism)")
    ap.add_argument("--seed", type=int, default=20261204)
    args = ap.parse_args()

    out_dir = RESULTS / "e2"
    out_dir.mkdir(parents=True, exist_ok=True)

    syn = pd.read_parquet(E1_DIR / "synthetic.parquet")
    hum = pd.read_parquet(E1_DIR / "human.parquet")
    scores = load_scores()
    keys = [k for _, _, k in configs() if k in scores]
    assert len(keys) == 28, f"Expected 28 metric configs, found {len(keys)}"

    H = np.column_stack([scores[k].reindex(hum["text_id"]).to_numpy() for k in keys])
    h = hum["score"].to_numpy()
    r_hum = stats.spearman_cols(H, h)

    arrays, common_clean = build_arrays(syn, scores, keys)
    n_inter = int(common_clean.sum())
    n_total = len(common_clean)
    print(f"Common clean intersection across all 6 generators: {n_inter} / {n_total} ({100.0 * n_inter / n_total:.1f}%)")

    # ---- Part 1: Common Clean Intersection
    boot = bootstrap_intersection(arrays, common_clean, H, h, hum["unit"].to_numpy(), B=args.B, seed=args.seed)
    inter_rows = []
    for stem, d in arrays.items():
        mc_all = stats.meta_correlation(stats.r_syn_pooled(d["S"], d["L"]), r_hum)
        mc_filt = stats.meta_correlation(stats.r_syn_pooled(d["S"][d["clean"]], d["L"][d["clean"]]), r_hum)
        mc_int = stats.meta_correlation(stats.r_syn_pooled(d["S"][common_clean], d["L"][common_clean]), r_hum)

        bt = boot[stem]
        lo_all, hi_all = stats.percentile_ci(bt["all"], 0.95)
        lo_filt, hi_filt = stats.percentile_ci(bt["filtered"], 0.95)
        lo_int, hi_int = stats.percentile_ci(bt["intersection"], 0.95)
        d_int_all = mc_int - mc_all
        lo_d, hi_d = stats.percentile_ci(bt["intersection"] - bt["all"], 0.95)

        inter_rows.append(
            {
                "set": stem,
                "label": SET_LABEL[stem],
                "n_refs_all": n_total,
                "n_refs_filtered": int(d["clean"].sum()),
                "n_refs_intersection": n_inter,
                "mc_all": mc_all,
                "mc_all_lo": lo_all,
                "mc_all_hi": hi_all,
                "mc_filtered": mc_filt,
                "mc_filtered_lo": lo_filt,
                "mc_filtered_hi": hi_filt,
                "mc_intersection": mc_int,
                "mc_intersection_lo": lo_int,
                "mc_intersection_hi": hi_int,
                "delta_inter_minus_all": d_int_all,
                "delta_inter_ci95_lo": lo_d,
                "delta_inter_ci95_hi": hi_d,
                "B": args.B,
            }
        )
    inter_df = pd.DataFrame(inter_rows)
    inter_df.to_csv(out_dir / "intersection_mc.csv", index=False)

    # ---- Part 2: Controlled Noise Injection (0% - 60%)
    rates = [0.0, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6]
    d_l70 = arrays["llama70b_few_shot"]
    noise_rows = []
    noise_rows.extend(
        run_noise_injection(
            d_l70["S"][d_l70["clean"]],
            d_l70["L"][d_l70["clean"]],
            r_hum,
            base_label="llama70b_few_shot_clean",
            rates=rates,
            R=args.R,
            seed=args.seed + 101,
        )
    )
    noise_rows.extend(
        run_noise_injection(
            d_l70["S"][common_clean],
            d_l70["L"][common_clean],
            r_hum,
            base_label="llama70b_few_shot_intersection",
            rates=rates,
            R=args.R,
            seed=args.seed + 202,
        )
    )
    noise_df = pd.DataFrame(noise_rows)
    noise_df.to_csv(out_dir / "noise_injection.csv", index=False)

    # ---- Summary markdown
    f3 = lambda x: f"{x:.3f}"
    lines = [
        "# E2 Results: Common Clean Intersection & Controlled Noise Injection",
        "",
        f"Generated by `scripts/e2_intersection_and_noise.py` at commit `{git_commit()}`. "
        f"Configs: **28 of 28**. Bootstrap B = {args.B}, noise replicates R = {args.R}, seed = {args.seed}.",
        "",
        f"## Part 1: Common Clean Intersection ({n_inter} / {n_total} references, {100.0 * n_inter / n_total:.1f}%)",
        "",
        "| Generator | MC all [95% CI] | MC filtered [95% CI] | MC intersection [95% CI] | Δ(inter − all) [95% CI] |",
        "| --- | --- | --- | --- | --- |",
    ]
    for r in inter_rows:
        lines.append(
            f"| {r['label']} | {f3(r['mc_all'])} [{f3(r['mc_all_lo'])}, {f3(r['mc_all_hi'])}] | "
            f"{f3(r['mc_filtered'])} [{f3(r['mc_filtered_lo'])}, {f3(r['mc_filtered_hi'])}] | "
            f"{f3(r['mc_intersection'])} [{f3(r['mc_intersection_lo'])}, {f3(r['mc_intersection_hi'])}] | "
            f"{r['delta_inter_minus_all']:+.3f} [{r['delta_inter_ci95_lo']:+.3f}, {r['delta_inter_ci95_hi']:+.3f}] |"
        )

    lines += [
        "",
        "## Part 2: Controlled Noise Injection (Llama 3.3 70B few-shot clean, n=1,181)",
        "",
        "| Mechanism | p = 0.0 | p = 0.2 | p = 0.4 | p = 0.6 | ΔMC (p=0.6) |",
        "| --- | --- | --- | --- | --- | --- |",
    ]
    sub = noise_df[noise_df["base_subset"] == "llama70b_few_shot_clean"]
    for mech in ("adjacent_collapse", "random_swap", "verbatim_copy"):
        m = sub[sub["mechanism"] == mech].set_index("noise_rate")
        lines.append(
            f"| {mech} | {f3(m.loc[0.0, 'mc_median'])} | "
            f"{f3(m.loc[0.2, 'mc_median'])} [{f3(m.loc[0.2, 'mc_p05'])}, {f3(m.loc[0.2, 'mc_p95'])}] | "
            f"{f3(m.loc[0.4, 'mc_median'])} [{f3(m.loc[0.4, 'mc_p05'])}, {f3(m.loc[0.4, 'mc_p95'])}] | "
            f"{f3(m.loc[0.6, 'mc_median'])} [{f3(m.loc[0.6, 'mc_p05'])}, {f3(m.loc[0.6, 'mc_p95'])}] | "
            f"{m.loc[0.6, 'delta_mc_median']:+.3f} |"
        )
    (out_dir / "summary.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))
    return 0


if __name__ == "__main__":
    sys.exit(main())
