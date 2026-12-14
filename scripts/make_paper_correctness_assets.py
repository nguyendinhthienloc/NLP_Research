r"""Paper assets for the 2026-12-14 correctness pass (Review v2 fixes 1, 3, 4, 6, 7). Reads results/ only.

Writes (generated; never edit by hand):
  paper/figures/data/rev_extra_numbers.tex   macros \px... used in the text
  paper/tables/tabK-twolevel-deltas.tex      headline contrasts under metric-suite uncertainty (fix 6)
  paper/tables/tabL-keepone.tex              row-drop vs. keep-lowest / keep-highest per collision group (fix 7)

Inputs: results/revision/extra_summary.json, extra_rowdrop_variants.csv, extra_headline_deltas_suite.csv,
        extra_injection_modes.csv, extra_rowdrop_coverage.csv, rev3_mocha_length_bins.csv.
Run: python -I scripts/make_paper_correctness_assets.py   (pandas only)
Rounding: half-up, 3 dp for correlations/differences, 1 dp for percentages (ledger rule).
"""
from __future__ import annotations

import json
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RV = ROOT / "results" / "revision"
DATA = ROOT / "paper" / "figures" / "data"
TABLES = ROOT / "paper" / "tables"

ORDER = [
    ("qwen3_30b_zero_shot", r"\GenQwen{} zs"),
    ("qwen3_30b_few_shot", r"\GenQwen{} fs"),
    ("llama70b_few_shot", r"\GenLlama{} fs"),
    ("llama70b_zero_shot", r"\GenLlama{} zs"),
    ("llama4scout_few_shot", r"\GenScout{} fs"),
    ("llama4scout_zero_shot", r"\GenScout{} zs"),
]
LABEL = dict(ORDER)


def r3(x: float) -> str:
    s = str(Decimal(repr(float(x))).quantize(Decimal("0.001"), ROUND_HALF_UP))
    return "$-$" + s[1:] if s.startswith("-") else s


def sg(x: float) -> str:
    return ("$+$" if float(x) >= 0 else "") + r3(x)


def pct(x: float) -> str:
    return str(Decimal(repr(100 * float(x))).quantize(Decimal("0.1"), ROUND_HALF_UP))


def ci(lo: float, hi: float) -> str:
    return f"[{r3(lo)}, {r3(hi)}]"


def thousands(n: int) -> str:
    return f"{int(n):,}".replace(",", "{,}")


def main() -> int:
    m: dict[str, str] = {}

    # Fix 1: length vs. generator
    L = json.loads((RV / "extra_summary.json").read_text(encoding="utf-8"))["length"]
    m["pxRhoAll"], m["pxNFiles"] = r3(L["rho_all48"]), str(L["n_files"])
    m["pxNLenAll"] = str(L["n_distinct_lengths_all"])
    m["pxRhoQA"], m["pxPQA"], m["pxNQA"] = r3(L["rho_qa42"]), f"{L['p_qa42']:.2f}", str(L["n_qa_files"])
    m["pxRhoCus"], m["pxPCus"] = r3(L["rho_cusqa36"]), f"{L['p_cusqa36']:.2f}"
    m["pxRtwoGen"] = str(Decimal(repr(100 * L["r2_qa_generator"])).quantize(Decimal("1"), ROUND_HALF_UP))
    m["pxRtwoLen"] = str(Decimal(repr(100 * L["r2_qa_length_group"])).quantize(Decimal("1"), ROUND_HALF_UP))
    bins = pd.read_csv(RV / "rev3_mocha_length_bins.csv").set_index(["set", "word_bin"])
    m["pxShortQZ"] = pct(bins.loc[("qwen3_30b_zero_shot", "1-3"), "exact_coll_rate"])
    m["pxShortLF"] = pct(bins.loc[("llama70b_few_shot", "1-3"), "exact_coll_rate"])

    # Fix 4: what row-drop actually drops
    cov = pd.read_csv(RV / "extra_rowdrop_coverage.csv").set_index("set")
    q = cov.loc["qwen3_30b_zero_shot"]
    m["pxRowDroppedQZ"], m["pxRowTotal"] = thousands(q.rows_dropped), thousands(q.rows_total)
    m["pxRowZeroQZ"], m["pxRowOneQZ"] = str(int(q.refs_zero_rows_left)), str(int(q.refs_one_row_left))
    m["pxRowZeroMax"] = str(int(cov.refs_zero_rows_left.max()))
    m["pxNGenRefLoss"] = str(int((cov.refs_zero_rows_left > 0).sum()))

    # Fix 3: empirical mixed-direction injection
    inj = pd.read_csv(RV / "extra_injection_modes.csv")
    mix = inj[inj["mode"] == "emp_mixed"]
    m["pxMixMin"], m["pxMixMax"] = sg(mix.delta_mc_median.min()), sg(mix.delta_mc_median.max())

    # Fix 7: keep-one variants
    rv = pd.read_csv(RV / "extra_rowdrop_variants.csv")
    k = rv[rv.set == "qwen3_30b_zero_shot"].set_index("variant")
    for v, name in (("keep_low", "KeepLow"), ("keep_high", "KeepHigh")):
        m[f"px{name}QZ"] = r3(k.loc[v, "mc"])
        m[f"pxD{name}QZ"] = sg(k.loc[v, "delta"])
        m[f"pxD{name}CIQZ"] = ci(k.loc[v, "delta_lo"], k.loc[v, "delta_hi"])
        m[f"pxN{name}Excl"] = str(int(rv[rv.variant == v].delta_excl0.astype(bool).sum()))

    # Fix 6: two-level CIs on headline contrasts
    sd = pd.read_csv(RV / "extra_headline_deltas_suite.csv")
    m["pxNTwoSurvive"], m["pxNTwoTot"] = str(int(sd.twolevel_excl0.sum())), str(len(sd))
    m["pxNLofoSameSign"] = str(int(sd.lofo_same_sign_all.sum()))
    row = sd[sd.dataset == "MOCHA"].iloc[0]
    m["pxTwoRowQZ"] = ci(row.twolevel_lo, row.twolevel_hi)
    rose = sd[sd.dataset == "RoSE"].set_index("set")
    m["pxTwoRoseQZ"] = ci(rose.loc["qwen3_30b_zero_shot", "twolevel_lo"], rose.loc["qwen3_30b_zero_shot", "twolevel_hi"])
    surv = sd[sd.twolevel_excl0.astype(bool)]
    assert len(surv) == 1, "text assumes exactly one surviving contrast"
    m["pxTwoSurvLabel"] = LABEL[surv.iloc[0].set]
    m["pxTwoSurvDelta"] = sg(surv.iloc[0].delta)
    m["pxTwoSurvCI"] = ci(surv.iloc[0].twolevel_lo, surv.iloc[0].twolevel_hi)

    # Our own GPU runs (A100 judge suite), from the run log
    g = pd.read_csv(ROOT / "results" / "revised_x" / "x7_judges" / "gpu_run_metadata.csv")
    a = g[g.gpu_name.str.contains("A100")]
    m["pxAgpuRuns"], m["pxAgpuMin"] = str(len(a)), f"{a.elapsed_sec.sum() / 60:.0f}"
    m["pxAgpuName"] = a.gpu_name.iloc[0].replace("NVIDIA ", "")

    # Collision range across the six MOCHA generators (motivation)
    t1c = pd.read_csv(RV / "rev1_unified_table1.csv")
    m["pxCollMin"], m["pxCollMax"] = pct(t1c.coll_rate.min()), pct(t1c.coll_rate.max())

    src = "% GENERATED by scripts/make_paper_correctness_assets.py from results/revision/extra_*.csv -- do not edit."
    (DATA / "rev_extra_numbers.tex").write_text(
        src + "\n" + "\n".join(f"\\providecommand{{\\{k}}}{{{v}}}" for k, v in m.items()) + "\n", encoding="utf-8"
    )

    # Table K: headline contrasts under metric-suite uncertainty
    lines = [
        src,
        r"\begin{table}[t]",
        r"\centering",
        r"\footnotesize",
        r"\setlength{\tabcolsep}{2.5pt}",
        r"\begin{tabular}{@{}llccc@{}}",
        r"\toprule",
        r"Data & Contrast & $\Delta$ & \shortstack{Two-level\\95\% CI} & \shortstack{LOFO\\range} \\",
        r"\midrule",
    ]
    for _, r in sd.iterrows():
        con = r"row-drop $-$ all" if r.contrast == "rowdrop_minus_all" else r"strat. $-$ pooled"
        star = "$^*$" if bool(r.twolevel_excl0) else ""
        lines.append(
            f"{r.dataset} {LABEL[r.set]} & {con} & {sg(r.delta)}{star} & {ci(r.twolevel_lo, r.twolevel_hi)} & {ci(r.lofo_min, r.lofo_max)} \\\\"
        )
    lines += [
        r"\bottomrule",
        r"\end{tabular}",
        r"\caption{Headline contrasts when the metric suite is also uncertain. The two-level bootstrap ($B=1{,}000$, seed 202612143) resamples references and metric families (MOCHA also human source units; RoSE keeps the released per-configuration $\rhum$ fixed). LOFO range: contrast after leaving out each metric family. $^*$: two-level CI excludes 0. Fixed-suite CIs are in Tables~\ref{tab:collision-audit} and~\ref{tab:aggregation}.}",
        r"\label{tab:app-twolevel-deltas}",
        r"\end{table}",
    ]
    (TABLES / "tabK-twolevel-deltas.tex").write_text("\n".join(lines) + "\n", encoding="utf-8")

    # Table L: keep-one variants
    lines = [
        src,
        r"\begin{table}[t]",
        r"\centering",
        r"\footnotesize",
        r"\setlength{\tabcolsep}{2pt}",
        r"\begin{tabular}{@{}lccc@{}}",
        r"\toprule",
        r"Generator & \shortstack{Row-drop\\$\Delta$ [95\% CI]} & \shortstack{Keep lowest\\$\Delta$ [95\% CI]} & \shortstack{Keep highest\\$\Delta$ [95\% CI]} \\",
        r"\midrule",
    ]
    rv = rv.set_index(["set", "variant"])
    for st, lab in ORDER:
        cells = []
        for v in ("rowdrop", "keep_low", "keep_high"):
            r = rv.loc[(st, v)]
            star = "$^*$" if bool(r.delta_excl0) else ""
            cells.append(f"{sg(r.delta)}{star} {{\\scriptsize {ci(r.delta_lo, r.delta_hi)}}}")
        lines.append(f"{lab} & " + " & ".join(cells) + r" \\")
    lines += [
        r"\bottomrule",
        r"\end{tabular}",
        r"\caption{Which label the shared text keeps changes the row-drop result (MOCHA, unified paired bootstrap as in Table~\ref{tab:collision-audit}, $B=1{,}000$, seed 20261205). Row-drop removes every member of each collision group; keep lowest (highest) keeps one row per group, labelled with the group's lowest (highest) requested level. $\Delta$ = variant $-$ $\MCall$; $^*$: 95\% CI excludes 0.}",
        r"\label{tab:app-keepone}",
        r"\end{table}",
    ]
    (TABLES / "tabL-keepone.tex").write_text("\n".join(lines) + "\n", encoding="utf-8")

    print("\n".join(f"{k} = {v}" for k, v in m.items()))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
