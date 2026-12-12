"""E6: Public Perturbation Dataset Audit CLI (DHP Benchmark / Dual-Perspective).

Loads JSON, JSONL, or CSV perturbation datasets with columns (or auto-mapped fields)
`(source_index, level, prediction, reference)` and optional metric score columns, then runs:
  - `mcaudit.diagnostics.reference_diagnostics`: collision rates, adjacent collapses,
    boundary checks (L0==L5, L0==Ref), edit diversity, and continuous weights `w_dup`, `w_rel`.
  - `mcaudit.estimators`: unweighted vs reliability-weighted `r_syn`, `dhp_discernment`,
    `dual_perspective_local_acc`, and (if `r_hum` is provided) `MC_all`, `MC_filtered`, `RW-MC`.

Run:
    uv run --project envs/eval-torch python -I scripts/e6_public_audit.py --self-test
    uv run --project envs/eval-torch python -I scripts/e6_public_audit.py --input path/to/file.jsonl
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

import numpy as np
import pandas as pd

from mcaudit import diagnostics, estimators, stats
from mcaudit.paths import RAW, RESULTS
from mcaudit.store import git_commit


def _load_perturbation_file(path: Path) -> pd.DataFrame:
    """Load JSON, JSONL, or CSV perturbation data into a normalized DataFrame."""
    suf = path.suffix.lower()
    if suf == ".csv":
        df = pd.read_csv(path)
    elif suf == ".parquet":
        df = pd.read_parquet(path)
    elif suf in (".jsonl", ".json"):
        raw = path.read_text(encoding="utf-8")
        if suf == ".jsonl":
            records = [json.loads(line) for line in raw.splitlines() if line.strip()]
        else:
            obj = json.loads(raw)
            records = obj if isinstance(obj, list) else obj.get("data", [obj])
        flat = []
        for r in records:
            row = dict(r)
            extra = row.pop("extra", None)
            if isinstance(extra, dict):
                row.setdefault("source_index", extra.get("source_index"))
                row.setdefault("level", extra.get("damage_level", extra.get("level")))
            flat.append(row)
        df = pd.DataFrame(flat)
    else:
        raise ValueError(f"Unsupported file format: {path}")

    # Normalize common column aliases from DHP / Dual-Perspective / Meta-Judge formats
    rename_map = {}
    for target, aliases in (
        ("source_index", ("source_index", "ref_id", "doc_id", "id", "example_id")),
        ("level", ("level", "damage_level", "perturbation_level", "severity", "step")),
        ("prediction", ("prediction", "perturbed_text", "candidate", "hypothesis", "summary", "text")),
        ("reference", ("reference", "gold", "original", "source_summary")),
        ("set", ("set", "generator", "perturbation_type", "dataset")),
    ):
        if target not in df.columns:
            for a in aliases:
                if a in df.columns:
                    rename_map[a] = target
                    break
    if rename_map:
        df = df.rename(columns=rename_map)

    for req in ("source_index", "level", "prediction"):
        if req not in df.columns:
            raise ValueError(f"Missing required column '{req}' in {path} (columns: {list(df.columns)})")

    if "set" not in df.columns:
        df["set"] = path.stem
    return df


def _build_self_test_fixture(seed: int = 20261207) -> tuple[pd.DataFrame, dict[str, np.ndarray], np.ndarray]:
    """Create a realistic synthetic perturbation fixture with 120 references x 6 levels,
    controlled collisions (30% of references), and 8 simulated metric score columns + oracle r_hum.
    """
    rng = np.random.default_rng(seed)
    n_refs, n_lv, n_metrics = 120, 6, 8
    rows = []
    # True metric quality (correlation with human judgments)
    true_quality = np.linspace(0.25, 0.85, n_metrics)
    S = np.empty((n_refs, n_lv, n_metrics), dtype=float)

    for i in range(n_refs):
        ref = f"Reference sentence {i} with key entity Alpha{i} and fact Beta{i}."
        is_colliding = i < int(0.30 * n_refs)
        preds = [
            f"Reference sentence {i} with key entity Alpha{i} and fact Beta{i}." if lv == 0 else
            f"Perturbed level {lv} for ref {i} altering {lv} facts " + ("noise " * lv)
            for lv in range(n_lv)
        ]
        if is_colliding:
            # Inject adjacent collapse L1 == L2 and L3 == L4
            preds[2] = preds[1]
            preds[4] = preds[3]

        for lv in range(n_lv):
            rows.append(
                {
                    "set": "self_test_fixture",
                    "source_index": i,
                    "level": lv,
                    "reference": ref,
                    "prediction": preds[lv],
                }
            )
            for k in range(n_metrics):
                # Stronger metrics track -lv more faithfully; colliding levels get identical scores
                eff_lv = 1 if (is_colliding and lv == 2) else (3 if (is_colliding and lv == 4) else lv)
                signal = -true_quality[k] * eff_lv
                noise = rng.normal(0.0, 1.0 - 0.6 * true_quality[k])
                S[i, lv, k] = signal + noise

    df = pd.DataFrame(rows)
    metric_cols = {f"metric_{k}": S[:, :, k] for k in range(n_metrics)}
    return df, metric_cols, true_quality


def audit_dataset(
    df: pd.DataFrame,
    metric_scores: np.ndarray | None = None,
    r_hum: np.ndarray | None = None,
) -> pd.DataFrame:
    """Run full diagnostic & estimator audit on a perturbation DataFrame."""
    diag = diagnostics.reference_diagnostics(df)
    summary_rows = []
    for set_name, g_diag in diag.groupby("set", sort=False):
        row = {
            "set": set_name,
            "n_refs": int(len(g_diag)),
            "collision_rate": float((g_diag["n_exact_dup_pairs"] > 0).mean()),
            "mean_unique_levels": float(g_diag["n_unique_levels"].mean()),
            "mean_exact_dup_pairs": float(g_diag["n_exact_dup_pairs"].mean()),
            "mean_adj_collapses": float(g_diag["n_adj_collapses"].mean()),
            "l0_eq_l5_rate": float(g_diag["has_l0_eq_l5"].mean()),
            "l0_eq_ref_rate": float(g_diag["has_l0_eq_ref"].mean()),
            "mean_adj_edit_ratio": float(g_diag["mean_adj_edit_ratio"].mean()),
            "mean_w_dup": float(g_diag["w_dup"].mean()),
            "mean_w_rel": float(g_diag["w_rel"].mean()),
        }
        if metric_scores is not None:
            g_df = df[df["set"] == set_name].sort_values(["source_index", "level"])
            n_ref = len(g_diag)
            n_lv = len(g_df) // n_ref
            L = g_df["level"].to_numpy().reshape(n_ref, n_lv)
            S = metric_scores
            w_rel = g_diag.sort_values("source_index")["w_rel"].to_numpy(dtype=float)
            clean = g_diag.sort_values("source_index")["n_exact_dup_pairs"].to_numpy() == 0

            dhp_unw = estimators.dhp_discernment(S, L, ref_weights=None, r_hum=r_hum)
            dhp_rw = estimators.dhp_discernment(S, L, ref_weights=w_rel, r_hum=r_hum)
            dual_unw = estimators.dual_perspective_local_acc(S, L, ref_weights=None, r_hum=r_hum)
            dual_rw = estimators.dual_perspective_local_acc(S, L, ref_weights=w_rel, r_hum=r_hum)

            row["mean_dhp_sig_adj_unw"] = float(np.mean(dhp_unw["sig_frac_adj"]))
            row["mean_dhp_sig_adj_rw"] = float(np.mean(dhp_rw["sig_frac_adj"]))
            row["mean_dual_local_acc_unw"] = float(np.mean(dual_unw["local_acc"]))
            row["mean_dual_local_acc_rw"] = float(np.mean(dual_rw["local_acc"]))
            if r_hum is not None:
                rs_all = stats.r_syn_pooled(S, L)
                rs_filt = stats.r_syn_pooled(S[clean], L[clean])
                rs_rw = estimators.rw_r_syn(S, L, w_rel)
                row["mc_all"] = stats.meta_correlation(rs_all, r_hum)
                row["mc_filtered"] = stats.meta_correlation(rs_filt, r_hum)
                row["rw_mc"] = stats.meta_correlation(rs_rw, r_hum)
                row["dhp_mc_eff_all_rw"] = float(dhp_rw["mc_effect_all"])
                row["dual_mc_local_rw"] = float(dual_rw["mc_local_acc"])
        summary_rows.append(row)
    return pd.DataFrame(summary_rows)


def scan_local_public_datasets() -> list[Path]:
    """Check data/raw/ for any downloaded DHP or Dual-Perspective files."""
    if not RAW.exists():
        return []
    found = []
    for p in RAW.rglob("*"):
        if p.is_file() and p.suffix.lower() in (".json", ".jsonl", ".csv"):
            low = str(p).lower()
            if any(tok in low for tok in ("dhp", "dual", "perspective", "perturb")):
                found.append(p)
    return sorted(found)


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", type=Path, default=None, help="Path to public perturbation JSON/JSONL/CSV file")
    ap.add_argument("--self-test", action="store_true", help="Run end-to-end verification on synthetic fixture")
    args = ap.parse_args()

    out_dir = RESULTS / "e6"
    out_dir.mkdir(parents=True, exist_ok=True)

    if args.self_test:
        local_files = scan_local_public_datasets()
        print(f"Local DHP/Dual-Perspective files in data/raw/: {len(local_files)}")
        df_fix, metric_dict, r_hum = _build_self_test_fixture()
        S = np.stack([metric_dict[k] for k in sorted(metric_dict)], axis=-1)
        res = audit_dataset(df_fix, metric_scores=S, r_hum=r_hum)
        res.to_csv(out_dir / "self_test_audit.csv", index=False)

        r = res.iloc[0]
        assert abs(r["collision_rate"] - 0.30) < 1e-9, f"Expected 0.30 collision rate, got {r['collision_rate']}"
        assert 0.0 < r["mean_w_rel"] < 1.0
        assert r["rw_mc"] > 0.5

        lines = [
            "# E6 Self-Test & Public Perturbation Audit CLI Verification",
            "",
            f"Generated by `scripts/e6_public_audit.py --self-test` at commit `{git_commit()}`.",
            f"Local DHP / Dual-Perspective files detected in `data/raw/`: **{len(local_files)}**.",
            "",
            "## Self-Test Fixture Audit (120 refs × 6 levels, 30% injected collision rate, 8 simulated metrics)",
            "",
            f"- Collision rate: **{100.0 * r['collision_rate']:.1f}%** (expected 30.0%)",
            f"- Mean unique levels: **{r['mean_unique_levels']:.2f} / 6**",
            f"- Mean exact duplicate pairs: **{r['mean_exact_dup_pairs']:.2f} / 15**",
            f"- Mean reliability weight `w_dup`: **{r['mean_w_dup']:.3f}**, `w_rel`: **{r['mean_w_rel']:.3f}**",
            f"- `MC_all` = **{r['mc_all']:.3f}**, `MC_filtered` = **{r['mc_filtered']:.3f}**, `RW-MC` = **{r['rw_mc']:.3f}**",
            f"- DHP Discernment (RW) MC = **{r['dhp_mc_eff_all_rw']:.3f}**, Dual-Perspective Local Acc (RW) MC = **{r['dual_mc_local_rw']:.3f}**",
            "- Status: **PASS**",
        ]
        (out_dir / "summary.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
        print("\n".join(lines))
        return 0

    if args.input is None:
        print("Error: specify either --input <path> or --self-test")
        return 2

    df = _load_perturbation_file(args.input)
    res = audit_dataset(df)
    out_csv = out_dir / f"{args.input.stem}_audit.csv"
    res.to_csv(out_csv, index=False)
    print(res.to_string(index=False))
    print(f"Saved audit to {out_csv}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
