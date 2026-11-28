"""Correlations, meta-correlation (MC) and the paired bootstrap (protocol: Statistical analysis plan).

Shapes used throughout, per synthetic set:
    S      (N_ref, 6, K)  metric scores, levels in order 0..5 along axis 1
    L      (N_ref, 6)     damage levels (0..5)
    clean  (N_ref,)       True if the reference has no collision (primary rule)
    dup    (N_ref, 6)     True if the item's text equals another level's text of the same reference
Human side:
    H      (N_h, K)       metric scores of human-rated candidates
    h      (N_h,)         human scores
    unit   (N_h,)         resampling unit id (one unique reference/question/context)
"""
from __future__ import annotations

import numpy as np
from scipy.stats import rankdata, spearmanr


def spearman_cols(X: np.ndarray, y: np.ndarray) -> np.ndarray:
    """Spearman (average ranks) between each column of X (n, K) and y (n,). NaN if constant."""
    RX = rankdata(X, axis=0)
    ry = rankdata(y)
    RX = RX - RX.mean(axis=0)
    ry = ry - ry.mean()
    den = np.sqrt((RX**2).sum(axis=0) * (ry**2).sum())
    with np.errstate(invalid="ignore", divide="ignore"):
        r = (ry @ RX) / den
    r[den == 0] = np.nan
    return r


def r_syn_pooled(S: np.ndarray, L: np.ndarray, item_mask: np.ndarray | None = None) -> np.ndarray:
    X = S.reshape(-1, S.shape[-1])
    y = -L.reshape(-1).astype(float)
    if item_mask is not None:
        keep = item_mask.reshape(-1)
        X, y = X[keep], y[keep]
    return spearman_cols(X, y)


def r_syn_stratified(S: np.ndarray, L: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Mean per-reference Spearman; a reference where the metric is constant counts as 0.

    Returns (stratified r_syn per config, share of constant-score references per config).
    """
    R = rankdata(S, axis=1) - 3.5  # ranks within each reference; mean rank of 6 items = 3.5
    ry = rankdata(-L.astype(float), axis=1) - 3.5
    num = np.einsum("nik,ni->nk", R, ry)
    den = np.sqrt((R**2).sum(axis=1) * (ry**2).sum(axis=1)[:, None])
    constant = den == 0
    with np.errstate(invalid="ignore", divide="ignore"):
        rho = np.where(constant, 0.0, num / np.where(constant, 1.0, den))
    return rho.mean(axis=0), constant.mean(axis=0)


def meta_correlation(r_syn: np.ndarray, r_hum: np.ndarray) -> float:
    """MC = Spearman over configs between r_syn and r_hum, skipping configs that are NaN on either side."""
    ok = ~(np.isnan(r_syn) | np.isnan(r_hum))
    if ok.sum() < 3:
        return float("nan")
    return float(spearmanr(r_syn[ok], r_hum[ok])[0])


def family_level(values: np.ndarray, families: list[str]) -> tuple[np.ndarray, list[str]]:
    """Average a per-config vector within each family (descriptive analysis only)."""
    fams = list(dict.fromkeys(families))
    arr = np.array(families)
    return np.array([np.nanmean(values[arr == f]) for f in fams]), fams


def _unit_index(unit: np.ndarray):
    order = np.argsort(unit, kind="stable")
    u_sorted = unit[order]
    starts = np.flatnonzero(np.r_[True, u_sorted[1:] != u_sorted[:-1]])
    lengths = np.diff(np.r_[starts, len(u_sorted)])
    return order, starts, lengths


def _rows_for_units(order, starts, lengths, picked):
    s, l = starts[picked], lengths[picked]
    offs = np.repeat(s - np.cumsum(np.r_[0, l[:-1]]), l)
    return order[np.arange(l.sum()) + offs]


def bootstrap(sets: dict[str, dict], H: np.ndarray, h: np.ndarray, unit: np.ndarray,
              B: int, seed: int) -> dict[str, dict[str, np.ndarray]]:
    """Paired bootstrap of MC for variants all / filtered / rowdrop in every set.

    Each replicate resamples synthetic references (per set) and, independently, human units once;
    the same resample is used for every config and every variant, so delta-MC is paired.
    Returns {set: {"all": (B,), "filtered": (B,), "rowdrop": (B,)}}.
    """
    rng = np.random.default_rng(seed)
    order, starts, lengths = _unit_index(unit)
    n_units = len(starts)
    out = {name: {v: np.empty(B) for v in ("all", "filtered", "rowdrop")} for name in sets}
    for b in range(B):
        rows = _rows_for_units(order, starts, lengths, rng.integers(0, n_units, n_units))
        r_hum = spearman_cols(H[rows], h[rows])
        for name, d in sets.items():
            n = d["S"].shape[0]
            idx = rng.integers(0, n, n)
            S, L, clean, dup = d["S"][idx], d["L"][idx], d["clean"][idx], d["dup"][idx]
            out[name]["all"][b] = meta_correlation(r_syn_pooled(S, L), r_hum)
            out[name]["filtered"][b] = meta_correlation(r_syn_pooled(S[clean], L[clean]), r_hum)
            out[name]["rowdrop"][b] = meta_correlation(r_syn_pooled(S, L, ~dup), r_hum)
    return out


def percentile_ci(x: np.ndarray, level: float) -> tuple[float, float]:
    x = x[~np.isnan(x)]
    a = (1 - level) / 2
    return float(np.quantile(x, a)), float(np.quantile(x, 1 - a))


def h2_outcome(delta_ci90: tuple[float, float], delta_point: float, margin: float) -> str:
    """Protocol H2: equivalent / different / inconclusive, from the 90% CI of delta-MC."""
    lo, hi = delta_ci90
    if -margin < lo and hi < margin:
        return "equivalent"
    if (lo > 0 or hi < 0) and abs(delta_point) > margin:
        return "different"
    return "inconclusive"
