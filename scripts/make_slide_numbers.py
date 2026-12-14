"""Generate slides/generated/rev_numbers.tex: every number on the Dec 16 seminar slides, from saved result files.

Also writes the plot data the slide charts read: slides/generated/{mc_scatter_qz,coll_pairs,ppi_mocha,ppi_sea}.dat.

Run: python -I scripts/make_slide_numbers.py   (pandas only; reads results/, writes slides/generated/)
Re-run after results change. Do not edit the output by hand (AGENTS.md: no hand-typed numbers).
"""
from __future__ import annotations

import json
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
R = ROOT / "results"
OUT = ROOT / "slides" / "generated" / "rev_numbers.tex"

GEN = {  # set stem -> macro suffix and display name
    "qwen3_30b_zero_shot": ("QZ", "Qwen3-30B zs"),
    "qwen3_30b_few_shot": ("QF", "Qwen3-30B fs"),
    "llama70b_few_shot": ("LF", "Llama 3.3 fs"),
    "llama70b_zero_shot": ("LZ", "Llama 3.3 zs"),
    "llama4scout_few_shot": ("SF", "Scout fs"),
    "llama4scout_zero_shot": ("SZ", "Scout zs"),
}


def f3(x: float) -> str:
    s = str(Decimal(str(x)).quantize(Decimal("0.001"), rounding=ROUND_HALF_UP))
    return s.replace("-", "$-$") if s.startswith("-") else s


def sg(x: float) -> str:  # signed
    return ("$+$" if x >= 0 else "") + f3(x)


def pct(x: float, nd: int = 1) -> str:
    q = Decimal("1") if nd == 0 else Decimal("0." + "0" * (nd - 1) + "1")
    return str(Decimal(str(100 * x)).quantize(q, rounding=ROUND_HALF_UP))


def _long_rate(bins: pd.DataFrame) -> float:
    """Mean over generators of the 11+ word collision rate (11-20 and 21+ bins pooled by count)."""
    b = bins[bins.word_bin.isin(["11-20", "21+"])].copy()
    b["hits"] = b.exact_coll_rate * b.n_refs
    g = b.groupby("set")[["hits", "n_refs"]].sum()
    return float((g.hits / g.n_refs).mean())


def p3(x: float) -> str:  # plain number for pgfplots coordinates (no $-$)
    return str(Decimal(str(x)).quantize(Decimal("0.001"), rounding=ROUND_HALF_UP))


def _spearman(a: pd.Series, b: pd.Series) -> float:
    return float(a.rank().corr(b.rank()))


def plot_data(m: dict[str, str], t1: pd.DataFrame) -> None:
    """Plot-ready macros (plain numbers) and .dat files for the slide charts."""
    GD = OUT.parent
    # Row-drop delta with 95% CI, as plain numbers (forest plot)
    for st, (k, _) in GEN.items():
        r = t1.loc[st]
        m[f"PDRow{k}"], m[f"PDRowLo{k}"], m[f"PDRowHi{k}"] = p3(r.delta_rowdrop), p3(r.delta_rowdrop_lo), p3(r.delta_rowdrop_hi)

    # MC scatter: one point per metric configuration (MOCHA, Qwen3-30B zero-shot)
    rs = pd.read_csv(R / "e1" / "rsyn.csv")
    rh = pd.read_csv(R / "e1" / "rhum.csv")
    d = rs[rs.set == "qwen3_30b_zero_shot"].merge(rh[["key", "r_hum_ours"]], on="key", validate="one_to_one")
    assert len(d) == 28 and d.family.nunique() == 7, (len(d), d.family.nunique())
    mc = _spearman(d.r_syn_all, d.r_hum_ours)
    assert abs(mc - t1.loc["qwen3_30b_zero_shot", "mc_all"]) < 5e-4, mc
    d[["family", "r_syn_all", "r_hum_ours"]].rename(columns={"r_syn_all": "rsyn", "r_hum_ours": "rhum"}).to_csv(
        GD / "mc_scatter_qz.dat", sep=" ", index=False, float_format="%.4f")
    m["ScatterK"], m["ScatterFam"] = str(len(d)), str(d.family.nunique())

    # Level-pair collision heat map (references with an identical pair, summed over the 6 MOCHA generators)
    cp = pd.read_csv(R / "e1" / "collision_pairs.csv")
    assert cp.set.nunique() == 6
    cp[["i", "j"]] = cp.pair.str.split("=", expand=True).astype(int)
    tot = cp.groupby(["i", "j"]).refs.sum()
    rows = [(i, j, int(tot.get((i, j), 0))) for i in range(6) for j in range(i + 1, 6)]  # all 15 level pairs
    pd.DataFrame(rows, columns=["i", "j", "refs"]).to_csv(GD / "coll_pairs.dat", sep=" ", index=False)
    top = tot.idxmax()
    m["TopPair"] = f"L{top[0]} = L{top[1]}"
    m["TopPairRefs"] = f"{int(tot.max()):,}"
    m["TopPairShare"] = pct(tot.max() / tot.sum(), 0)
    adj = sum(v for (i, j), v in tot.items() if j == i + 1)
    m["AdjPairShare"] = pct(adj / tot.sum(), 0)
    per_gen_top = cp.loc[cp.groupby("set").refs.idxmax()]
    m["NTopPairGens"] = str(int((per_gen_top.pair == f"{top[0]}={top[1]}").sum()))
    m["HeatMax"] = str(int(tot.max()))

    # PPI++ RMSE curves: strong proxy (MOCHA, BLEURT) vs weak proxy (SEAHORSE VI, Llama-3.1-8B judge)
    ppi = pd.read_csv(R / "phase2" / "ppi_unified_all.csv")
    for bench, proxy, tag in (("MOCHA", "BLEURT-large", "Mocha"), ("SEAHORSE VI", "Llama-3.1-8B", "Sea")):
        x = ppi[(ppi.benchmark == bench) & (ppi.proxy == proxy)]
        assert len(x) == 16 and set(x.n) == {20, 50, 100, 200}
        rm = x.pivot(index="n", columns="method", values="rmse_mean")
        rm[["human_only", "ppipp", "proxy_only"]].to_csv(GD / f"ppi_{tag.lower()}.dat", sep=" ", float_format="%.5f")
        m[f"PpiRho{tag}"] = f3(x.proxy_rho.iloc[0])


def main() -> int:

    m: dict[str, str] = {}

    # Table 1 (unified bootstrap, MOCHA)
    t1 = pd.read_csv(R / "revision" / "rev1_unified_table1.csv").set_index("set")
    for st, (k, _) in GEN.items():
        r = t1.loc[st]
        m[f"Coll{k}"] = pct(r.coll_rate)
        m[f"All{k}"] = f3(r.mc_all)
        m[f"Row{k}"] = f3(r.mc_rowdrop)
        m[f"Filt{k}"] = f3(r.mc_filt)
        m[f"DRow{k}"] = sg(r.delta_rowdrop)
        m[f"DRowCI{k}"] = f"[{f3(r.delta_rowdrop_lo)}, {f3(r.delta_rowdrop_hi)}]"
        m[f"DRowStar{k}"] = "$^{*}$" if r.delta_rowdrop_excl0 else ""
    m["NRowExcl"] = str(int(t1["delta_rowdrop_excl0"].sum()))
    m["CollMin"], m["CollMax"] = pct(t1.coll_rate.min()), pct(t1.coll_rate.max())

    # Row-drop variants (keep one row per collision group)
    rv = pd.read_csv(R / "revision" / "extra_rowdrop_variants.csv")
    q = rv[rv.set == "qwen3_30b_zero_shot"].set_index("variant")
    for v, k in (("keep_low", "KeepLow"), ("keep_high", "KeepHigh")):
        m[f"{k}QZ"] = f3(q.loc[v, "mc"])
        m[f"D{k}QZ"] = sg(q.loc[v, "delta"])
        m[f"D{k}CIQZ"] = f"[{f3(q.loc[v, 'delta_lo'])}, {f3(q.loc[v, 'delta_hi'])}]"
    m["NKeepLowExcl"] = str(int(rv[rv.variant == "keep_low"].delta_excl0.sum()))
    m["NKeepHighExcl"] = str(int(rv[rv.variant == "keep_high"].delta_excl0.sum()))

    # Length vs collisions
    ex = json.loads((R / "revision" / "extra_summary.json").read_text(encoding="utf-8"))["length"]
    m["RhoAll"], m["RhoQA"], m["PQA"] = f3(ex["rho_all48"]), f3(ex["rho_qa42"]), f"{ex['p_qa42']:.2f}"
    m["RtwoGen"], m["RtwoLen"] = pct(ex["r2_qa_generator"], 0), pct(ex["r2_qa_length_group"], 0)
    m["NLenQA"] = str(ex["n_distinct_lengths_qa"])
    bins = pd.read_csv(R / "revision" / "rev3_mocha_length_bins.csv")
    bm = bins.groupby("word_bin")["exact_coll_rate"].mean()
    m["BinShort"], m["BinLong"] = pct(bm["1-3"]), pct(_long_rate(bins))
    qz_bins = bins[bins.set == "qwen3_30b_zero_shot"].set_index("word_bin")
    lf_bins = bins[bins.set == "llama70b_few_shot"].set_index("word_bin")
    m["ShortQZ"], m["ShortLF"] = pct(qz_bins.loc["1-3", "exact_coll_rate"]), pct(lf_bins.loc["1-3", "exact_coll_rate"])

    # Other benchmarks
    cz = pd.read_csv(R / "e3" / "cross_dataset_tier1.csv")
    cz = cz[cz.dataset.str.startswith("CUS-QA")]
    m["CzCollMin"], m["CzCollMax"] = pct(cz.coll_rate.min()), pct(cz.coll_rate.max())
    m["CzMCMin"], m["CzMCMax"] = f3(cz.mc_all.min()), f3(cz.mc_all.max())
    m["CzDMax"] = f3((cz.mc_filt - cz.mc_all).abs().max())
    f48 = pd.read_csv(R / "revision" / "rev3_length_vs_collisions_48files.csv")
    cq = f48[f48.dataset == "CUS-QA"]
    m["CusCollMin"], m["CusCollMax"] = pct(cq.exact_coll_rate.min()), pct(cq.exact_coll_rate.max())
    ro = f48[f48.dataset == "RoSE"]
    m["RoseCollMax"] = pct(ro.exact_coll_rate.max())
    m["RoseWords"] = f"{ro.mean_ref_words.mean():.0f}"
    m["MochaWords"] = f"{f48[f48.dataset == 'MOCHA'].mean_ref_words.mean():.1f}"

    # Injection (designed, p = 0.6) and empirical patterns
    x1 = pd.read_csv(R / "revised_x" / "x1_noise_injection_r200.csv")
    x1 = x1[(x1.subset == "clean") & (x1.noise_rate.round(2) == 0.6)]
    fw = x1[x1.mechanism == "adjacent_collapse"]
    rvx = x1[x1.mechanism == "adjacent_collapse_rev"]
    m["NFwdUp"] = str(int((fw.delta_mc_p025 > 0).sum()))
    m["FwdMax"], m["RevMin"], m["RevMax"] = sg(fw.delta_mc_median.max()), sg(rvx.delta_mc_median.min()), sg(rvx.delta_mc_median.max())
    m["NRevDown"] = str(int((rvx.delta_mc_p975 < 0).sum()))
    inj = pd.read_csv(R / "revision" / "extra_injection_modes.csv")
    ef, em = inj[inj["mode"] == "emp_forward"], inj[inj["mode"] == "emp_mixed"]
    m["NEmpFwdUp"] = str(int((ef.delta_mc_p025 > 0).sum()))
    m["MixMax"], m["MixMin"] = sg(em.delta_mc_median.max()), sg(em.delta_mc_median.min())
    m["EmpQZ"] = sg(ef[ef.set == "qwen3_30b_zero_shot"].delta_mc_median.iloc[0])

    # Aggregation (RoSE) and suite sensitivity
    ag = pd.read_csv(R / "revised_x" / "x4_x11_ablation_and_rose_cis.csv")
    ag = ag[(ag.dataset == "RoSE") & (ag.boot_mode == "paired_syn_and_hum")].copy()
    ag["stem"] = ag["set"].str.replace("dataset_rose_cnndm_test_", "", regex=False)
    ag = ag.set_index("stem")
    for st, (k, _) in GEN.items():
        r = ag.loc[st]
        m[f"RoseP{k}"], m[f"RoseS{k}"] = f3(r.mc_all), f3(r.strat_mc)
        excl = r.delta_strat_lo > 0 or r.delta_strat_hi < 0
        m[f"RoseD{k}"] = sg(r.strat_mc - r.mc_all) + ("$^{*}$" if excl else "")
    m["RoseNDown"] = str(int((ag.strat_mc < ag.mc_all).sum()))
    lo = pd.read_csv(R / "revision" / "rev2_lofo_suite.csv")
    lm = lo[(lo.dataset == "MOCHA") & (lo.estimator == "pooled")]
    m["LofoMax"] = f3(lm.lofo_width.max())
    tw = pd.read_csv(R / "revision" / "rev2_twolevel_bootstrap.csv")
    m["TwoWMin"], m["TwoWMax"] = f"{tw.twolevel_width.min():.2f}", f"{tw.twolevel_width.max():.2f}"
    m["FixWMin"] = f"{(t1.mc_all_hi - t1.mc_all_lo).min():.2f}"
    m["FixWMax"] = f"{(t1.mc_all_hi - t1.mc_all_lo).max():.2f}"
    sd = pd.read_csv(R / "revision" / "extra_headline_deltas_suite.csv")
    m["NSuiteSurvive"] = str(int(sd.twolevel_excl0.sum()))
    m["NSuiteTot"] = str(len(sd))
    qzs = sd[(sd.dataset == "MOCHA")].iloc[0]
    m["SuiteRowQZ"] = "excludes 0" if qzs.twolevel_excl0 else "includes 0"
    rqz = sd[(sd.dataset == "RoSE") & (sd.set == "qwen3_30b_zero_shot")].iloc[0]
    m["SuiteRoseQZ"] = "excludes 0" if rqz.twolevel_excl0 else "includes 0"

    # Calibration (PPI++-style)
    p = pd.read_csv(R / "phase2" / "ppi_unified_all.csv")
    hum = p[p.method == "human_only"].set_index(["benchmark", "proxy", "n"]).rmse_mean
    pt = p[p.method == "ppipp"].set_index(["benchmark", "proxy", "n"])
    red = 1 - pt.rmse_mean / hum
    mo = red[red.index.get_level_values(0) == "MOCHA"]
    nm = red[red.index.get_level_values(0) != "MOCHA"]
    m["PpiMochaMin"], m["PpiMochaMax"] = pct(mo.min()), pct(mo.max())
    m["PpiSumMax"] = pct(nm.max())
    m["PpiCovMin"], m["PpiCovMax"] = pct(pt.ci95_coverage.min()), pct(pt.ci95_coverage.max())
    m["PpiCovBelow"], m["PpiCells"] = str(int((pt.ci95_coverage < 0.95).sum())), str(len(pt))
    x8 = pd.read_csv(R / "revised_x" / "x8_table17_api_ppi.csv")
    x8m = x8[(x8.benchmark == "mocha") & (x8.n == 100)]
    m["PpiJudgeMin"], m["PpiJudgeMax"] = f"{x8m.rmse_red_pct.min():.1f}", f"{x8m.rmse_red_pct.max():.1f}"

    # Vietnamese preprocessing (SEAHORSE VI) and public-benchmark collision audit
    vi = pd.read_csv(R / "e5" / "seahorse_vi_rouge.csv").set_index("rouge_type").loc["rouge1"]
    m["ViAscii"], m["ViAccent"] = f3(vi.mean_ascii), f3(vi.mean_vi)
    m["ViInfl"] = sg(vi.mean_ascii - vi.mean_vi)
    m["ViRhoAscii"], m["ViRhoAccent"] = f3(vi.r_hum_ascii), f3(vi.r_hum_vi)
    pb = pd.read_csv(R / "e6" / "public_benchmark_audit.csv")
    dhp, dual = pb[pb.benchmark == "DHP"], pb[pb.benchmark == "Dual-Perspective"]
    m["DhpCollMax"], m["DualCollMax"] = pct(dhp.coll_rate.max(), 0), pct(dual.coll_rate.max(), 0)
    m["DhpSplits"], m["DualSplits"] = str(len(dhp)), str(len(dual))

    # Our own GPU runs (A100 judge suite), from the run log
    g = pd.read_csv(R / "revised_x" / "x7_judges" / "gpu_run_metadata.csv")
    a = g[g.gpu_name.str.contains("A100")]
    m["AgpuRuns"], m["AgpuModels"] = str(len(a)), str(a.tag.nunique())
    m["AgpuMin"] = f"{a.elapsed_sec.sum() / 60:.0f}"

    plot_data(m, t1)

    lines = ["% GENERATED by scripts/make_slide_numbers.py from results/ -- do not edit by hand."]
    for k, v in m.items():
        lines.append(f"\\newcommand{{\\N{k}}}{{{v}}}")
    OUT.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
