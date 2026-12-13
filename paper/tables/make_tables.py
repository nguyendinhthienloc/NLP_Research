#!/usr/bin/env python3
"""Generate the six main-paper tables (booktabs LaTeX) and the cell-level trace.

Run from the repo root:
    uv run --no-project --with pandas python paper/tables/make_tables.py
Add `--with pyarrow` to also re-derive the judge modal-score / parse-failure cells of Table 3 from
results/phase2/judge_*.parquet (without pyarrow those cells are read from their ledger rows).

Rules (AGENTS.md; orchestration prompt section 6; chair D1-D13):
  * Every number is read from results/ and compared with its ledger row (.scientistcrew/ledger.md).
    A value that disagrees with its ledger row is listed under "Mismatches" in the trace; exit code 1.
  * Pending cells print \\tbdv and end their source line with `% Xn` (backlog ID).
  * Output: paper/tables/tab{1..6}-*.tex (main text) and tabG-judges-x7.tex, tabH-ppi-x8.tex, tabJ-matched.tex
    (appendix; chair D18: pending X7, X8, X5 blocks moved out of Tables 3, 4, 2), and .scientistcrew/tables_trace.md.
  * Captions (chair D18a): at most 3 lines at the float width (about 150 characters per column, 315 per table*): finding first, then
    only the scope needed to read the float. Source files and details that left a caption stay in the LaTeX comment of the .tex file
    (`extra`) and in the trace; Table 1 keeps its two sources and resampling scheme (D1, D13).
"""
from __future__ import annotations

import re
import sys
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
RES = ROOT / "results"
OUT = ROOT / "paper" / "tables"
LEDGER = ROOT / ".scientistcrew" / "ledger.md"
TRACE = ROOT / ".scientistcrew" / "tables_trace.md"


# ----------------------------------------------------------------------------- number formatting
def q(x, dp: int) -> Decimal:
    """Half-up rounding of the decimal expansion after removing float noise beyond 12 dp (ledger rule)."""
    d = x if isinstance(x, Decimal) else Decimal(repr(float(x)))
    d = d.quantize(Decimal("1e-12"), ROUND_HALF_UP).quantize(Decimal(1).scaleb(-dp), ROUND_HALF_UP)
    return abs(d) if d == 0 else d


def fmt(x, dp: int, kind: str = "plain") -> str:
    """Ledger-style printed string: plain 0.872, signed +0.009 / -0.364, pct 58.8%, int 1436."""
    if kind == "int":
        return str(int(x))
    if kind == "pct":
        return format(q(Decimal(repr(float(x))) * 100, dp), "f") + "%"
    d = q(x, dp)
    if kind == "signed":
        return ("+" if d > 0 else "-" if d < 0 else "") + format(abs(d), "f")
    return format(d, "f")


def norm(s: str) -> str:
    return s.replace("{,}", "").replace(",", "").replace("$", "").lstrip("+").strip()


# ----------------------------------------------------------------------------- ledger
class Ledger:
    def __init__(self, path: Path):
        self.by_id: dict[str, dict] = {}
        self.idx: dict[tuple, list[dict]] = {}
        for line in path.read_text(encoding="utf-8").splitlines():
            if not re.match(r"\| L\d{3,4} \|", line):
                continue
            p = [x.strip() for x in line.strip().strip("|").split(" | ")]
            if len(p) != 9:
                continue
            r = dict(zip(["id", "printed", "meaning", "source", "filter", "column", "raw", "rule", "status"], p))
            self.by_id[r["id"]] = r
            key = (r["source"].removeprefix("results/"), frozenset(r["filter"].split(" & ")), r["column"])
            self.idx.setdefault(key, []).append(r)

    def find(self, src: str, col: str, flt: dict) -> dict | None:
        key = (src, frozenset(f"{k}=={v}" for k, v in flt.items()), col)
        rows = [r for r in self.idx.get(key, []) if r["status"] != "DEPRECATED"]
        return rows[0] if rows else None

    def derived(self, src: str, col: str, expr: str) -> dict | None:
        rows = self.idx.get((src, frozenset([expr]), col), [])
        return rows[0] if rows else None


LG = Ledger(LEDGER)
TR: list[dict] = []  # trace rows
BAD: list[str] = []  # ledger mismatches
CUR = {"t": ""}


def rec(row, col, printed, ref, src="", note=""):
    TR.append(dict(t=CUR["t"], row=row, col=col, printed=printed, ref=ref, src=src, note=note))


def num(row, col, x, dp=3, kind="plain", src=None, lcol=None, flt=None, lid=None, bold=False, note=""):
    """Format one number, check it against its ledger row, trace it, return its LaTeX."""
    printed = fmt(x, dp, kind)
    lr = LG.by_id.get(lid) if lid else LG.find(src, lcol, flt or {})
    if lr is None:
        BAD.append(f"{CUR['t']} / {row} / {col}: no ledger row for {src} {flt} {lcol} (printed {printed})")
        ref, srcs = "NO-LEDGER-ROW", f"{src} ; {flt} ; {lcol}"
    else:
        ref, srcs = lr["id"], f"{lr['source']} ; {lr['filter']} ; {lr['column']}"
        if norm(lr["printed"]) != norm(printed):
            BAD.append(f"{CUR['t']} / {row} / {col}: printed {printed} but ledger {lr['id']} says {lr['printed']}")
        if lr["status"] in ("CONFLICT", "DEPRECATED"):
            note = (note + "; " if note else "") + f"ledger status {lr['status']}"
    rec(row, col, printed, ref, srcs, note)
    tex = {"pct": printed[:-1], "signed": f"${printed}$", "int": f"{int(x):,}".replace(",", "{,}")}.get(kind, printed)
    return rf"\textbf{{{tex}}}" if bold else tex


def cn(label, x, dp, kind, lid):
    """Number printed in a caption or header: verified against an explicit ledger ID; LaTeX-ready."""
    return num("caption", label, x, dp, kind, lid=lid) + (r"\%" if kind == "pct" else "")


def count(label, n, tot, lid):
    """'3 of 6'-style count from a ledger row, checked against the count recomputed from the data."""
    want = f"{n} of {tot}"
    if LG.by_id[lid]["printed"] != want:
        BAD.append(f"{CUR['t']} / caption / {label}: recomputed {want} but ledger {lid} says {LG.by_id[lid]['printed']}")
    rec("caption", label, want, lid, "ledger count row (recomputed from the CSV)")
    return str(n)


def ci(row, col, lo, hi, src, clo, chi, flt):
    a = num(row, col + " CI lo", lo, 3, src=src, lcol=clo, flt=flt)
    b = num(row, col + " CI hi", hi, 3, src=src, lcol=chi, flt=flt)
    return rf"{{\scriptsize [{a}, {b}]}}"


def pend(row, col, bid, tex=r"\tbdv"):
    rec(row, col, "?.???", bid, "pending (backlog)")
    return f"{tex}@@{bid}@@"


def text(row, col, tex, ref):
    rec(row, col, re.sub(r"\\[a-zA-Z]+|[{}$~]", " ", tex).strip(), ref, "text")
    return tex


def span(n: int, content: str, align: str = "c") -> str:
    """\\multicolumn; a pending marker stays outside the braces so the `% Xn` comment still ends the line."""
    m = re.search(r"@@.*?@@", content)
    mk = m.group(0) if m else ""
    return rf"\multicolumn{{{n}}}{{{align}}}{{{content.replace(mk, '')}}}{mk}"


def row(cells: list[str], end: str = r"\\") -> str:
    """One table row; each pending cell ends its source line with `% Xn`."""
    lines, cur = [], ""
    for i, c in enumerate(cells):
        m = re.search(r"@@(.*?)@@", c)
        cur += ("& " if i else "") + re.sub(r"@@.*?@@", "", c) + (" " + end if i == len(cells) - 1 else " ")
        if m:
            lines.append(cur.rstrip() + " % " + m.group(1))
            cur = ""
    if cur:
        lines.append(cur.rstrip())
    return "\n".join(lines)


def wrap(env, align, body, caption, label, tabcolsep="3pt", extra=""):
    star = "*" if env == "table*" else ""
    finding = re.split(r"(?<=[.])\s+(?=[A-Z\\$])", caption, maxsplit=1)[0]
    return (
        "% GENERATED by paper/tables/make_tables.py from results/ (every number checked against the ledger); do not edit by hand.\n"
        "% Owner: UNASSIGNED (AI rewrite, pending human owner)\n"
        f"% FINDING (first sentence of the suggested caption): {finding}\n"
        f"{extra}"
        f"\\begin{{table{star}}}[t]\n\\centering\n\\footnotesize\n\\setlength{{\\tabcolsep}}{{{tabcolsep}}}\n"
        f"\\begin{{tabular}}{{{align}}}\n\\toprule\n{body}\n\\bottomrule\n\\end{{tabular}}\n"
        f"\\caption{{{caption}}}\n\\label{{{label}}}\n\\end{{table{star}}}\n"
    )


def tt(path: str) -> str:
    """Monospace file name that may break after slashes and underscores."""
    return r"\texttt{" + path.replace("_", r"\_\allowbreak ").replace("/", "/\\allowbreak ") + "}"


def fn(path: str) -> str:
    """File name in the running font (narrower than \\texttt; used where a column-width caption has 3 lines)."""
    return path.replace("_", r"\_\allowbreak ").replace("/", "/\\allowbreak ")


# ----------------------------------------------------------------------------- data
LABEL = {
    "qwen3_30b_zero_shot": "Qwen3-30B zs", "qwen3_30b_few_shot": "Qwen3-30B fs",
    "llama70b_few_shot": "Llama 3.3 fs", "llama70b_zero_shot": "Llama 3.3 zs",
    "llama4scout_few_shot": "Scout fs", "llama4scout_zero_shot": "Scout zs",
}
E2 = pd.read_csv(RES / "e2" / "intersection_mc.csv").set_index("set")
E1C = pd.read_csv(RES / "e1" / "collision_rates.csv").set_index("set")
E1MC = pd.read_csv(RES / "e1" / "mc.csv").set_index("set")
UNI = pd.read_csv(RES / "e3" / "unified_tier1_mocha.csv").set_index("set")
XD = pd.read_csv(RES / "e3" / "cross_dataset_tier1.csv")
XDC = pd.read_csv(RES / "e3" / "cross_dataset_collisions.csv")
PPI = pd.read_csv(RES / "phase2" / "ppi_unified_all.csv")
VI = pd.read_csv(RES / "e5" / "seahorse_vi_verified_eval.csv").set_index("metric")
ORDER = E2.mc_all.sort_values(ascending=False).index.tolist()  # MOCHA MC_all, descending: top generator first
assert set(ORDER) == set(LABEL) == set(E1C.index) == set(UNI.index)
GQ = "qwen3_30b_zero_shot"


def xd(dataset: str, g: str):
    m = XD[(XD.dataset == dataset) & XD.generator.str.endswith("_" + g)]
    assert len(m) == 1, (dataset, g)
    return m.iloc[0], {"dataset": dataset, "generator": m.iloc[0].generator}


# ============================================================================= Table 1
def table1():
    CUR["t"] = "Table 1"
    s1, s2 = "e1/collision_rates.csv", "e2/intersection_mc.csv"
    best = {k: E2[k].idxmax() for k in ["mc_all", "mc_filtered", "mc_intersection"]}
    best["coll"] = E1C.collision_rate.idxmax()
    assert E2.n_refs_intersection.nunique() == E2.n_refs_all.nunique() == E2.B.nunique() == 1
    n_all, n_int, B = int(E2.n_refs_all.iloc[0]), int(E2.n_refs_intersection.iloc[0]), int(E2.B.iloc[0])
    h134 = cn("header: references in the shared collision-free subset", n_int, 0, "int", "L002")
    body = [row(["Generator", r"\shortstack{Coll.\\(\%)}", r"$\MCall$", r"$\MCfilt$", rf"\shortstack{{$\MCinter$\\({h134} refs)}}"]), r"\midrule"]
    for i, g in enumerate(ORDER):
        e, f2, lab = E2.loc[g], {"set": g}, LABEL[g]
        cells = [lab, num(lab, "Coll. (%)", E1C.collision_rate[g], 1, "pct", s1, "collision_rate", f2, bold=best["coll"] == g)]
        for col, k in [("MC_all", "mc_all"), ("MC_filt", "mc_filtered"), ("MC_inter", "mc_intersection")]:
            note = "Scout fs and zs share this point value; CIs differ (D6 resolved as likely coincidence, D12)" if k == "mc_intersection" and g.startswith("llama4scout") else ""
            cells.append(num(lab, col, e[k], 3, src=s2, lcol=k, flt=f2, bold=best[k] == g, note=note))
        body.append(row(cells))
        body.append(row(["", "", ci(lab, "MC_all", e.mc_all_lo, e.mc_all_hi, s2, "mc_all_lo", "mc_all_hi", f2),
                         ci(lab, "MC_filt", e.mc_filtered_lo, e.mc_filtered_hi, s2, "mc_filtered_lo", "mc_filtered_hi", f2),
                         ci(lab, "MC_inter", e.mc_intersection_lo, e.mc_intersection_hi, s2, "mc_intersection_lo", "mc_intersection_hi", f2)]))
        if i < len(ORDER) - 1:
            body.append(r"\addlinespace[1pt]")
    top, tf = best["mc_all"], best["mc_filtered"]
    assert E1C.collision_rate.rank(ascending=False)[top] == 2, "text (P4.4) and Table 1 rows: top MC_all generator has the second-highest collision rate"
    assert best["mc_intersection"] == tf, "bold cells: same top generator on both collision-free-subset columns"
    # D18a: finding + scope only. D1: both source files named. D13: resampling scheme named. The 1,436 / 9.3% / 134 details are in the text (P4.4, P4.5) and the header.
    dmc = E2.mc_filtered - E2.mc_all
    nlow, nhigh = int((dmc < 0).sum()), int((dmc > 0).sum())
    assert (nlow, nhigh) == (2, 4) and dmc.idxmin() == top, "caption (R-A): MC_filt below MC_all for 2 of 6 generators, above for 4 of 6; the largest drop is the top MC_all generator"
    cap = (
        f"Dropping colliding references lowers MC for {count('MC_filt below MC_all', nlow, 6, 'L1763')} of 6 generators and raises it for {count('MC_filt above MC_all', nhigh, 6, 'L1764')} of 6 "
        f"(largest drop: {LABEL[top]}). "
        f"References resampled independently per generator, $B = {cn('B', B, 0, 'int', 'L004')}$ ({fn('e2/intersection_mc.csv')}); Coll.: {fn('e1/collision_rates.csv')}."
    )
    extra = ("% Caption detail kept out of the caption (D18a): MC_filt drops colliding references per generator; MC_inter uses the shared collision-free subset (134 of 1,436 references, 9.3%);\n"
             "% Coll. is the share of MOCHA references whose text is byte-identical at two or more severity levels; bold = largest value in each column;\n"
             "% sources results/e1/collision_rates.csv (Coll., pairs/ref; descriptive, no bootstrap) and results/e2/intersection_mc.csv (MC, 95% percentile bootstrap; D1, D13).\n")
    return "tab1-collision-audit.tex", wrap("table", "@{}lrccc@{}", "\n".join(body), cap, "tab:collision-audit", extra=extra)


# ============================================================================= Table 2
SPLIT = (
    "% Block C (matched estimand, X5) moved to tabJ-matched.tex (Appendix J, chair D18d); \\S5.4 points to it.\n"
    "% Further float cuts if the page budget needs them: split into 2a = header rows + the six generator rows above the first \\midrule and 2b = the estimator-ablation block (own 13-column header).\n"
)


def table2():
    CUR["t"] = "Table 2"
    sx, su = "e3/cross_dataset_tier1.csv", "e3/unified_tier1_mocha.csv"
    DS = [("RoSE", "RoSE (EN Sum)", "L387", 500), ("MOCHA", None, "L001", 1436), ("CUS-QA", "CUS-QA (Czech)", "L441", 530)]
    spec: dict[tuple, tuple] = {}
    for g in ORDER:
        for tag, dn, _, _ in DS:
            spec[(tag, g)] = (UNI.loc[g], {"set": g}, su) if tag == "MOCHA" else (*xd(dn, g), sx)
    hd = {}
    for tag, dn, lid, nn in DS:
        got = int(E2.n_refs_all.iloc[0]) if tag == "MOCHA" else int(spec[(tag, ORDER[0])][0].n_refs)
        assert got == nn
        hd[tag] = cn(f"header: references {tag}", nn, 0, "int", lid)
    gl = {"RoSE": f"RoSE ({hd['RoSE']} refs)", "MOCHA": f"MOCHA ({hd['MOCHA']} refs)", "CUS-QA": f"CUS-QA, Czech ({hd['CUS-QA']} refs)"}
    body = [row([""] + [span(4, gl[t]) for t, *_ in DS]), r"\cmidrule(lr){2-5}\cmidrule(lr){6-9}\cmidrule(lr){10-13}",
            row(["Generator"] + [r"\shortstack{Coll.\\(\%)}", r"$\MCall$", r"\shortstack{Strat-\\RW-MC}", r"$\DeltaMC$"] * 3), r"\midrule"]
    delta, did = {}, {}
    for g in ORDER:
        cells = [LABEL[g]]
        for tag, *_ in DS:
            r, flt, src = spec[(tag, g)]
            cs, ca = LG.find(src, "strat_rw_mc", flt), LG.find(src, "mc_all", flt)
            expr = f"{cs['id']} - {ca['id']}"
            dl = LG.derived(src, "strat_rw_mc - mc_all", expr)
            delta[(tag, g)] = float(r.strat_rw_mc) - float(r.mc_all)
            did[(tag, g)] = dl["id"] if dl else None
            lab = LABEL[g]
            cells += [num(lab, f"{tag}: Coll. (%)", r.coll_rate, 1, "pct", src, "coll_rate", flt),
                      num(lab, f"{tag}: MC_all", r.mc_all, 3, src=src, lcol="mc_all", flt=flt),
                      num(lab, f"{tag}: Strat-RW-MC", r.strat_rw_mc, 3, src=src, lcol="strat_rw_mc", flt=flt),
                      num(lab, f"{tag}: Delta MC", delta[(tag, g)], 3, "signed", lid=did[(tag, g)], note=f"derived {expr} (Strat-RW-MC minus MC_all)")]
        body.append(row(cells))
    # ---- block B: estimator ablation, MOCHA and RoSE Qwen3-30B zs (MOCHA CIs from the unified file; others pending)
    m, fm = UNI.loc[GQ], {"set": GQ}
    rq, fr = xd("RoSE (EN Sum)", GQ)
    w = XDC[(XDC.dataset == "rose") & (XDC.file_stem == fr["generator"])].iloc[0]
    assert float(w.mean_w_dup) == 1.0 and float(w.collision_rate) == 0.0, "RoSE Qwen3 zs: all weights must be 1 (Strat-MC = Strat-RW-MC)"
    body += [r"\midrule", row([r"\textit{Estimator ablation}"] + [span(3, h) for h in [r"$\MCall$", r"$\RWMC$", r"$\SMC$", r"$\SRWMC$"]]),
             r"\cmidrule(lr){2-4}\cmidrule(lr){5-7}\cmidrule(lr){8-10}\cmidrule(lr){11-13}"]
    L = "MOCHA Qwen3-30B zs"
    B1 = [num(L, "MC_all", m.mc_all, 3, src=su, lcol="mc_all", flt=fm), num(L, "RW-MC", m.rw_mc, 3, src=su, lcol="rw_mc", flt=fm),
          num(L, "Strat-MC", E1MC.mc_stratified[GQ], 3, src="e1/mc.csv", lcol="mc_stratified", flt=fm, note="point only; e1 bootstrap family, no CI (D2)"),
          num(L, "Strat-RW-MC", m.strat_rw_mc, 3, src=su, lcol="strat_rw_mc", flt=fm)]
    L2 = "RoSE Qwen3-30B zs"
    B2 = [num(L2, "MC_all", rq.mc_all, 3, src=sx, lcol="mc_all", flt=fr), num(L2, "RW-MC", rq.rw_mc_exp2, 3, src=sx, lcol="rw_mc_exp2", flt=fr),
          num(L2, "Strat-MC", rq.strat_rw_mc, 3, lid="L620", note="equals Strat-RW-MC: all collision weights are 1 (ledger L550, L551)"),
          num(L2, "Strat-RW-MC", rq.strat_rw_mc, 3, src=sx, lcol="strat_rw_mc", flt=fr)]
    uci = lambda c, lo, hi: ci(L, c, m[lo], m[hi], su, lo, hi, fm)  # noqa: E731  unified paired cluster bootstrap CI (D2, D13)
    pci = lambda lab, c, bid: pend(lab, f"{c} CI", bid, r"{\scriptsize [\tbdv, \tbdv]}")  # noqa: E731
    body.append(row([L] + [span(3, v) for v in B1]))
    body.append(row([""] + [span(3, x) for x in [uci("MC_all", "mc_all_lo", "mc_all_hi"), uci("RW-MC", "rw_mc_lo", "rw_mc_hi"),
                                                   pci(L, "Strat-MC", "X4"), uci("Strat-RW-MC", "strat_rw_lo", "strat_rw_hi")]]))
    body.append(row([L2] + [span(3, v) for v in B2]))
    body.append(row([""] + [span(3, pci(L2, c, "X11")) for c in ["MC_all", "RW-MC", "Strat-MC", "Strat-RW-MC"]]))
    # ---- caption (D18a): finding + scope; the asserts keep each claim true. Details that left the caption are in the text (P4.2, P5.5, P6.3, P6.4, appendix E.4) and in `extra`.
    neg = {t: [g for g in ORDER if delta[(t, g)] < 0] for t, *_ in DS}
    assert (len(neg["RoSE"]), len(neg["CUS-QA"]), len(neg["MOCHA"])) == (3, 2, 1) and neg["MOCHA"] == [GQ]
    assert min(ORDER, key=lambda g: delta[("RoSE", g)]) == "llama70b_few_shot"  # largest RoSE drop (-0.203), named in `extra`
    assert max(((t, g) for t, *_ in DS for g in ORDER), key=lambda k: delta[k]) == ("RoSE", GQ)  # largest increase over all 18 rows (text P5.4, table cell)
    cap = (
        f"Stratifying moves MC in both directions: $\\SRWMC$ is lower than pooled $\\MCall$ for {count('RoSE generators with negative Delta MC', len(neg['RoSE']), 6, 'L541')} of 6 RoSE, "
        f"{count('CUS-QA generators with negative Delta MC', len(neg['CUS-QA']), 6, 'L542')} of 6 CUS-QA and {count('MOCHA generators with negative Delta MC', len(neg['MOCHA']), 6, 'L543')} of 6 MOCHA generators, "
        f"higher for the rest ($\\DeltaMC = \\SRWMC - \\MCall$; CUS-QA: Czech original, decreases of {cn('CUS-QA Qwen3-30B zs Delta MC', delta[('CUS-QA', GQ)], 3, 'signed', 'L440')} and {cn('CUS-QA Scout zs Delta MC', delta[('CUS-QA', 'llama4scout_zero_shot')], 3, 'signed', 'L485')}). "
        f"Ablation: MOCHA 95\\% paired bootstrap intervals; RoSE intervals pending. \\tbd{{pending: X4, X11}}"
    )
    extra = (SPLIT
             + "% Caption detail kept out of the caption (D18a): sources results/e3/unified_tier1_mocha.csv (MOCHA) and results/e3/cross_dataset_tier1.csv (RoSE, CUS-QA); no intervals for RoSE and CUS-QA in the top block;\n"
               "% RoSE collision % near zero (0-1%), exactly 0 for 4 of 6 generators (L562); CUS-QA = the Czech original, the one CUS-QA file with MC (D7);\n"
               "% ablation = 2x2 (MC_all pooled unweighted; RW-MC pooled weighted; Strat-MC stratified unweighted; Strat-RW-MC stratified weighted); MOCHA intervals are 95% paired cluster-bootstrap intervals from the unified file\n"
               "% (they differ slightly from the independent-resampling intervals of Table 1, D13); Strat-MC for MOCHA is a point estimate from results/e1/mc.csv (another bootstrap family, no interval);\n"
               "% on RoSE Qwen3-30B zs every collision weight is 1, so RW-MC = MC_all and Strat-MC = Strat-RW-MC (L620); the largest drop is -0.203 (RoSE Llama 3.3 fs), the largest increase +0.734 (RoSE Qwen3-30B zs).\n")
    return "tab2-aggregation.tex", wrap("table*", "@{}l" + "c" * 12 + "@{}", "\n".join(body), cap, "tab:aggregation", tabcolsep="2.5pt", extra=extra)


def tableJ():
    """Appendix J: block C of the former Table 2 (matched estimand; within-source human cells pending, X5). Chair D18d."""
    CUR["t"] = "Table J (App. J, was Table 2 block C)"
    sx, su = "e3/cross_dataset_tier1.csv", "e3/unified_tier1_mocha.csv"
    m, fm = UNI.loc[GQ], {"set": GQ}
    rq, fr = xd("RoSE (EN Sum)", GQ)
    rl, fl = xd("RoSE (EN Sum)", "llama70b_few_shot")
    body = [row(["", span(2, "Human side: pooled"), span(2, "Human side: within-source")]), r"\cmidrule(lr){2-3}\cmidrule(lr){4-5}",
            row(["Setting"] + [r"$\MCall$", r"$\SRWMC$"] * 2), r"\midrule"]
    for lab, r, src, flt in [("MOCHA Qwen3-30B zs", m, su, fm), ("RoSE Qwen3-30B zs", rq, sx, fr), ("RoSE Llama 3.3 fs", rl, sx, fl)]:
        lc = lab + " (matched)"
        a = num(lc, "synthetic pooled, human pooled", r.mc_all, 3, src=src, lcol="mc_all", flt=flt)
        b = num(lc, "synthetic stratified, human pooled", r.strat_rw_mc, 3, src=src, lcol="strat_rw_mc", flt=flt)
        body.append(row([lab, a, b, pend(lc, "synthetic pooled, human within-source", "X5"),
                         pend(lc, "synthetic stratified, human within-source", "X5")]))
    cap = (
        "Matched estimand: the synthetic side (pooled or stratified) crossed with the human side (pooled, as everywhere else in the paper, or within-source). "
        "The pooled-human cells repeat Table~\\ref{tab:aggregation}; the within-source cells are pending. \\tbd{pending: X5}"
    )
    extra = "% Chair D18d: this was block C of Table 2. Row RoSE Llama 3.3 fs (a negative Delta MC case) is an addition to the brief; section 5.4 keeps the \\tbd{X5} slot and points here.\n"
    return "tabJ-matched.tex", wrap("table*", "@{}lcccc@{}", "\n".join(body), cap, "tab:app-matched", tabcolsep="6pt", extra=extra)  # table*: the 4-line two-level header is wider than a column


# ============================================================================= Table 3
JUDGE_IDS = {("SummEval", "Qwen2.5-7B"): dict(valid="L1191", modal="L1197", fail="L1193", pq="judge_qwen25_7b_summeval.parquet"),
             ("SummEval", "Llama-3.1-8B"): dict(valid="L1202", modal="L1208", fail="L1204", pq="judge_llama31_8b_summeval.parquet"),
             ("SEAHORSE VI", "Qwen2.5-7B"): dict(valid="L1213", modal="L1219", fail="L1215", pq="judge_qwen25_7b_seahorse_vi.parquet"),
             ("SEAHORSE VI", "Llama-3.1-8B"): dict(valid="L1224", modal="L1230", fail="L1226", pq="judge_llama31_8b_seahorse_vi.parquet")}


def judge_stats(ids: dict) -> dict:
    """Valid N, modal share, parse-failure rate: parquet re-derivation when pyarrow exists, else the ledger raw value."""
    out = {k: float(LG.by_id[ids[k]]["raw"]) for k in ("valid", "modal", "fail")}
    try:
        j = pd.read_parquet(RES / "phase2" / ids["pq"]).judge_score
        v = j.dropna()
        chk = {"valid": len(v), "modal": v.value_counts().iloc[0] / len(v), "fail": (len(j) - len(v)) / len(j)}
        for k in out:
            assert abs(out[k] - chk[k]) < 1e-9, (ids["pq"], k, out[k], chk[k])
        out["src"] = "re-derived from the parquet; equals ledger"
    except ImportError:
        out["src"] = "ledger raw value (pyarrow not installed)"
    return out


def table3():
    """Main Table 3: existing-judge block only (chair D18b); the X7 block is tabG-judges-x7.tex (Appendix G)."""
    CUR["t"] = "Table 3"
    sp = "phase2/ppi_unified_all.csv"
    hdr = lambda *h: row([rf"\shortstack{{{x}}}" if r"\\" in x else x for x in h])  # noqa: E731
    body = [hdr("Judge", r"$N$", r"$\rho$\\human", r"Modal\\share", r"Parse\\fail \%"), r"\midrule"]
    st = {}
    for bn, bl in [("SummEval", "SummEval"), ("SEAHORSE VI", r"\SEAHORSEVI")]:
        for jn in ["Qwen2.5-7B", "Llama-3.1-8B"]:
            ids, f = JUDGE_IDS[(bn, jn)], {"benchmark": bn, "proxy": jn}
            st[(bn, jn)], lab = judge_stats(ids), f"{jn}, {bn}"
            sub = PPI[(PPI.benchmark == bn) & (PPI.proxy == jn)]
            assert int(sub.N.iloc[0]) == round(st[(bn, jn)]["valid"])
            body.append(row([f"{bl}, {jn}", num(lab, "N (valid parses)", sub.N.iloc[0], 0, "int", sp, "N", f),
                             num(lab, "judge-human rho (all N)", sub.proxy_rho.iloc[0], 3, src=sp, lcol="proxy_rho", flt=f),
                             num(lab, "modal-score share", st[(bn, jn)]["modal"], 1, "pct", lid=ids["modal"], note=st[(bn, jn)]["src"]),
                             num(lab, "parse-failure rate", st[(bn, jn)]["fail"], 1, "pct", lid=ids["fail"], note=st[(bn, jn)]["src"])]))
    mq, ml = [st[(b, "Qwen2.5-7B")]["modal"] for b in ("SummEval", "SEAHORSE VI")], [st[(b, "Llama-3.1-8B")]["modal"] for b in ("SummEval", "SEAHORSE VI")]
    assert min(ml) > 0.75 > max(mq), "caption: only Llama-3.1-8B has a modal share above 75%"
    loss = PPI[PPI.method == "ppipp"].merge(PPI[PPI.method == "human_only"], on=["benchmark", "proxy", "n"], suffixes=("", "_h"))
    assert set(loss[loss.rmse_mean > loss.rmse_mean_h].proxy) == {"Llama-3.1-8B"}, "text (P7.6): loss cells belong to Llama-3.1-8B only"
    s = lambda lab, x, lid: cn(lab, x, 1, "pct", lid)  # noqa: E731
    # D18a: finding + scope. Left the caption (all in the text, section 7.2-7.5, or Appendix G): 4-bit Instruct checkpoints, 1-5 rubric, "only the Llama-3.1-8B proxy has loss cells" (7.6), MOCHA has no judge run.
    cap = (
        f"Llama-3.1-8B puts {s('modal share Llama SummEval', ml[0], 'L1208')} (SummEval) and {s('modal share Llama SEAHORSE VI', ml[1], 'L1230')} (\\SEAHORSEVI) of valid scores on one value, "
        f"Qwen2.5-7B {s('modal share Qwen SummEval', mq[0], 'L1197')} and {s('modal share Qwen SEAHORSE VI', mq[1], 'L1219')}. "
        "$\\rho$: Spearman."
    )
    extra = ("% Chair D18b: the X7 block (matched 500-item subsets, five judges, all pending) moved to tabG-judges-x7.tex (Appendix G, tab:app-judges-x7).\n"
             "% Caption detail kept out of the caption (D18a): both open judges are 4-bit Instruct checkpoints scored on a 1-5 rubric; modal share = share of valid scores on the most frequent score;\n"
             "% only the Llama-3.1-8B proxy has loss cells for the power-tuned estimator (Table 4, text 7.6); MOCHA has no existing judge run; N, rho, modal share, parse failures are full-subset values.\n")
    return "tab3-judges.tex", wrap("table", "@{}lcccc@{}", "\n".join(body), cap, "tab:judges", tabcolsep="1.5pt", extra=extra)


def tableG():
    """Appendix G: the X7 block of the former Table 3 (matched 500-item subsets, five judges, all pending). Chair D18b."""
    CUR["t"] = "Table G (App. G, was Table 3 X7 block)"
    hdr = lambda *h: row([rf"\shortstack{{{x}}}" if r"\\" in x else x for x in h])  # noqa: E731
    body = [row([span(5, r"\textit{Matched 500-item subsets}", "@{}l")]),
            hdr("Judge", r"$\rho$\\MOCHA", r"$\rho$\\SummEval", r"$\rho$\\SEAHORSE\\VI", r"Modal\\share"), r"\midrule"]
    for lab in ["Qwen2.5-7B", "Llama-3.1-8B", "GPT mini", "Claude Sonnet", "Gemini Flash"]:
        body.append(row([lab] + [pend(lab, c, "X7") for c in ["rho MOCHA", "rho SummEval", "rho SEAHORSE VI", "modal share"]]))
    cap = (
        "Planned matched-subset reliability of the two existing and the three API judges; every cell is pending. "
        "$\\rho$: Spearman correlation with human judgment; modal share: share of valid scores on the most frequent score. "
        "The matched 500-item subsets are not comparable with the full-subset runs of Table~\\ref{tab:judges}, and MOCHA has no existing judge run. "
        "API judges: GPT mini (\\tbd{exact model ID}), Claude Sonnet (\\tbd{exact model ID}) and Gemini Flash (\\tbd{exact model ID}). \\tbd{pending: X7}"
    )
    extra = "% Chair D18b: moved out of main Table 3. The modal-score-share column is one column; per dataset or pooled is open (X7 spec).\n"
    return "tabG-judges-x7.tex", wrap("table", "@{}lcccc@{}", "\n".join(body), cap, "tab:app-judges-x7", tabcolsep="1.5pt", extra=extra)


# ============================================================================= Table 4
PS = [("MOCHA", "BLEURT-large", "MOCHA, BLEURT-large"), ("MOCHA", "COMET-22", "MOCHA, COMET-22"),
      ("SummEval", "Qwen2.5-7B", "SummEval, Qwen2.5-7B"), ("SummEval", "Llama-3.1-8B", "SummEval, Llama-3.1-8B"),
      ("SEAHORSE VI", "Qwen2.5-7B", r"\SEAHORSEVI, Qwen2.5-7B"), ("SEAHORSE VI", "Llama-3.1-8B", r"\SEAHORSEVI, Llama-3.1-8B"),
      ("SEAHORSE VI", "char_f1_4", r"\SEAHORSEVI, \texttt{char\_f1\_4}")]
METH = ["proxy_only", "human_only", "ppi", "ppipp"]


def pg(b, p, n, meth, col):
    m = PPI[(PPI.benchmark == b) & (PPI.proxy == p) & (PPI.n == n) & (PPI.method == meth)]
    assert len(m) == 1
    return float(m.iloc[0][col])


PPI_HDR = [r"\shortstack{Proxy\\only}", r"\shortstack{Human\\only}", "PPI", r"\shortstack{Power-\\tuned}", r"\shortstack{Cov.\\(\%)}"]


GROUP = {"MOCHA": "MOCHA", "SummEval": "SummEval", "SEAHORSE VI": r"\SEAHORSEVI"}
PROXY_TEX = {"char_f1_4": r"\texttt{char\_f1\_4}"}


def ppi_rows(NS, sp="phase2/ppi_unified_all.csv"):
    """Header + one row per setting for the budgets in NS (one n = column group each); returns (body lines, shown_losses)."""
    for b, p, _ in PS:  # proxy-only RMSE must not depend on n (its ledger rows are filed under n == 100)
        assert PPI[(PPI.benchmark == b) & (PPI.proxy == p) & (PPI.method == "proxy_only")].rmse_mean.nunique() == 1
    cm = "".join(rf"\cmidrule(lr){{{2 + 5 * i}-{6 + 5 * i}}}" for i in range(len(NS)))
    body = [row([""] + [span(5, f"$n = {n}$") for n in NS]), cm, row(["Setting"] + PPI_HDR * len(NS)), r"\midrule"]
    shown_losses, last = [], None
    for b, p, lab in PS:
        if b != last:  # one group row per benchmark keeps the label column narrow at column width
            body.append(row([span(1 + 5 * len(NS), GROUP[b], "@{}l")]))
            last = b
        cells = [r"\hspace{0.8em}" + PROXY_TEX.get(p, p)]
        for n in NS:
            raw = {m: pg(b, p, n, m, "rmse_mean") for m in METH}
            pr = {m: fmt(v, 3) for m, v in raw.items()}
            lo = min(pr.values(), key=float)
            for m in METH:
                flt = {"benchmark": b, "proxy": p, "method": m, "n": 100 if m == "proxy_only" else n}
                cells.append(num(lab, f"n={n} RMSE {m}", raw[m], 3, src=sp, lcol="rmse_mean", flt=flt, bold=pr[m] == lo,
                                 note="n-independent; ledger row filed under n==100" if m == "proxy_only" and n != 100 else ""))
            cells.append(num(lab, f"n={n} coverage ppipp", pg(b, p, n, "ppipp", "ci95_coverage"), 1, "pct", sp, "ci95_coverage",
                             {"benchmark": b, "proxy": p, "n": n, "method": "ppipp"}))
            if raw["ppipp"] > raw["human_only"]:
                shown_losses.append((b, p, n))
        body.append(row(cells))
    return body, shown_losses


def ppi_checks():
    """Reduction statistics over all budgets (ledger L1742-L1749) and the claims the captions and the text rest on."""
    red = {(b, p, n): 1 - pg(b, p, n, "ppipp", "rmse_mean") / pg(b, p, n, "human_only", "rmse_mean") for b, p, _ in PS for n in [20, 50, 100, 200]}
    moch = [v for k, v in red.items() if k[0] == "MOCHA"]
    oth = {k: v for k, v in red.items() if k[0] != "MOCHA"}
    neg = [k for k, v in oth.items() if v < 0]
    assert len(oth) == 20 and all(k[1] == "Llama-3.1-8B" and k[2] <= 50 for k in neg)
    cov = PPI[PPI.method == "ppipp"].ci95_coverage
    assert len(cov) == 28 and sorted(PPI.n.unique()) == [20, 50, 100, 200], "28 power-tuned cells over four budgets"
    assert int((cov < 0.95).sum()) == 23, "text 7.6: below 95% in 23 of 28 cells (L1575)"
    return moch, oth, neg


def table4():
    """Main Table 4 (chair D19a): n = 100 only, column width. n = 20 is tabH-ppi-n20.tex, the X8 rows tabH-ppi-x8.tex (Appendix H)."""
    CUR["t"] = "Table 4"
    body, shown = ppi_rows([100])
    moch, oth, neg = ppi_checks()
    # D19a: the reductions are over all four budgets (ledger L1742, L1748, L1749), the rows show n = 100: the caption says so. Loss cells and the n = 20 values stay in the text (7.6) and Appendix H.
    cap = (
        f"Power tuning lowers RMSE relative to human-only by {cn('MOCHA smallest reduction (all n)', min(moch), 1, 'pct', 'L1748')}--{cn('MOCHA largest reduction (all n)', max(moch), 1, 'pct', 'L1749')} "
        f"on MOCHA and at most {cn('non-MOCHA largest reduction (all n)', max(oth.values()), 1, 'pct', 'L1742')} on SummEval and \\SEAHORSEVI, where it loses to human-only in {count('non-MOCHA loss cells', len(neg), 20, 'L1743')} of 20 cells (all $n$; rows: $n = 100$)."
    )
    extra = ("% Chair D19a: n = 100 only, column width. n = 20 (with the two Llama-3.1-8B loss cells) moved to tabH-ppi-n20.tex (Appendix H, tab:app-ppi-n20); the X8 rows are in tabH-ppi-x8.tex (Appendix H, tab:app-ppi-x8).\n"
             "% Caption detail kept out of the caption (D18a, D19a): worse than human-only in 3 of 20 non-MOCHA cells, all Llama-3.1-8B at n <= 50 (L1743; text 7.6); RMSE = across-configuration RMSE of the estimated Spearman correlation against its full-pool value, mean over R = 200 draws (L1343);\n"
             "% Proxy only = proxy-only, no labels, no interval; PPI = standard PPI (lambda = 1); Cov. = empirical coverage of the nominal 95% interval of the power-tuned estimator (90.2-97.0% over all 28 cells, below 95% in 23 of 28: L1583, L1584, L1575);\n"
             "% bold = lowest printed RMSE in the row (ties bold), no difference beyond Monte Carlo error implied; char_f1_4 = character 4-gram F1 between reference and output, no human score; source results/phase2/ppi_unified_all.csv.\n")
    return "tab4-ppi.tex", wrap("table", "@{}l" + "c" * 5 + "@{}", "\n".join(body), cap, "tab:ppi", tabcolsep="3pt", extra=extra)


def tableH20():
    """Appendix H: the n = 20 group of the former Table 4 (chair D19a), with the two Llama-3.1-8B loss cells."""
    CUR["t"] = "Table H20 (App. H, was Table 4 n = 20 group)"
    body, shown = ppi_rows([20])
    moch, oth, neg = ppi_checks()
    assert sorted(shown) == sorted(k for k in neg if k[2] == 20), "caption: two of the three loss cells are at n = 20"
    cap = (
        "Budget $n = 20$, columns as in Table~\\ref{tab:ppi}: the power-tuned estimator is worse than human-only for Llama-3.1-8B on SummEval and on \\SEAHORSEVI. "
        f"Over all budgets it is worse in {count('non-MOCHA cells with negative reduction', len(neg), len(oth), 'L1743')} of {len(oth)} non-MOCHA cells, all with Llama-3.1-8B at $n \\le 50$. "
        "Cov.: coverage of the nominal 95\\% interval of the power-tuned estimator; PPI: standard PPI; bold: lowest RMSE in the row."
    )
    extra = "% Chair D19a: moved out of main Table 4 (which keeps n = 100). Source results/phase2/ppi_unified_all.csv.\n"
    return "tabH-ppi-n20.tex", wrap("table", "@{}l" + "c" * 5 + "@{}", "\n".join(body), cap, "tab:app-ppi-n20", tabcolsep="3pt", extra=extra)


def tableH():
    """Appendix H: the X8 rows of the former Table 4 (API judges as proxies, all pending). Chair D18c."""
    CUR["t"] = "Table H (App. H, was Table 4 X8 rows)"
    NS = [20, 100]
    body = [row([""] + [span(5, f"$n = {n}$") for n in NS]), r"\cmidrule(lr){2-6}\cmidrule(lr){7-11}",
            row(["Setting"] + PPI_HDR * 2), r"\midrule"]
    for bn, bl in [("MOCHA", "MOCHA"), ("SummEval", "SummEval"), ("SEAHORSE VI", r"\SEAHORSEVI")]:
        for jl in ["GPT mini", "Claude Sonnet", "Gemini Flash"]:
            body.append(row([f"{bl}, {jl}"] + [pend(f"{bn}, {jl}", f"n={n} {c}", "X8") for n in NS for c in ["Proxy", "Human", "PPI", "Tuned", "Cov."]]))
    cap = (
        "Planned PPI and PPI++ results with the three API judges as proxies; every cell is pending. "
        "Columns as in Table~\\ref{tab:ppi}: RMSE of proxy-only, human-only, standard PPI (PPI) and the power-tuned estimator, and the coverage of the nominal 95\\% interval of the power-tuned estimator (Cov.). "
        "\\tbd{pending: X8}"
    )
    extra = "% Chair D18c: moved out of main Table 4. X8 plans n in {20, 50, 100, 200}; the two budgets of Tables 4 and H20 (n = 20 and n = 100) are laid out here.\n"
    return "tabH-ppi-x8.tex", wrap("table*", "@{}l" + "c" * 10 + "@{}", "\n".join(body), cap, "tab:app-ppi-x8", tabcolsep="2.5pt", extra=extra)


# ============================================================================= Table 5
def table5():
    """Table 5 (Vietnamese ROUGE): input in Appendix I since chair D18e; section 8.1 carries the key numbers in prose (ledger IDs in its comments). Full caption kept (appendix)."""
    CUR["t"] = "Table 5"
    s5 = "e5/seahorse_vi_verified_eval.csv"
    n_all, n_q, n_l = cn("header: N all summaries", 4887, 0, "int", "L1298"), cn("header: N Qwen matched subset", 1500, 0, "int", "L1301"), cn("header: N Llama matched subset", 1462, 0, "int", "L1302")
    body = [row(["Metric", r"\shortstack{Mean\\score}", span(3, r"$\rho$ at $N$ =")]), r"\cmidrule(lr){3-5}",
            row(["", "", n_all, n_q, n_l]), r"\midrule"]
    for lab, mk in [("ROUGE-1, ASCII", "asc_rouge1"), ("ROUGE-1, accent-aware", "vi_rouge1"), ("BERTScore, mBERT", "bertscore_mbert"),
                    ("BERTScore, XLM-R-base", "bertscore_xlmr_base"), ("Qwen2.5-7B judge", "qwen25_7b_judge"), ("Llama-3.1-8B judge", "llama31_8b_judge")]:
        r, f = VI.loc[mk], {"metric": mk}
        cells = [lab, num(lab, "mean score", r.mean_4887, 3, src=s5, lcol="mean_4887", flt=f,
                          note="judge rows: mean over the judge's own valid outputs on the 1-5 scale (file column mean_4887)" if "judge" in mk else "")]
        for k, nm in [("r_hum_4887", f"rho N={4887}"), ("r_hum_1500_qwen_sub", f"rho N={1500}"), ("r_hum_1462_llama_sub", f"rho N={1462}")]:
            if pd.notna(r[k]):
                cells.append(num(lab, nm, r[k], 3, src=s5, lcol=k, flt=f))
            else:
                rec(lab, nm, "--", "n/a", s5, "blank in the results file")
                cells.append("--")
        body.append(row(cells))
    a, v = VI.loc["asc_rouge1"], VI.loc["vi_rouge1"]
    cap = (
        f"The tokenizer changes the raw ROUGE-1 score by {cn('raw-score gap (ASCII minus accent-aware)', a.mean_4887 - v.mean_4887, 3, 'plain', 'L1281')} but its correlation with human judgment by "
        f"{cn('rho gain (accent-aware minus ASCII), full N', v.r_hum_4887 - a.r_hum_4887, 3, 'plain', 'L1278')}: accent-aware ROUGE-1 lowers the mean score "
        f"({cn('ASCII ROUGE-1 mean', a.mean_4887, 3, 'plain', 'L1250')} to {cn('accent-aware ROUGE-1 mean', v.mean_4887, 3, 'plain', 'L1234')}) and raises $\\rho$ "
        f"({cn('ASCII ROUGE-1 rho', a.r_hum_4887, 3, 'plain', 'L1251')} to {cn('accent-aware ROUGE-1 rho', v.r_hum_4887, 3, 'plain', 'L1235')}). "
        f"Metric rows: $\\rho$ with human judgment (mean of Q4 and Q5) on all {n_all} \\SEAHORSEVI summaries and on the two matched subsets. "
        f"Judge rows: mean score on the 1--5 scale and $\\rho$ on the judge's own matched subset ({n_q} outputs for Qwen2.5-7B, {n_l} valid parses for Llama-3.1-8B). "
        "No confidence intervals were computed, and the table does not claim that lexical metrics are better than neural metrics in general."
    )
    extra = "% Chair D18e: \\input from Appendix I (app:multilingual), no longer from section 8.1 (whose prose states the key numbers); file name kept.\n"
    return "tab5-vietnamese.tex", wrap("table", "@{}lcccc@{}", "\n".join(body), cap, "tab:vietnamese", tabcolsep="3.5pt", extra=extra)


# ============================================================================= Table 6
def table6():
    """Audit Card (chair D19c): column width, two columns; the section that shows the check is folded into the diagnostic cell as (\\S x)."""
    CUR["t"] = "Table 6"
    SRC = "user_outline.md section 8.2"
    SRC2 = "chair decision (Audit Card Shown-in column); section labels from outline.md"
    # The protocol-step reference of the former third column (\S\ref{sec:reliable} on five rows) is dropped (D19c: dropped if too wide); section 6 and 8.3 name the card.
    R = [("Label validity", "Collision audit, semantic error samples", "sec:noise"),
         ("Discrimination", "Within-reference sensitivity", "sec:aggregation"),
         ("Ranking validity", "Human-grounded metric agreement", "sec:calibration"),
         ("Stability", "Bootstrap, family-level analysis", "sec:noise"),
         ("Language artifacts", "Language-aware preprocessing", "sec:multilingual"),
         ("Annotation cost", "Human-only versus prediction-assisted estimation", "sec:calibration")]
    body = [row(["Check", "Recommended diagnostic (section)"]), r"\midrule"]
    for a, b, c in R:
        body.append(row([text(a, "Check", a, SRC), text(a, "Recommended diagnostic", b, SRC) + rf" (\S\ref{{{c}}})"]))
        TR.append(dict(t=CUR["t"], row=a, col="Shown in", printed=c, ref=SRC2, src="text", note="folded into the diagnostic cell as (S x)"))
    cap = "Audit Card: six checks and the section (\\S) that shows each. A checklist, not a validated instrument."
    extra = "% Chair D19c: column width, two columns; the protocol-step references of the former third column are dropped.\n"
    return "tab6-audit-card.tex", wrap("table", r"@{}lp{0.58\columnwidth}@{}", "\n".join(body), cap, "tab:audit-card", extra=extra)


# ============================================================================= main
NOTES = r"""
0. Chair D18 (early float fit): every main-body caption is at most 3 lines at its width (Table 1 is the exception, see 6a). Block C of Table 2 (matched estimand, X5) is now tabJ-matched.tex (Appendix J, tab:app-matched); the X7 block of Table 3 is tabG-judges-x7.tex (Appendix G, tab:app-judges-x7); the X8 rows of Table 4 are tabH-ppi-x8.tex (Appendix H, tab:app-ppi-x8); Table 5 (tab5-vietnamese.tex, tab:vietnamese) is input from Appendix I. Chair D19 (second fit step): Table 4 is n = 100 only at column width (the n = 20 group is tabH-ppi-n20.tex, Appendix H, tab:app-ppi-n20); the Audit Card is a column-width two-column table; Fig 3 (figures/fig3-offsets.tex, fig:offsets) is floated in Appendix E. Source files and caption details that left a caption are LaTeX comments at the top of each .tex file.
1. Table 2 height: 13-column `table*`, estimator-ablation block kept (B), block C moved (D18d). A further split proposal (2a = block A, 2b = block B) is a LaTeX comment at the top of tab2-aggregation.tex for S10.
2. Table 4 height: `table` (column width, D19a), 7 rows at n = 100 (the 9 pending X8 rows are in tabH-ppi-x8.tex; the n = 20 group with the two Llama-3.1-8B loss cells is tabH-ppi-n20.tex). When X8 arrives its rows may return here if pages allow (D18).
3. Table 2 block B (chair D2): unified paired cluster-bootstrap CIs are printed for MOCHA MC_all, RW-MC and Strat-RW-MC (L489, L490, L567, L568, L492, L493); X4 stays for MOCHA Strat-MC (no CI in any file), X11 for the four RoSE CIs. For MOCHA MC_all (point 0.872) this interval, [0.739, 0.916], differs from Table 1's independent-resampling interval, [0.732, 0.917]; since D18a the caption only says "paired bootstrap" and sections 3 and appendix E.4 state the conventions.
4. Table J (was Table 2 block C): the row RoSE Llama 3.3 fs (a negative DeltaMC case) is an addition to the brief; the within-source cells are X5 placeholders.
5. Table 2 DeltaMC for MOCHA Qwen3-30B zs (-0.257) mixes weighting and stratification (Strat-RW-MC against MC_all); since D18a the text says so (section 5.5: "where the collision weights also act"), not the caption.
6a. Table 1 caption is 4 lines at column width (not 3): D1 (both source files named) and D13 (resampling scheme named) leave no room to fit in 3 (measured in the S10 float pass: 4 lines; the finding is cut to one sentence of 77 characters).
6. Table 1 Scout fs and Scout zs print the same MC_inter point value (0.403) with different CIs (D12, likely coincidence). Their ledger rows stay marked CONFLICT; the trace carries a note, the table prints the values, and no caption text rests on the equality.
7. Table G (was the X7 block of Table 3): the API judges' exact model IDs are in its caption as `\tbd{exact model ID}` (a per-row ID does not fit the column width, and real IDs will be longer than the placeholder). The modal-score-share column is one column; per dataset or pooled is open (X7 spec).
8. Table 3 (existing judges; one row per benchmark and judge since D18) adds a parse-failure column (ledger L1193, L1204, L1215, L1226) beyond the brief; the N and rho cells are read from ppi_unified_all.csv.
9. Table 4: proxy-only RMSE is independent of n (checked in the CSV) and is repeated under each n group so bold is per budget. Ties are bold by printed value. The `Tuned` column is the power-tuned estimator (ppipp rows).
10. Table 5: six rows as in the outline chart; ROUGE-L rows exist (L1246, L1247, L1262, L1263) and are omitted. No bold, no intervals.
11. Table 6 is a column-width `table` since D19c (it was `table*`, outline.md section 6); two columns (check, diagnostic with the Shown-in section folded in as (S x)); the protocol-step references to sec:reliable of the former third column are dropped. The outline's found-here / cannot-tell column is not added.
"""

def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    made = []
    for fun in (table1, table2, table3, table4, table5, table6, tableG, tableH, tableH20, tableJ):
        name, tex = fun()
        (OUT / name).write_text(tex, encoding="utf-8", newline="\n")
        made.append(name)
    esc = lambda s: str(s).replace("|", "\\|")  # noqa: E731
    lines = ["# Table trace (written by paper/tables/make_tables.py; regenerated on every run)", "",
             "One row per printed number or pending cell. `Ref` = ledger ID (the printed value must equal the ledger value; checked at generation), "
             "backlog ID (pending cell, `\\tbdv`), or `n/a` / text source.", "",
             "| Table | Row | Column | Printed | Ref | Source ; filter ; column | Note |", "|---|---|---|---|---|---|---|"]
    lines += [f"| {t['t']} | {esc(t['row'])} | {esc(t['col'])} | {esc(t['printed'])} | {t['ref']} | {esc(t['src'])} | {esc(t['note'])} |" for t in TR]
    lines += ["", "## Notes for the chair", NOTES.rstrip(), "", "## Mismatches with the ledger", ""] + ([f"- {b}" for b in BAD] if BAD else ["None."])
    TRACE.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
    print("wrote", ", ".join(made), "and", TRACE.relative_to(ROOT), f"({len(TR)} trace rows)")
    for b in BAD:
        print("MISMATCH:", b)
    return 1 if BAD else 0


if __name__ == "__main__":
    sys.exit(main())
