"""E1 steps 3, 5-8: r_hum check, gate G1, r_syn (pooled / stratified), MC with and without collisions,
paired bootstrap CIs and the H2 outcome per set. Uses every metric config scored so far and labels
which families are included, so it can run before the GPU metrics exist (Dec 2 fallback).

Run: uv run --project envs/eval-torch python -I scripts/e1_analyze.py [--B 1000]
Outputs in results/e1/: rhum.csv, rsyn.csv, gate_rsyn.csv, mc.csv, summary.md
"""
from __future__ import annotations

import argparse
import json
import sys
import zipfile

import numpy as np
import pandas as pd
import yaml

from mcaudit import stats
from mcaudit.metrics import configs, family_of, normalize_key
from mcaudit.mocha import SET_LABEL, SETS
from mcaudit.paths import BASELINE_ZIP_DIR, CONFIGS, RESULTS
from mcaudit.store import E1_DIR, git_commit, load_scores


def released_rhum() -> pd.Series:
    with zipfile.ZipFile(BASELINE_ZIP_DIR / "correlations.zip") as z:
        d = json.loads(z.read("correlations/original_datasets/mocha_validation_hf_corrs.json"))
    return pd.Series({normalize_key(k): v["spearman"] for k, v in d.items()})


def build_set_arrays(syn: pd.DataFrame, scores: dict, keys: list[str]) -> dict[str, dict]:
    out = {}
    for stem, _ in SETS:
        s = syn[syn["set"] == stem].sort_values(["source_index", "level"])
        n = s["source_index"].nunique()
        S = np.column_stack([scores[k].reindex(s["text_id"]).to_numpy() for k in keys]).reshape(n, 6, len(keys))
        out[stem] = {
            "S": S,
            "L": s["level"].to_numpy().reshape(n, 6),
            "clean": ~s.groupby("source_index", sort=True)["collision"].first().to_numpy(),
            "dup": s["duplicated_item"].to_numpy().reshape(n, 6),
            # exploratory mechanism check: items that copy the reference verbatim
            "copy": (s["prediction"] == s["reference"]).to_numpy().reshape(n, 6),
        }
        assert not np.isnan(S).any(), f"missing scores in {stem}"
    return out


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")  # Windows consoles default to cp1252
    ap = argparse.ArgumentParser()
    ap.add_argument("--B", type=int, default=None, help="bootstrap replicates (default from configs/e1.yaml)")
    args = ap.parse_args()
    cfg = yaml.safe_load((CONFIGS / "e1.yaml").read_text(encoding="utf-8"))
    B = args.B or cfg["bootstrap_B"]
    out = RESULTS / "e1"

    syn = pd.read_parquet(E1_DIR / "synthetic.parquet")
    hum = pd.read_parquet(E1_DIR / "human.parquet")
    scores = load_scores()
    keys = [k for _, _, k in configs() if k in scores]
    fams = [family_of(k) for k in keys]
    fam_set = list(dict.fromkeys(fams))
    print(f"configs available: {len(keys)} of 28 ({', '.join(fam_set)})")
    if len(keys) < 3:
        print("STOP: fewer than 3 configs scored")
        return 1

    # ---- step 3: r_hum, ours vs released
    H = np.column_stack([scores[k].reindex(hum["text_id"]).to_numpy() for k in keys])
    h = hum["score"].to_numpy()
    r_hum = stats.spearman_cols(H, h)
    rel = released_rhum()
    rh = pd.DataFrame({"key": keys, "family": fams, "r_hum_ours": r_hum, "r_hum_released": rel.reindex(keys).to_numpy()})
    rh["abs_diff"] = (rh["r_hum_ours"] - rh["r_hum_released"]).abs()
    rh.to_csv(out / "rhum.csv", index=False)
    rhum_ok = bool(rh["abs_diff"].max() <= cfg["gate"]["r_hum_max_abs_diff"])

    # ---- r_syn per set and variant; gate against Table 6
    arrays = build_set_arrays(syn, scores, keys)
    t6 = pd.read_csv(CONFIGS / "table6_mocha_validation.csv", comment="#").set_index("key")
    rows, gate_rows = [], []
    for stem, d in arrays.items():
        variants = {
            "all": stats.r_syn_pooled(d["S"], d["L"]),
            "filtered": stats.r_syn_pooled(d["S"][d["clean"]], d["L"][d["clean"]]),
            "rowdrop": stats.r_syn_pooled(d["S"], d["L"], ~d["dup"]),
            "nocopy": stats.r_syn_pooled(d["S"], d["L"], ~d["copy"]),
        }
        strat, const_share = stats.r_syn_stratified(d["S"], d["L"])
        for i, k in enumerate(keys):
            rows.append({"set": stem, "key": k, "family": fams[i], **{f"r_syn_{v}": x[i] for v, x in variants.items()},
                         "r_syn_stratified": strat[i], "constant_share": const_share[i]})
            gate_rows.append({"set": stem, "key": k, "ours": variants["all"][i], "paper": t6.loc[k, stem],
                              "abs_diff": abs(variants["all"][i] - t6.loc[k, stem])})
        d["variants"] = variants
        d["strat"] = strat
    pd.DataFrame(rows).to_csv(out / "rsyn.csv", index=False)
    gate = pd.DataFrame(gate_rows)
    gate.to_csv(out / "gate_rsyn.csv", index=False)
    rsyn_ok = bool(gate["abs_diff"].max() <= cfg["gate"]["r_syn_max_abs_diff"])
    g1 = rhum_ok and rsyn_ok

    # ---- MC point estimates + paired bootstrap
    print(f"bootstrap B={B} ...")
    boot = stats.bootstrap(arrays, H, h, hum["unit"].to_numpy(), B=B, seed=cfg["seed"])
    paper_rhum = t6["hum"].reindex(keys).to_numpy()
    mc_rows = []
    for stem, d in arrays.items():
        v = d["variants"]
        point = {name: stats.meta_correlation(v[name], r_hum) for name in ("all", "filtered", "rowdrop")}
        bt = boot[stem]
        delta = bt["filtered"] - bt["all"]
        dpoint = point["filtered"] - point["all"]
        ci95 = {name: stats.percentile_ci(bt[name], 0.95) for name in point}
        fam_syn, _ = stats.family_level(v["all"], fams)
        fam_hum, _ = stats.family_level(r_hum, fams)
        mc_rows.append({
            "set": stem, "label": SET_LABEL[stem], "n_configs": len(keys), "families": "+".join(fam_set),
            "n_refs_all": int(d["S"].shape[0]), "n_refs_filtered": int(d["clean"].sum()),
            "mc_paper_28cfg": cfg["paper_mc"][stem],
            "mc_paper_same_configs": stats.meta_correlation(t6.loc[keys, stem].to_numpy(), paper_rhum),
            "mc_all": point["all"], "mc_all_lo": ci95["all"][0], "mc_all_hi": ci95["all"][1],
            "mc_filtered": point["filtered"], "mc_filtered_lo": ci95["filtered"][0], "mc_filtered_hi": ci95["filtered"][1],
            "mc_rowdrop": point["rowdrop"], "mc_rowdrop_lo": ci95["rowdrop"][0], "mc_rowdrop_hi": ci95["rowdrop"][1],
            "delta": dpoint, "delta_ci95_lo": stats.percentile_ci(delta, 0.95)[0], "delta_ci95_hi": stats.percentile_ci(delta, 0.95)[1],
            "delta_ci90_lo": stats.percentile_ci(delta, 0.90)[0], "delta_ci90_hi": stats.percentile_ci(delta, 0.90)[1],
            "h2_outcome": stats.h2_outcome(stats.percentile_ci(delta, 0.90), dpoint, cfg["h2_margin"]),
            "mc_nocopy": stats.meta_correlation(v["nocopy"], r_hum),
            "copy_items": int(d["copy"].sum()),
            "mc_stratified": stats.meta_correlation(d["strat"], r_hum),
            "mc_family_level": stats.meta_correlation(fam_syn, fam_hum) if len(fam_set) >= 3 else float("nan"),
            "B": B,
        })
    mc = pd.DataFrame(mc_rows)
    mc.to_csv(out / "mc.csv", index=False)

    # ---- summary
    f3 = lambda x: f"{x:.3f}"
    lines = [
        "# E1 results: MC with and without collisions (MOCHA validation)", "",
        f"Generated by `scripts/e1_analyze.py` at commit `{git_commit()}`. Configs: **{len(keys)} of 28** "
        f"({', '.join(fam_set)}). Bootstrap B = {B}, seed {cfg['seed']}.", "",
        "## Gate G1", "",
        f"- r_hum vs released file: max |diff| = {rh['abs_diff'].max():.4f} (limit {cfg['gate']['r_hum_max_abs_diff']}) → **{'pass' if rhum_ok else 'FAIL'}**",
        f"- unfiltered r_syn vs paper Table 6: max |diff| = {gate['abs_diff'].max():.4f} (limit {cfg['gate']['r_syn_max_abs_diff']}) → **{'pass' if rsyn_ok else 'FAIL'}**",
        f"- **G1 {'passed' if g1 else 'FAILED: no MC claim may be shown'}**", "",
        "## MC per synthetic set", "",
        "| Set | Paper MC (28 cfg) | Paper MC, same configs | Ours, all [95% CI] | Ours, filtered [95% CI] | ΔMC [90% CI] | H2 | Refs kept |",
        "| --- | --- | --- | --- | --- | --- | --- | --- |",
    ]
    for r in mc_rows:
        lines.append(
            f"| {r['label']} | {f3(r['mc_paper_28cfg'])} | {f3(r['mc_paper_same_configs'])} | "
            f"{f3(r['mc_all'])} [{f3(r['mc_all_lo'])}, {f3(r['mc_all_hi'])}] | "
            f"{f3(r['mc_filtered'])} [{f3(r['mc_filtered_lo'])}, {f3(r['mc_filtered_hi'])}] | "
            f"{r['delta']:+.3f} [{r['delta_ci90_lo']:+.3f}, {r['delta_ci90_hi']:+.3f}] | {r['h2_outcome']} | "
            f"{r['n_refs_filtered']} / {r['n_refs_all']} |")
    lines += ["", "Row-drop sensitivity, stratified and family-level MC are in `mc.csv`; per-config values in `rsyn.csv`.",
              "", "H2 outcome uses the protocol's ±0.10 margin. It is only final when all 28 configs are included."]
    (out / "summary.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))
    return 0 if g1 else 2


if __name__ == "__main__":
    sys.exit(main())
