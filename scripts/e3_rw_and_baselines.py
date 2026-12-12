"""E3: Reliability-Weighted MC (RW-MC), Family-MC, DHP/Dual-Perspective Baselines,
and Cross-Dataset Collision Diagnostics (MOCHA, RoSE, CUS-QA).

Run: uv run --project envs/eval-torch python -I scripts/e3_rw_and_baselines.py [--B 1000]
Outputs in results/e3/:
    - rw_and_family_mc.csv
    - dhp_dual_baselines.csv
    - cross_dataset_collisions.csv
    - summary.md
"""
from __future__ import annotations

import argparse
import json
import sys
import zipfile

import numpy as np
import pandas as pd

from mcaudit import diagnostics, estimators, stats
from mcaudit.metrics import configs, family_of
from mcaudit.mocha import SET_LABEL, SETS
from mcaudit.paths import BASELINE_ZIP_DIR, RESULTS
from mcaudit.store import E1_DIR, git_commit, load_scores


def audit_zip_archive(zip_name: str, dataset_name: str) -> list[dict]:
    """Compute per-file reference diagnostics directly from a meta-judge zip archive."""
    zpath = BASELINE_ZIP_DIR / zip_name
    if not zpath.exists():
        return []

    rows_summary: list[dict] = []
    with zipfile.ZipFile(zpath) as z:
        jsonl_files = sorted(n for n in z.namelist() if n.endswith(".jsonl"))
        for fname in jsonl_files:
            stem = fname.rsplit("/", 1)[-1].removesuffix(".jsonl")
            records = []
            for line in z.read(fname).decode("utf-8").splitlines():
                if not line.strip():
                    continue
                d = json.loads(line)
                extra = d.get("extra") or {}
                records.append(
                    {
                        "set": stem,
                        "source_index": int(extra["source_index"]),
                        "level": int(extra["damage_level"]),
                        "reference": d.get("reference") or "",
                        "prediction": d.get("prediction") or "",
                    }
                )
            if not records:
                continue
            df_file = pd.DataFrame(records)
            diag = diagnostics.reference_diagnostics(df_file)
            n_refs = len(diag)
            coll_rate = float((diag["n_exact_dup_pairs"] > 0).mean())
            rows_summary.append(
                {
                    "dataset": dataset_name,
                    "file_stem": stem,
                    "n_refs": int(n_refs),
                    "collision_rate": coll_rate,
                    "mean_unique_levels": float(diag["n_unique_levels"].mean()),
                    "mean_exact_dup_pairs": float(diag["n_exact_dup_pairs"].mean()),
                    "mean_adj_collapses": float(diag["n_adj_collapses"].mean()),
                    "l0_eq_l5_rate": float(diag["has_l0_eq_l5"].mean()),
                    "l0_eq_ref_rate": float(diag["has_l0_eq_ref"].mean()),
                    "any_eq_ref_rate": float(diag["has_any_eq_ref"].mean()),
                    "mean_adj_edit_ratio": float(diag["mean_adj_edit_ratio"].mean()),
                    "mean_w_dup": float(diag["w_dup"].mean()),
                    "mean_w_rel": float(diag["w_rel"].mean()),
                }
            )
    return rows_summary


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser()
    ap.add_argument("--B", type=int, default=1000, help="paired bootstrap replicates")
    ap.add_argument("--seed", type=int, default=20261205)
    ap.add_argument("--skip-cross-dataset", action="store_true", help="skip rose.zip & cus_qa.zip audit")
    args = ap.parse_args()

    out_dir = RESULTS / "e3"
    out_dir.mkdir(parents=True, exist_ok=True)

    syn = pd.read_parquet(E1_DIR / "synthetic.parquet")
    hum = pd.read_parquet(E1_DIR / "human.parquet")
    scores = load_scores()
    keys = [k for _, _, k in configs() if k in scores]
    fams = [family_of(k) for k in keys]
    assert len(keys) == 28, f"Expected 28 metric configs, found {len(keys)}"

    H = np.column_stack([scores[k].reindex(hum["text_id"]).to_numpy() for k in keys])
    h = hum["score"].to_numpy()
    r_hum = stats.spearman_cols(H, h)

    # ---- Compute per-reference diagnostics on MOCHA
    print("Computing per-reference diagnostics on MOCHA ...")
    diag_mocha = diagnostics.reference_diagnostics(syn)

    sets_data: dict[str, dict] = {}
    for stem, _ in SETS:
        s = syn[syn["set"] == stem].sort_values(["source_index", "level"])
        d_ref = diag_mocha[diag_mocha["set"] == stem].sort_values("source_index")
        n = len(d_ref)
        S = np.column_stack([scores[k].reindex(s["text_id"]).to_numpy() for k in keys]).reshape(n, 6, len(keys))
        L = s["level"].to_numpy().reshape(n, 6)
        sets_data[stem] = {
            "S": S,
            "L": L,
            "clean": (d_ref["n_exact_dup_pairs"].to_numpy() == 0),
            "w_dup": d_ref["w_dup"].to_numpy(dtype=float),
            "w_rel": d_ref["w_rel"].to_numpy(dtype=float),
            "diag": d_ref,
        }

    # ---- Paired bootstrap for RW-MC and Family-MC
    print(f"Running paired bootstrap B={args.B} for RW-MC & Family-MC ...")
    boot = estimators.bootstrap_rw_and_family(
        sets_data, H, h, hum["unit"].to_numpy(), fams, B=args.B, seed=args.seed
    )

    rw_rows = []
    baseline_rows = []
    for stem, d in sets_data.items():
        S, L, clean, w_rel, w_dup = d["S"], d["L"], d["clean"], d["w_rel"], d["w_dup"]
        rs_all = stats.r_syn_pooled(S, L)
        rs_filt = stats.r_syn_pooled(S[clean], L[clean])
        rs_rw = estimators.rw_r_syn(S, L, w_rel)
        rs_dup = estimators.rw_r_syn(S, L, w_dup)

        bt = boot[stem]
        ci = {k: stats.percentile_ci(bt[k], 0.95) for k in bt}
        rw_rows.append(
            {
                "set": stem,
                "label": SET_LABEL[stem],
                "n_refs": int(S.shape[0]),
                "n_clean": int(clean.sum()),
                "mean_w_dup": float(w_dup.mean()),
                "mean_w_rel": float(w_rel.mean()),
                "mc_all": stats.meta_correlation(rs_all, r_hum),
                "mc_all_lo": ci["mc_all"][0],
                "mc_all_hi": ci["mc_all"][1],
                "mc_filtered": stats.meta_correlation(rs_filt, r_hum),
                "mc_filtered_lo": ci["mc_filtered"][0],
                "mc_filtered_hi": ci["mc_filtered"][1],
                "rw_mc": stats.meta_correlation(rs_rw, r_hum),
                "rw_mc_lo": ci["mc_rw"][0],
                "rw_mc_hi": ci["mc_rw"][1],
                "rw_mc_dup": stats.meta_correlation(rs_dup, r_hum),
                "rw_mc_dup_lo": ci["mc_rw_dup"][0],
                "rw_mc_dup_hi": ci["mc_rw_dup"][1],
                "fam_mc_all": estimators.family_mc(rs_all, r_hum, fams),
                "fam_mc_all_lo": ci["fam_all"][0],
                "fam_mc_all_hi": ci["fam_all"][1],
                "fam_mc_filtered": estimators.family_mc(rs_filt, r_hum, fams),
                "fam_mc_filtered_lo": ci["fam_filtered"][0],
                "fam_mc_filtered_hi": ci["fam_filtered"][1],
                "fam_rw_mc": estimators.family_mc(rs_rw, r_hum, fams),
                "fam_rw_mc_lo": ci["fam_rw"][0],
                "fam_rw_mc_hi": ci["fam_rw"][1],
                "B": args.B,
            }
        )

        # ---- DHP Discernment & Dual-Perspective Local Accuracy baselines (unweighted vs RW)
        dhp_unw = estimators.dhp_discernment(S, L, ref_weights=None, r_hum=r_hum)
        dhp_rw = estimators.dhp_discernment(S, L, ref_weights=w_rel, r_hum=r_hum)
        dual_unw = estimators.dual_perspective_local_acc(S, L, ref_weights=None, r_hum=r_hum)
        dual_rw = estimators.dual_perspective_local_acc(S, L, ref_weights=w_rel, r_hum=r_hum)

        baseline_rows.append(
            {
                "set": stem,
                "label": SET_LABEL[stem],
                "dhp_mc_sig_adj_unw": float(dhp_unw["mc_sig_adj"]),
                "dhp_mc_sig_all_unw": float(dhp_unw["mc_sig_all"]),
                "dhp_mc_eff_adj_unw": float(dhp_unw["mc_effect_adj"]),
                "dhp_mc_eff_all_unw": float(dhp_unw["mc_effect_all"]),
                "dhp_mc_sig_adj_rw": float(dhp_rw["mc_sig_adj"]),
                "dhp_mc_sig_all_rw": float(dhp_rw["mc_sig_all"]),
                "dhp_mc_eff_adj_rw": float(dhp_rw["mc_effect_adj"]),
                "dhp_mc_eff_all_rw": float(dhp_rw["mc_effect_all"]),
                "dual_mc_local_unw": float(dual_unw["mc_local_acc"]),
                "dual_mc_global_unw": float(dual_unw["mc_global_acc"]),
                "dual_mc_local_rw": float(dual_rw["mc_local_acc"]),
                "dual_mc_global_rw": float(dual_rw["mc_global_acc"]),
                "mean_local_acc_unw": float(np.mean(dual_unw["local_acc"])),
                "mean_local_acc_rw": float(np.mean(dual_rw["local_acc"])),
            }
        )

    rw_df = pd.DataFrame(rw_rows)
    rw_df.to_csv(out_dir / "rw_and_family_mc.csv", index=False)

    base_df = pd.DataFrame(baseline_rows)
    base_df.to_csv(out_dir / "dhp_dual_baselines.csv", index=False)

    # ---- Cross-dataset collision audit (MOCHA + RoSE + CUS-QA)
    cross_rows = []
    for stem, d in sets_data.items():
        diag = d["diag"]
        cross_rows.append(
            {
                "dataset": "mocha",
                "file_stem": stem,
                "n_refs": int(len(diag)),
                "collision_rate": float((diag["n_exact_dup_pairs"] > 0).mean()),
                "mean_unique_levels": float(diag["n_unique_levels"].mean()),
                "mean_exact_dup_pairs": float(diag["n_exact_dup_pairs"].mean()),
                "mean_adj_collapses": float(diag["n_adj_collapses"].mean()),
                "l0_eq_l5_rate": float(diag["has_l0_eq_l5"].mean()),
                "l0_eq_ref_rate": float(diag["has_l0_eq_ref"].mean()),
                "any_eq_ref_rate": float(diag["has_any_eq_ref"].mean()),
                "mean_adj_edit_ratio": float(diag["mean_adj_edit_ratio"].mean()),
                "mean_w_dup": float(diag["w_dup"].mean()),
                "mean_w_rel": float(diag["w_rel"].mean()),
            }
        )

    if not args.skip_cross_dataset:
        print("Auditing rose.zip and cus_qa.zip for cross-dataset collision diagnostics ...")
        cross_rows.extend(audit_zip_archive("rose.zip", "rose"))
        cross_rows.extend(audit_zip_archive("cus_qa.zip", "cus_qa"))

    cross_df = pd.DataFrame(cross_rows)
    cross_df.to_csv(out_dir / "cross_dataset_collisions.csv", index=False)

    # ---- Summary markdown
    f3 = lambda x: f"{x:.3f}" if pd.notna(x) else "NaN"
    lines = [
        "# E3 Results: RW-MC, Family-MC, DHP/Dual-Perspective Baselines & Cross-Dataset Audit",
        "",
        f"Generated by `scripts/e3_rw_and_baselines.py` at commit `{git_commit()}`. "
        f"Configs: **28 of 28** (7 families). Bootstrap B = {args.B}, seed = {args.seed}.",
        "",
        "## 1. RW-MC & Family-MC (MOCHA, 28 configs / 7 families)",
        "",
        "| Generator | MC all [95% CI] | MC filt [95% CI] | RW-MC [95% CI] | Fam-MC all [95% CI] | Fam-RW-MC [95% CI] |",
        "| --- | --- | --- | --- | --- | --- |",
    ]
    for r in rw_rows:
        lines.append(
            f"| {r['label']} | {f3(r['mc_all'])} [{f3(r['mc_all_lo'])}, {f3(r['mc_all_hi'])}] | "
            f"{f3(r['mc_filtered'])} [{f3(r['mc_filtered_lo'])}, {f3(r['mc_filtered_hi'])}] | "
            f"{f3(r['rw_mc'])} [{f3(r['rw_mc_lo'])}, {f3(r['rw_mc_hi'])}] | "
            f"{f3(r['fam_mc_all'])} [{f3(r['fam_mc_all_lo'])}, {f3(r['fam_mc_all_hi'])}] | "
            f"{f3(r['fam_rw_mc'])} [{f3(r['fam_rw_mc_lo'])}, {f3(r['fam_rw_mc_hi'])}] |"
        )

    lines += [
        "",
        "## 2. DHP Discernment & Dual-Perspective Local Accuracy (Spearman MC vs r_hum)",
        "",
        "| Generator | DHP Eff-All (Unw) | DHP Eff-All (RW) | Dual Local-Acc (Unw) | Dual Local-Acc (RW) | Dual Global-Acc (RW) |",
        "| --- | --- | --- | --- | --- | --- |",
    ]
    for r in baseline_rows:
        lines.append(
            f"| {r['label']} | {f3(r['dhp_mc_eff_all_unw'])} | {f3(r['dhp_mc_eff_all_rw'])} | "
            f"{f3(r['dual_mc_local_unw'])} | {f3(r['dual_mc_local_rw'])} | {f3(r['dual_mc_global_rw'])} |"
        )

    lines += [
        "",
        "## 3. Cross-Dataset Collision Diagnostics (Dataset-level Means)",
        "",
        "| Dataset | Files | Mean Coll. Rate | Min–Max Coll. Rate | Mean L0==L5 | Mean L0==Ref | Mean w_rel |",
        "| --- | --- | --- | --- | --- | --- | --- |",
    ]
    for ds_name, g in cross_df.groupby("dataset", sort=False):
        lines.append(
            f"| {ds_name} | {len(g)} | {100.0 * g['collision_rate'].mean():.1f}% | "
            f"{100.0 * g['collision_rate'].min():.1f}%–{100.0 * g['collision_rate'].max():.1f}% | "
            f"{100.0 * g['l0_eq_l5_rate'].mean():.1f}% | {100.0 * g['l0_eq_ref_rate'].mean():.1f}% | "
            f"{g['mean_w_rel'].mean():.3f} |"
        )

    (out_dir / "summary.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))
    return 0


if __name__ == "__main__":
    sys.exit(main())
