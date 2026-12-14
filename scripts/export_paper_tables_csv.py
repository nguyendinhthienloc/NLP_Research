"""Export every LaTeX tabular in paper/ to a CSV file (best effort, for reading).

Output: paper/tables_csv/<label>.csv, one file per table, plus index.csv with
table number, label, source file, row count and a short caption.

Notes:
- Macros such as \\GenQwen{} are written as their plain name (GenQwen).
- Math is stripped to its text; \\% becomes %; subscripts become plain text.
- \\multicolumn spans put the text in the first cell and leave the rest empty.
- Check the CSVs against the PDF before quoting any number.
"""
import csv
import re
from pathlib import Path

PAPER = Path(__file__).resolve().parents[1] / "paper"
OUT = PAPER / "tables_csv"

TABLE_RE = re.compile(r"\\begin\{table\*?\}(.*?)\\end\{table\*?\}", re.S)
MACROS = {
    "MCall": "MC_all", "MCfilt": "MC_filt", "MCinter": "MC_inter", "MCrow": "MC_row",
    "RWMC": "RW-MC", "SRWMC": "Strat-RW-MC", "SMC": "Strat-MC", "rsyn": "r_syn",
    "rhum": "r_hum", "Delta": "Delta", "rho": "rho", "alpha": "alpha", "MC": "MC",
    "Strat": "Strat", "DHP": "DHP", "Dual": "Dual",
}
RULES = {"toprule", "midrule", "bottomrule", "hline"}


def read_group(s, i):
    """s[i] == '{'. Return (content, index after closing brace)."""
    depth, j = 0, i
    while j < len(s):
        if s[j] == "\\" and j + 1 < len(s):
            j += 2
            continue
        if s[j] == "{":
            depth += 1
        elif s[j] == "}":
            depth -= 1
            if depth == 0:
                return s[i + 1:j], j + 1
        j += 1
    return s[i + 1:], len(s)


def skip_spaces(s, i):
    while i < len(s) and s[i] in " \t\n":
        i += 1
    return i


def tabular_body(block):
    """Return the text between \\begin{tabular}{spec} and \\end{tabular}."""
    m = re.search(r"\\begin\{tabular\}", block)
    if not m:
        return None
    i = skip_spaces(block, m.end())
    if i < len(block) and block[i] == "{":
        _, i = read_group(block, i)  # column spec, may contain nested braces
    end = block.find("\\end{tabular}", i)
    return block[i:end] if end != -1 else block[i:]


def latex_to_text(s):
    """Plain-text version of one cell's LaTeX."""
    s = re.sub(r"(?<!\\)%.*", "", s)  # comments
    s = re.sub(r"\\(toprule|midrule|bottomrule|hline)\b", "", s)
    s = re.sub(r"\\cmidrule(\([^)]*\))?\{[^}]*\}", "", s)
    s = re.sub(r"\\(shortstack|textbf|textit|emph|texttt|mathrm|text|rm|textsc)\s*\{", "{", s)
    s = re.sub(r"\\\\", " ", s)            # line break inside a cell
    s = re.sub(r"\\(%|&|#|_)", r"\1", s)   # escaped symbols
    s = re.sub(r"\\,|\\;|\\!|\\ |~", " ", s)
    s = re.sub(r"_\{([^{}]*)\}", r"_\1", s)
    s = re.sub(r"\^\{?\*\}?", "*", s)      # ^* significance marker
    s = re.sub(r"\\textasciitilde|\\approx", "~", s)
    s = re.sub(r"\\(le|leq)\b\s*", "<=", s)
    s = re.sub(r"\\(ge|geq)\b\s*", ">=", s)
    s = re.sub(r"\\hspace\{[^}]*\}", "", s)
    for k, v in MACROS.items():
        s = re.sub(r"\\" + k + r"(?![A-Za-z])\s*", v + " ", s)
    s = re.sub(r"\\(\w+)\{\}", r"\1", s)  # \GenQwen{} -> GenQwen
    s = re.sub(r"\\(\w+)", "", s)         # any remaining command name
    s = s.replace("$", "").replace("{", "").replace("}", "").replace("~", " ")
    s = s.replace("-", "-")
    return re.sub(r"\s+", " ", s).strip()


def split_cells(row):
    """Split a row on & at top level only (ignore & inside braces)."""
    cells, cur, depth, j = [], [], 0, 0
    while j < len(row):
        ch = row[j]
        if ch == "\\" and j + 1 < len(row):
            cur.append(row[j:j + 2])
            j += 2
            continue
        if ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
        if ch == "&" and depth == 0:
            cells.append("".join(cur))
            cur = []
        else:
            cur.append(ch)
        j += 1
    cells.append("".join(cur))
    return cells


def parse_cell(raw):
    """Return list of output cells for one raw cell (expands \\multicolumn)."""
    raw = raw.strip()
    m = re.match(r"\\multicolumn\s*\{(\d+)\}", raw)
    if m:
        span = int(m.group(1))
        i = skip_spaces(raw, m.end())
        if raw[i] == "{":
            _, i = read_group(raw, i)  # alignment spec
        i = skip_spaces(raw, i)
        content, _ = read_group(raw, i)
        return [latex_to_text(content)] + [""] * (span - 1)
    return [latex_to_text(raw)]


def split_rows(body):
    body = re.sub(r"(?<!\\)%.*", "", body)
    body = re.sub(r"\\(toprule|midrule|bottomrule|hline)\b", "", body)
    body = re.sub(r"\\cmidrule(\([^)]*\))?\{[^}]*\}", "", body)
    rows, cur, depth, j = [], "", 0, 0
    while j < len(body):
        if body[j] == "\\" and j + 1 < len(body):
            if body[j + 1] == "\\":  # row break at brace depth 0 only
                if depth == 0:
                    rows.append(cur)
                    cur = ""
                else:
                    cur += "\\\\"
                j += 2
                continue
            cur += body[j:j + 2]
            j += 2
            continue
        if body[j] == "{":
            depth += 1
        elif body[j] == "}":
            depth -= 1
        cur += body[j]
        j += 1
    if cur.strip():
        rows.append(cur)
    out = []
    for r in rows:
        cells = []
        for c in split_cells(r):
            cells.extend(parse_cell(c))
        if any(x for x in cells):
            out.append(cells)
    return out


def caption_of(block):
    m = re.search(r"\\caption\{", block)
    if not m:
        return ""
    content, _ = read_group(block, m.end() - 1)
    return latex_to_text(content)[:240]


def main():
    OUT.mkdir(exist_ok=True)
    index = []
    n = 0
    for tex in sorted(PAPER.rglob("*.tex")):
        if "build" in tex.parts or "tables_csv" in tex.parts:
            continue
        text = tex.read_text(encoding="utf-8", errors="replace")
        for block in TABLE_RE.findall(text):
            body = tabular_body(block)
            if body is None:
                continue
            n += 1
            lab = re.search(r"\\label\{([^}]+)\}", block)
            label = lab.group(1) if lab else f"table-{n}"
            rows = split_rows(body)
            name = re.sub(r"[^A-Za-z0-9_-]+", "_", label) + ".csv"
            with open(OUT / name, "w", newline="", encoding="utf-8") as f:
                csv.writer(f).writerows(rows)
            index.append([n, label, tex.relative_to(PAPER).as_posix(), len(rows), caption_of(block), name])
    with open(OUT / "index.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["n", "label", "source", "rows", "caption", "file"])
        w.writerows(index)
    print(f"wrote {n} tables to {OUT}")


if __name__ == "__main__":
    main()
