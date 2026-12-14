"""Count what Table-1 row-drop keeps on MOCHA: rows dropped, references with no row left, references with one row left.

Row-drop (run_revision_diagnostics.run_unified_table1) drops EVERY row whose text is shared with another level of the
same reference (all members of each collision group). This script reports how many references survive with >= 1 and
>= 2 rows, so the paper can describe the estimator correctly (Review v2, item M-row-drop).

Run: uv run --project envs/eval-torch python -I scripts/count_rowdrop_coverage.py
Output: results/revision/extra_rowdrop_coverage.csv
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import run_revision_diagnostics as rd  # noqa: E402

from mcaudit.metrics import configs  # noqa: E402
from mcaudit.mocha import SETS  # noqa: E402
from mcaudit.store import E1_DIR, load_scores  # noqa: E402


def main() -> int:
    syn = pd.read_parquet(E1_DIR / "synthetic.parquet")
    scores = load_scores()
    keys = [k for _, _, k in configs() if k in scores]
    mocha, _ = rd.build_mocha(syn, scores, keys)
    rows = []
    for st, m in mocha.items():
        dup = np.asarray(m["dup"], dtype=bool)  # (n_ref, 6), True = row dropped by row-drop
        kept = (~dup).sum(axis=1)
        rows.append(
            {
                "set": st,
                "n_refs": int(dup.shape[0]),
                "rows_total": int(dup.size),
                "rows_dropped": int(dup.sum()),
                "refs_with_any_drop": int((dup.any(axis=1)).sum()),
                "refs_zero_rows_left": int((kept == 0).sum()),
                "refs_one_row_left": int((kept == 1).sum()),
                "refs_ge2_rows_left": int((kept >= 2).sum()),
            }
        )
    out = pd.DataFrame(rows)
    order = {s: i for i, s in enumerate(SETS)} if isinstance(SETS, (list, tuple)) else {}
    if order:
        out = out.sort_values("set", key=lambda c: c.map(order))
    path = rd.OUT_DIR / "extra_rowdrop_coverage.csv"
    out.to_csv(path, index=False)
    print(out.to_string(index=False))
    print(f"wrote {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
