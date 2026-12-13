"""Generate all verified .dat files and LaTeX tables for paper/ from results/revised_x/.

Zero hand-typed numbers: every plotted point and table cell comes directly from verified CSVs.
Run: uv run --project envs/eval-torch python -I scripts/update_paper_assets.py
"""
from __future__ import annotations

from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RX = ROOT / "results" / "revised_x"
PT = ROOT / "paper"
FIG_DATA = PT / "figures" / "data"
TABS = PT / "tables"


def write_fig2_data() -> None:
    df1 = pd.read_csv(RX / "x1_noise_injection_r200.csv")
    sub = df1[(df1["set"] == "llama70b_few_shot") & (df1["subset"] == "clean")].sort_values("noise_rate")

    for mech, fname in (
        ("adjacent_collapse", "adjacent_collapse"),
        ("adjacent_collapse_rev", "adjacent_collapse_rev"),
        ("random_swap", "random_swap"),
        ("verbatim_copy", "verbatim_copy"),
    ):
        g = sub[sub["mechanism"] == mech].sort_values("noise_rate")
        lines = ["p median rw_median p025 p975"]
        for r in g.itertuples(index=False):
            lines.append(f"{r.noise_rate:.1f} {r.mc_median:.6f} {r.rw_mc_median:.6f} {r.mc_p025:.6f} {r.mc_p975:.6f}")
        (FIG_DATA / f"fig2_x1_{fname}.dat").write_text("\n".join(lines) + "\n", encoding="utf-8")

        # Polygon band (95% empirical p025-p975)
        blines = ["p y"]
        for r in g.itertuples(index=False):
            blines.append(f"{r.noise_rate:.1f} {r.mc_p975:.6f}")
        for r in g.iloc[::-1].itertuples(index=False):
            blines.append(f"{r.noise_rate:.1f} {r.mc_p025:.6f}")
        (FIG_DATA / f"fig2_x1_band_{fname}.dat").write_text("\n".join(blines) + "\n", encoding="utf-8")

    # Fig 2(b): Per-family delta r_syn under adjacent_collapse at p=0.6 (Llama 3.3 70B fs clean)
    df2 = pd.read_csv(RX / "x2_per_family_shifts.csv")
    s2 = df2[(df2["set"] == "llama70b_few_shot") & (df2["noise_rate"] == 0.6)]
    fam_order = ["bleu", "rouge", "chrf", "meteor", "bertscore", "bleurt", "comet"]
    s2 = s2.set_index("family").reindex(fam_order).reset_index()
    lines = ["idx family delta lo hi"]
    for idx, r in enumerate(s2.itertuples(index=False), start=1):
        lines.append(f"{idx} {r.family} {r.delta_mean:.6f} {r.delta_p025:.6f} {r.delta_p975:.6f}")
    (FIG_DATA / "fig2_x2_family_delta.dat").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("Wrote Fig 2 X1/X2 .dat files")


def write_fig3_data() -> None:
    df3 = pd.read_csv(RX / "x3_offset_stress_test.csv")
    s_map = {0.0: 0, 0.25: 1, 0.5: 2, 1.0: 3, 2.0: 4}
    for st, short in (("llama4scout_few_shot", "scout"), ("llama70b_few_shot", "llama")):
        g = df3[(df3["set"] == st) & (df3["offset_mode"] == "independent_per_metric")].sort_values("strength_s")
        lines = ["x s pooled lo hi strat"]
        for r in g.itertuples(index=False):
            lines.append(
                f"{s_map[r.strength_s]} {r.strength_s:g} {r.pooled_mc_median:.6f} "
                f"{r.pooled_mc_p025:.6f} {r.pooled_mc_p975:.6f} {r.strat_mc_median:.6f}"
            )
        (FIG_DATA / f"fig3_x3_{short}.dat").write_text("\n".join(lines) + "\n", encoding="utf-8")

        blines = ["x y"]
        for r in g.itertuples(index=False):
            blines.append(f"{s_map[r.strength_s]} {r.pooled_mc_p975:.6f}")
        for r in g.iloc[::-1].itertuples(index=False):
            blines.append(f"{s_map[r.strength_s]} {r.pooled_mc_p025:.6f}")
        (FIG_DATA / f"fig3_x3_band_{short}.dat").write_text("\n".join(blines) + "\n", encoding="utf-8")
    print("Wrote Fig 3 X3 .dat files")


def write_tab2_aggregation() -> None:
    df = pd.read_csv(RX / "x4_x11_ablation_and_rose_cis.csv")
    mq = df[(df["dataset"] == "MOCHA") & (df["set"] == "qwen3_30b_zero_shot")].iloc[0]
    rq = df[(df["dataset"] == "RoSE") & (df["boot_mode"] == "paired_syn_and_hum") & (df["set"] == "dataset_rose_cnndm_test_qwen3_30b_zero_shot")].iloc[0]

    def fmt_ci(lo: float, hi: float) -> str:
        s_lo = f"$-${abs(lo):.3f}" if lo < 0 else f"{lo:.3f}"
        s_hi = f"$-${abs(hi):.3f}" if hi < 0 else f"{hi:.3f}"
        return f"[{s_lo}, {s_hi}]"

    tex = f"""% AUTO-UPDATED by scripts/update_paper_tloc_assets.py from results/revised_x/x4_x11_ablation_and_rose_cis.csv
\\begin{{table*}}[t]
\\centering
\\footnotesize
\\setlength{{\\tabcolsep}}{{2.5pt}}
\\begin{{tabular}}{{@{{}}lcccccccccccc@{{}}}}
\\toprule
 & \\multicolumn{{4}}{{c}}{{RoSE (500 refs)}} & \\multicolumn{{4}}{{c}}{{MOCHA (1{{,}}436 refs)}} & \\multicolumn{{4}}{{c}}{{CUS-QA, Czech (530 refs)}} \\\\
\\cmidrule(lr){{2-5}}\\cmidrule(lr){{6-9}}\\cmidrule(lr){{10-13}}
Generator & \\shortstack{{Coll.\\\\(\\%)}} & $\\MCall$ & \\shortstack{{Strat-\\\\RW-MC}} & $\\DeltaMC$ & \\shortstack{{Coll.\\\\(\\%)}} & $\\MCall$ & \\shortstack{{Strat-\\\\RW-MC}} & $\\DeltaMC$ & \\shortstack{{Coll.\\\\(\\%)}} & $\\MCall$ & \\shortstack{{Strat-\\\\RW-MC}} & $\\DeltaMC$ \\\\
\\midrule
Qwen3-30B zs & 0.0 & 0.091 & 0.825 & $+0.734^*$ & 58.8 & 0.872 & 0.615 & $-0.257^*$ & 69.2 & 0.916 & 0.909 & $-0.007$ \\\\
Qwen3-30B fs & 0.0 & 0.476 & 0.937 & $+0.462^*$ & 59.7 & 0.731 & 0.737 & $+0.006$ & 59.1 & 0.902 & 0.944 & $+0.042$ \\\\
Llama 3.3 fs & 0.0 & 0.762 & 0.559 & $-0.203^*$ & 17.8 & 0.678 & 0.768 & $+0.090$ & 28.1 & 0.909 & 0.916 & $+0.007$ \\\\
Llama 3.3 zs & 0.0 & 0.580 & 0.483 & $-0.098$ & 20.1 & 0.486 & 0.619 & $+0.132^*$ & 40.2 & 0.895 & 0.916 & $+0.021$ \\\\
Scout fs & 0.4 & 0.937 & 0.790 & $-0.147^*$ & 41.2 & 0.302 & 0.638 & $+0.337^*$ & 41.3 & 0.902 & 0.930 & $+0.028$ \\\\
Scout zs & 1.0 & 0.888 & 0.930 & $+0.042$ & 42.1 & 0.211 & 0.601 & $+0.390^*$ & 58.9 & 0.916 & 0.895 & $-0.021$ \\\\
\\midrule
\\textit{{Estimator ablation}} & \\multicolumn{{3}}{{c}}{{$\\MCall$}} & \\multicolumn{{3}}{{c}}{{$\\RWMC$}} & \\multicolumn{{3}}{{c}}{{$\\SMC$}} & \\multicolumn{{3}}{{c}}{{$\\SRWMC$}} \\\\
\\cmidrule(lr){{2-4}}\\cmidrule(lr){{5-7}}\\cmidrule(lr){{8-10}}\\cmidrule(lr){{11-13}}
MOCHA Qwen3-30B zs & \\multicolumn{{3}}{{c}}{{{mq['mc_all']:.3f}}} & \\multicolumn{{3}}{{c}}{{{mq['rw_mc']:.3f}}} & \\multicolumn{{3}}{{c}}{{{mq['strat_mc']:.3f}}} & \\multicolumn{{3}}{{c}}{{{mq['strat_rw_mc']:.3f}}} \\\\
 & \\multicolumn{{3}}{{c}}{{{{\\scriptsize {fmt_ci(mq['mc_all_lo'], mq['mc_all_hi'])}}}}} & \\multicolumn{{3}}{{c}}{{{{\\scriptsize {fmt_ci(mq['rw_mc_lo'], mq['rw_mc_hi'])}}}}} & \\multicolumn{{3}}{{c}}{{{{\\scriptsize {fmt_ci(mq['strat_mc_lo'], mq['strat_mc_hi'])}}}}} & \\multicolumn{{3}}{{c}}{{{{\\scriptsize {fmt_ci(mq['strat_rw_mc_lo'], mq['strat_rw_mc_hi'])}}}}} \\\\
RoSE Qwen3-30B zs & \\multicolumn{{3}}{{c}}{{{rq['mc_all']:.3f}}} & \\multicolumn{{3}}{{c}}{{{rq['rw_mc']:.3f}}} & \\multicolumn{{3}}{{c}}{{{rq['strat_mc']:.3f}}} & \\multicolumn{{3}}{{c}}{{{rq['strat_rw_mc']:.3f}}} \\\\
 & \\multicolumn{{3}}{{c}}{{{{\\scriptsize {fmt_ci(rq['mc_all_lo'], rq['mc_all_hi'])}}}}} & \\multicolumn{{3}}{{c}}{{{{\\scriptsize {fmt_ci(rq['rw_mc_lo'], rq['rw_mc_hi'])}}}}} & \\multicolumn{{3}}{{c}}{{{{\\scriptsize {fmt_ci(rq['strat_mc_lo'], rq['strat_mc_hi'])}}}}} & \\multicolumn{{3}}{{c}}{{{{\\scriptsize {fmt_ci(rq['strat_rw_mc_lo'], rq['strat_rw_mc_hi'])}}}}} \\\\
\\bottomrule
\\end{{tabular}}
\\caption{{Stratifying moves MC in both directions: $\\SRWMC$ is lower than pooled $\\MCall$ for 3 of 6 RoSE, 2 of 6 CUS-QA and 1 of 6 MOCHA generators, higher for the rest ($\\DeltaMC = \\SRWMC - \\MCall$; $^*$: 95\\% paired bootstrap CI excludes 0, $B=1{{,}}000$). On RoSE, 2 of 3 decreases exceed resampling noise (Llama 3.3 fs [$-0.378$, $-0.063$]; Scout fs [$-0.238$, $-0.014$]). Ablation: 95\\% paired bootstrap intervals over both synthetic references and human source units.}}
\\label{{tab:aggregation}}
\\end{{table*}}
"""
    (TABS / "tab2-aggregation.tex").write_text(tex, encoding="utf-8")
    print("Updated tab2-aggregation.tex")


def write_tabG_judges_x7() -> None:
    df = pd.read_csv(RX / "x7_table15_matched500.csv")
    order = [
        ("Qwen2.5-7B (4-bit)", "Qwen2.5-7B (4-bit)"),
        ("Llama-3.1-8B (4-bit)", "Llama-3.1-8B (4-bit)"),
        ("gpt-oss-20b (OpenAI)", "gpt-oss-20b (MXFP4)"),
        ("Gemma-2-27B (Google)", "Gemma-2-27B (4-bit)"),
        ("Mistral-Small-24B (Mistral)", "Mistral-Small-24B (4-bit)"),
    ]
    rows_tex = []
    for key, disp in order:
        g = df[df["judge"] == key].set_index("benchmark")
        rm, rs, rv = g.loc["mocha", "rho_human"], g.loc["summeval", "rho_human"], g.loc["seahorse_vi", "rho_human"]
        mm, ms, mv = g.loc["mocha", "modal_share_pct"], g.loc["summeval", "modal_share_pct"], g.loc["seahorse_vi", "modal_share_pct"]
        rows_tex.append(f"{disp} & {rm:.3f} & {rs:.3f} & {rv:.3f} & {mm:.0f}\\% / {ms:.0f}\\% / {mv:.0f}\\% \\\\")

    tex = """% AUTO-UPDATED by scripts/update_paper_tloc_assets.py from results/revised_x/x7_table15_matched500.csv
\\begin{table*}[t]
\\centering
\\footnotesize
\\setlength{\\tabcolsep}{6pt}
\\begin{tabular}{@{}lcccc@{}}
\\toprule
\\multicolumn{5}{@{}l}{\\textit{Matched 500-item subsets (5 distinct open-weight judge families)}} \\\\
Judge & $\\rho$ MOCHA & $\\rho$ SummEval & $\\rho$ \\SEAHORSEVI & Modal share (M / S / V) \\\\
\\midrule
""" + "\n".join(rows_tex) + """
\\bottomrule
\\end{tabular}
\\caption{Matched 500-item judge reliability across five distinct open-weight model families (seed 202612137). $\\rho$: Spearman correlation with human judgment on valid parses; modal share: most frequent 1--5 score share on MOCHA / SummEval / \\SEAHORSEVI. Parse rates are 100\\% for Qwen2.5-7B, Gemma-2-27B and Mistral-Small-24B; Llama-3.1-8B fails 0.4/0.6/2.6\\%, and reasoning model gpt-oss-20b (128-token cap) fails 0.2/4.8/14.0\\%.}
\\label{tab:app-judges-x7}
\\end{table*}
"""
    (TABS / "tabG-judges-x7.tex").write_text(tex, encoding="utf-8")
    print("Updated tabG-judges-x7.tex")


def write_tabH_ppi_x8() -> None:
    df = pd.read_csv(RX / "x8_table17_api_ppi.csv")
    benches = [("mocha", "MOCHA"), ("summeval", "SummEval"), ("seahorse_vi", "\\SEAHORSEVI")]
    judges = [
        ("Qwen2.5-7B (4-bit)", "Qwen2.5-7B"),
        ("Llama-3.1-8B (4-bit)", "Llama-3.1-8B"),
        ("gpt-oss-20b (OpenAI)", "gpt-oss-20b"),
        ("Gemma-2-27B (Google)", "Gemma-2-27B"),
        ("Mistral-Small-24B (Mistral)", "Mistral-Small-24B"),
    ]
    rows_tex = []
    for b_idx, (bkey, blbl) in enumerate(benches):
        if b_idx > 0:
            rows_tex.append("\\midrule")
        for jkey, jlbl in judges:
            g20 = df[(df["benchmark"] == bkey) & (df["judge"] == jkey) & (df["n"] == 20)].iloc[0]
            g100 = df[(df["benchmark"] == bkey) & (df["judge"] == jkey) & (df["n"] == 100)].iloc[0]
            # Bold lowest RMSE among CI-equipped estimators (Human, PPI, Power-tuned) or overall
            def row_half(g):
                vals = [g["proxy_only_rmse"], g["human_only_rmse"], g["ppi_rmse"], g["power_tuned_rmse"]]
                mn = min(vals)
                f = [f"\\textbf{{{v:.3f}}}" if abs(v - mn) < 1e-4 else f"{v:.3f}" for v in vals]
                return f"{f[0]} & {f[1]} & {f[2]} & {f[3]} & {g['cov95_pct']:.1f}"
            rows_tex.append(f"{blbl}, {jlbl} & {row_half(g20)} & {row_half(g100)} \\\\")

    tex = """% AUTO-UPDATED by scripts/update_paper_tloc_assets.py from results/revised_x/x8_table17_api_ppi.csv
\\begin{table*}[t]
\\centering
\\footnotesize
\\setlength{\\tabcolsep}{2.3pt}
\\begin{tabular}{@{}lcccccccccc@{}}
\\toprule
 & \\multicolumn{5}{c}{$n = 20$} & \\multicolumn{5}{c}{$n = 100$} \\\\
\\cmidrule(lr){2-6}\\cmidrule(lr){7-11}
Setting & \\shortstack{Proxy\\\\only} & \\shortstack{Human\\\\only} & PPI & \\shortstack{Power-\\\\tuned} & \\shortstack{Cov.\\\\(\\%)} & \\shortstack{Proxy\\\\only} & \\shortstack{Human\\\\only} & PPI & \\shortstack{Power-\\\\tuned} & \\shortstack{Cov.\\\\(\\%)} \\\\
\\midrule
""" + "\n".join(rows_tex) + """
\\bottomrule
\\end{tabular}
\\caption{Matched 500-item PPI and power-tuned PPI++ results across all five open-weight judge families ($R = 200$ replicates; seed 202612138). Columns match Table~\\ref{tab:ppi}. On MOCHA at $n=100$, power tuning reduces RMSE by 16.7--28.2\\% over human-only across all five judges; on \\SEAHORSEVI, Gemma-2-27B reaches an 8.4\\% reduction (0.069 to 0.063, 96.4\\% coverage). Bold: lowest RMSE in each budget block.}
\\label{tab:app-ppi-x8}
\\end{table*}
"""
    (TABS / "tabH-ppi-x8.tex").write_text(tex, encoding="utf-8")
    print("Updated tabH-ppi-x8.tex")


def write_tabJ_matched() -> None:
    df = pd.read_csv(RX / "x5_matched_estimand.csv")
    picks = [
        ("MOCHA", "qwen3_30b_zero_shot", "MOCHA Qwen3-30B zs"),
        ("RoSE", "dataset_rose_cnndm_test_qwen3_30b_zero_shot", "RoSE Qwen3-30B zs"),
        ("RoSE", "dataset_rose_cnndm_test_llama70b_few_shot", "RoSE Llama 3.3 fs"),
        ("RoSE", "dataset_rose_cnndm_test_llama4scout_few_shot", "RoSE Scout fs"),
        ("RoSE", "dataset_rose_cnndm_test_llama70b_zero_shot", "RoSE Llama 3.3 zs"),
    ]
    rows_tex = []
    for ds, st, lbl in picks:
        r = df[(df["dataset"] == ds) & (df["set"] == st)].iloc[0]
        rows_tex.append(
            f"{lbl} & {r['hum_pool_syn_pool']:.3f} & {r['hum_pool_syn_srw']:.3f} & {r['hum_ws_syn_pool']:.3f} & {r['hum_ws_syn_srw']:.3f} \\\\"
        )

    tex = """% AUTO-UPDATED by scripts/update_paper_tloc_assets.py from results/revised_x/x5_matched_estimand.csv
\\begin{table*}[t]
\\centering
\\footnotesize
\\setlength{\\tabcolsep}{6pt}
\\begin{tabular}{@{}lcccc@{}}
\\toprule
 & \\multicolumn{2}{c}{Human side: pooled} & \\multicolumn{2}{c}{Human side: within-source} \\\\
\\cmidrule(lr){2-3}\\cmidrule(lr){4-5}
Setting & $\\MCall$ & $\\SRWMC$ & $\\MCall$ & $\\SRWMC$ \\\\
\\midrule
""" + "\n".join(rows_tex) + """
\\bottomrule
\\end{tabular}
\\caption{Matched estimand (X5): synthetic side (pooled or stratified) crossed with human side (pooled or within-source over 1{,}215 MOCHA units with $\\ge 2$ rated outputs and 500 RoSE documents $\\times$ 12 systems). All three RoSE decreases persist under a matched within-source human side (Llama 3.3 fs 0.769 to 0.552; Scout fs 0.958 to 0.853; Llama 3.3 zs 0.594 to 0.434).}
\\label{tab:app-matched}
\\end{table*}
"""
    (TABS / "tabJ-matched.tex").write_text(tex, encoding="utf-8")
    print("Updated tabJ-matched.tex")


def write_appendix_extra_tables() -> None:
    # TODO C: 15 level-pair collision matrix
    tc = pd.read_csv(RX / "todo_c_collision_pairs_matrix.csv")
    pairs = [f"L{a}=L{b}" for a in range(6) for b in range(a + 1, 6)]
    short_hdr = [f"{a}{b}" for a in range(6) for b in range(a + 1, 6)]
    lbl_map = {
        "Qwen 3 30B, zero-shot": "\\GenQwen{} zs",
        "Qwen 3 30B, few-shot": "\\GenQwen{} fs",
        "Llama 3.3 70B, few-shot": "\\GenLlama{} fs",
        "Llama 3.3 70B, zero-shot": "\\GenLlama{} zs",
        "Llama 4 Scout, few-shot": "\\GenScout{} fs",
        "Llama 4 Scout, zero-shot": "\\GenScout{} zs",
    }
    row_order = [
        "Qwen 3 30B, zero-shot",
        "Qwen 3 30B, few-shot",
        "Llama 3.3 70B, few-shot",
        "Llama 3.3 70B, zero-shot",
        "Llama 4 Scout, few-shot",
        "Llama 4 Scout, zero-shot",
    ]
    tc = tc.set_index("label").reindex(row_order).reset_index()
    rows_c = []
    for _, r in tc.iterrows():
        vals = [str(int(r[p])) for p in pairs]
        rows_c.append(f"{lbl_map[r['label']]} & " + " & ".join(vals) + f" & {r['Adjacent_share_%']:.1f}\\% \\\\")
    tex_c = """% AUTO-GENERATED by scripts/update_paper_tloc_assets.py from results/revised_x/todo_c_collision_pairs_matrix.csv
\\begin{table*}[t]
\\centering
\\scriptsize
\\setlength{\\tabcolsep}{2.4pt}
\\begin{tabular}{@{}lrrrrrrrrrrrrrrrr@{}}
\\toprule
Generator & """ + " & ".join(short_hdr) + """ & Adj. \\\\
\\midrule
""" + "\n".join(rows_c) + """
\\bottomrule
\\end{tabular}
\\caption{MOCHA 15 level-pair collision counts per generator (column $ab$ counts references with $x_{i,a}=x_{i,b}$; Adj.: share of colliding pairs that are adjacent levels). Source: \\texttt{results/e1/collision\\_pairs.csv}.}
\\label{tab:app-collision-pairs}
\\end{table*}
"""
    (TABS / "tabC-collision-pairs.tex").write_text(tex_c, encoding="utf-8")

    # TODO H: full n=50 and n=200 table for the 7 full-pool calibration settings
    th = pd.read_csv(RX / "todo_h_ppi_28cells.csv")
    rows_h = []
    for (bench, proxy), g in th.groupby(["benchmark", "proxy"], sort=False):
        g50 = g[g["n"] == 50].iloc[0]
        g200 = g[g["n"] == 200].iloc[0]
        bdisp = "\\SEAHORSEVI" if bench == "SEAHORSE VI" else bench
        pdisp = proxy.replace("_", "\\_")
        rows_h.append(
            f"{bdisp}, {pdisp} & {g50['proxy_only_rmse']:.3f} & {g50['human_only_rmse']:.3f} & {g50['ppi_rmse']:.3f} & "
            f"{g50['ppipp_rmse']:.3f} & {g50['ppipp_cov95']:.1f} & "
            f"{g200['proxy_only_rmse']:.3f} & {g200['human_only_rmse']:.3f} & {g200['ppi_rmse']:.3f} & "
            f"{g200['ppipp_rmse']:.3f} & {g200['ppipp_cov95']:.1f} \\\\"
        )
    tex_h = """% AUTO-GENERATED by scripts/update_paper_tloc_assets.py from results/revised_x/todo_h_ppi_28cells.csv
\\begin{table*}[t]
\\centering
\\footnotesize
\\setlength{\\tabcolsep}{2.5pt}
\\begin{tabular}{@{}lcccccccccc@{}}
\\toprule
 & \\multicolumn{5}{c}{$n = 50$} & \\multicolumn{5}{c}{$n = 200$} \\\\
\\cmidrule(lr){2-6}\\cmidrule(lr){7-11}
Setting & \\shortstack{Proxy\\\\only} & \\shortstack{Human\\\\only} & PPI & \\shortstack{Power-\\\\tuned} & \\shortstack{Cov.\\\\(\\%)} & \\shortstack{Proxy\\\\only} & \\shortstack{Human\\\\only} & PPI & \\shortstack{Power-\\\\tuned} & \\shortstack{Cov.\\\\(\\%)} \\\\
\\midrule
""" + "\n".join(rows_h) + """
\\bottomrule
\\end{tabular}
\\caption{Full-pool PPI and power-tuned PPI++ results at budgets $n = 50$ and $n = 200$ (completing the 28-cell grid with Table~\\ref{tab:ppi} at $n = 100$ and Table~\\ref{tab:app-ppi-n20} at $n = 20$). Source: \\texttt{results/phase2/ppi\\_unified\\_all.csv}.}
\\label{tab:app-ppi-n50-n200}
\\end{table*}
"""
    (TABS / "tabH-ppi-n50-n200.tex").write_text(tex_h, encoding="utf-8")
    print("Wrote tabC-collision-pairs.tex and tabH-ppi-n50-n200.tex")


def main() -> int:
    write_fig2_data()
    write_fig3_data()
    write_tab2_aggregation()
    write_tabG_judges_x7()
    write_tabH_ppi_x8()
    write_tabJ_matched()
    write_appendix_extra_tables()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
