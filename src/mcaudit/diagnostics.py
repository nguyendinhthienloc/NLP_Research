"""Per-reference synthetic perturbation diagnostics and continuous reliability weights.

Computes exact collision counts, adjacent-level collapse counts, boundary checks
(L0 == L5, L0 == Reference), adjacent edit-distance diversity, and continuous
reliability weights w_i in [0, 1] per (set, source_index).
"""
from __future__ import annotations

from difflib import SequenceMatcher
import itertools

import numpy as np
import pandas as pd


def _norm_edit_distance(a: str, b: str) -> float:
    """Normalized edit distance in [0, 1]: 0.0 for identical strings, 1.0 for disjoint."""
    if a == b:
        return 0.0
    if not a and not b:
        return 0.0
    return 1.0 - SequenceMatcher(None, a, b, autojunk=False).ratio()


def reference_diagnostics(df: pd.DataFrame, alpha: float = 2.0) -> pd.DataFrame:
    """Compute per-(set, source_index) diagnostic features and reliability weights.

    Includes `w_exp = exp(-alpha * n_exact_dup_pairs)` strictly in (0, 1] (primary),
    alongside `w_clean`, `w_dup`, and `w_rel` for ablations.
    """
    cols = [
        "set", "source_index", "n_levels", "n_unique_levels", "n_exact_dup_pairs",
        "n_adj_collapses", "has_l0_eq_l5", "has_l0_eq_ref", "has_any_eq_ref",
        "mean_adj_edit_ratio", "w_clean", "w_dup", "w_rel", "w_exp",
    ]
    if df.empty:
        return pd.DataFrame(columns=cols)

    has_set = "set" in df.columns
    has_ref = "reference" in df.columns
    work = df if has_set else df.assign(set="default")

    rows: list[dict] = []
    for (set_name, src_idx), g in work.groupby(["set", "source_index"], sort=False):
        g_sorted = g.sort_values("level")
        levels = g_sorted["level"].to_numpy()
        raw_preds = g_sorted["prediction"].tolist()
        preds = [("" if pd.isna(t) else str(t)) for t in raw_preds]
        by_level = dict(zip(levels.tolist(), preds))
        ref_str = ""
        if has_ref:
            r0 = g_sorted["reference"].iloc[0]
            ref_str = "" if pd.isna(r0) else str(r0)

        n_levels = len(levels)
        n_unique = len(set(preds))
        max_pairs = n_levels * (n_levels - 1) // 2
        n_exact_dup_pairs = sum(
            1 for a, b in itertools.combinations(preds, 2) if a == b
        )
        n_adj_collapses = sum(
            1 for a, b in zip(preds[:-1], preds[1:]) if a == b
        )
        lo_lv, hi_lv = int(levels[0]), int(levels[-1])
        has_l0_eq_l5 = bool(n_levels >= 2 and by_level[lo_lv] == by_level[hi_lv])
        has_l0_eq_ref = bool(has_ref and n_levels >= 1 and by_level[lo_lv] == ref_str)
        has_any_eq_ref = bool(has_ref and any(p == ref_str for p in preds))

        if n_levels >= 2:
            adj_dists = [_norm_edit_distance(a, b) for a, b in zip(preds[:-1], preds[1:])]
            mean_adj_edit = float(np.mean(adj_dists))
        else:
            mean_adj_edit = 0.0

        w_clean = 1.0 if n_exact_dup_pairs == 0 else 0.0
        w_exp = float(np.exp(-float(alpha) * float(n_exact_dup_pairs)))
        if n_unique <= 1 or max_pairs == 0:
            w_dup = 0.0
            w_rel = 0.0
        else:
            w_dup = float(1.0 - n_exact_dup_pairs / float(max_pairs))
            w_rel = float(w_dup * (0.5 + 0.5 * mean_adj_edit))

        rows.append(
            {
                "set": set_name,
                "source_index": src_idx,
                "n_levels": n_levels,
                "n_unique_levels": n_unique,
                "n_exact_dup_pairs": n_exact_dup_pairs,
                "n_adj_collapses": n_adj_collapses,
                "has_l0_eq_l5": has_l0_eq_l5,
                "has_l0_eq_ref": has_l0_eq_ref,
                "has_any_eq_ref": has_any_eq_ref,
                "mean_adj_edit_ratio": mean_adj_edit,
                "w_clean": w_clean,
                "w_dup": w_dup,
                "w_rel": w_rel,
                "w_exp": w_exp,
            }
        )
    return pd.DataFrame(rows)
