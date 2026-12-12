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
    return 1.0 - SequenceMatcher(None, a, b).ratio()


def reference_diagnostics(df: pd.DataFrame) -> pd.DataFrame:
    """Compute per-(set, source_index) diagnostic features and reliability weights.

    Expected columns in `df`:
        - `source_index`: reference identifier
        - `level`: integer damage level (typically 0..5)
        - `prediction`: synthetic candidate string
        - `reference`: gold reference string (optional; if absent, `has_l0_eq_ref` is False)
        - `set`: generator/dataset identifier (optional; defaults to "default")

    Returns a DataFrame with one row per `(set, source_index)` containing:
        - `n_levels`: number of levels present (typically 6)
        - `n_unique_levels`: number of distinct prediction strings across levels
        - `n_exact_dup_pairs`: count of unordered level pairs (i < j) with pred[i] == pred[j]
        - `n_adj_collapses`: count of adjacent pairs (L_i, L_{i+1}) with identical predictions
        - `has_l0_eq_l5`: True if lowest-damage prediction equals highest-damage prediction
        - `has_l0_eq_ref`: True if lowest-damage prediction equals reference verbatim
        - `has_any_eq_ref`: True if any level prediction equals reference verbatim
        - `mean_adj_edit_ratio`: mean normalized SequenceMatcher edit distance across adjacent levels
        - `w_clean`: binary clean indicator (1.0 if n_exact_dup_pairs == 0 else 0.0)
        - `w_dup`: pair-collision reliability weight in [0, 1], 1 - n_exact_dup_pairs / max_pairs
        - `w_rel`: combined continuous reliability weight in [0, 1]:
            0.0 if n_unique_levels <= 1 else w_dup * (0.5 + 0.5 * mean_adj_edit_ratio)
    """
    has_set = "set" in df.columns
    has_ref = "reference" in df.columns
    work = df if has_set else df.assign(set="default")

    rows: list[dict] = []
    for (set_name, src_idx), g in work.groupby(["set", "source_index"], sort=False):
        g_sorted = g.sort_values("level")
        levels = g_sorted["level"].to_numpy()
        preds = [("" if pd.isna(t) else str(t)) for t in g_sorted["prediction"].tolist()]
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
        has_l0_eq_l5 = bool(n_levels >= 2 and preds[0] == preds[-1])
        has_l0_eq_ref = bool(has_ref and n_levels >= 1 and preds[0] == ref_str)
        has_any_eq_ref = bool(has_ref and any(p == ref_str for p in preds))

        if n_levels >= 2:
            adj_dists = [_norm_edit_distance(a, b) for a, b in zip(preds[:-1], preds[1:])]
            mean_adj_edit = float(np.mean(adj_dists))
        else:
            mean_adj_edit = 0.0

        w_clean = 1.0 if n_exact_dup_pairs == 0 else 0.0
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
            }
        )
    return pd.DataFrame(rows)
