"""Reliability-Weighted Meta-Correlation (RW-MC), Family-MC, DHP Discernment,
and Dual-Perspective Local Accuracy estimators.

Shapes used throughout:
    S            (N_ref, M, K)  metric scores, M levels (typically 6: 0..5) along axis 1
    L            (N_ref, M)     damage levels (0..5; lower = higher quality)
    ref_weights  (N_ref,)       non-negative reliability weight per reference
    r_hum        (K,)           human correlation per metric config
"""
from __future__ import annotations

import numpy as np
from scipy.stats import norm, rankdata, spearmanr, wilcoxon

from . import stats


def _weighted_avg_ranks_1d(x: np.ndarray, w: np.ndarray) -> np.ndarray:
    """Exact weighted average ranks for a 1D array `x` with positive weights `w`.

    When `w` is uniform, this equals `scipy.stats.rankdata(x, method='average') - 0.5`,
    yielding identical weighted Pearson correlation to unweighted Spearman.
    """
    n = x.shape[0]
    order = np.argsort(x, kind="quicksort")
    xs = x[order]
    ws = w[order]
    cum_w = np.cumsum(ws)

    is_start = np.empty(n, dtype=bool)
    is_start[0] = True
    is_start[1:] = xs[1:] != xs[:-1]
    starts = np.flatnonzero(is_start)
    ends = np.empty_like(starts)
    ends[:-1] = starts[1:] - 1
    ends[-1] = n - 1

    w_before = np.zeros(starts.shape[0], dtype=float)
    if starts.shape[0] > 1:
        w_before[1:] = cum_w[starts[1:] - 1]
    w_end = cum_w[ends]
    mid = 0.5 * (w_before + w_end)
    ranks_sorted = np.repeat(mid, ends - starts + 1)

    ranks = np.empty(n, dtype=float)
    ranks[order] = ranks_sorted
    return ranks


def weighted_spearman_cols(X: np.ndarray, y: np.ndarray, w: np.ndarray) -> np.ndarray:
    """Weighted Spearman correlation between each column of X (n, K) and y (n,).

    Uses weighted average ranks followed by weighted Pearson correlation.
    Items with weight <= 0 are excluded. Returns NaN for constant columns.
    """
    w = np.asarray(w, dtype=float)
    keep = w > 0.0
    if keep.sum() < 2:
        return np.full(X.shape[1], np.nan, dtype=float)

    Xk = X[keep]
    yk = y[keep]
    wk = w[keep]
    W = float(wk.sum())
    if W <= 0.0 or not np.all(np.isfinite(yk)) or float(np.ptp(yk)) == 0.0:
        return np.full(X.shape[1], np.nan, dtype=float)

    n, K = Xk.shape
    ry = _weighted_avg_ranks_1d(yk, wk)
    my = float((wk * ry).sum() / W)
    dy = ry - my
    vy = float((wk * (dy * dy)).sum())
    if vy <= 0.0:
        return np.full(K, np.nan, dtype=float)

    out = np.full(K, np.nan, dtype=float)
    for k in range(K):
        col = Xk[:, k]
        if not np.all(np.isfinite(col)) or float(np.ptp(col)) == 0.0:
            continue
        rx = _weighted_avg_ranks_1d(col, wk)
        mx = float((wk * rx).sum() / W)
        dx = rx - mx
        vx = float((wk * (dx * dx)).sum())
        if vx > 0.0:
            out[k] = float((wk * dy * dx).sum()) / np.sqrt(vx * vy)
    return out


def _presort_1d(x: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray, bool]:
    """Precompute sort order and tie-group boundaries for fast repeated weighted ranking."""
    n = x.shape[0]
    order = np.argsort(x, kind="quicksort")
    xs = x[order]
    is_start = np.empty(n, dtype=bool)
    is_start[0] = True
    is_start[1:] = xs[1:] != xs[:-1]
    starts = np.flatnonzero(is_start)
    if starts.shape[0] == n:
        return order, starts, starts, np.ones(n, dtype=np.intp), False
    ends = np.empty_like(starts)
    ends[:-1] = starts[1:] - 1
    ends[-1] = n - 1
    lens = ends - starts + 1
    return order, starts, ends, lens, True


class PreSortedWeightedSpearman:
    """Exact weighted Spearman for fixed (X, y) across many weight vectors (e.g., bootstrap).

    Pre-sorts each column once, turning each bootstrap replicate from O(K * n log n)
    sorting into O(K * n) cumulative sums with mathematically identical output (<= 1e-12).
    """

    def __init__(self, X: np.ndarray, y: np.ndarray) -> None:
        self.n, self.K = X.shape
        self._y = np.asarray(y, dtype=float)
        self._X = np.asarray(X, dtype=float)
        self._y_spec = _presort_1d(self._y)
        self._x_specs = [_presort_1d(self._X[:, k]) for k in range(self.K)]

    @staticmethod
    def _ranks_sorted(w_s: np.ndarray, starts: np.ndarray, ends: np.ndarray,
                      lens: np.ndarray, has_ties: bool) -> np.ndarray:
        cum_w = np.cumsum(w_s)
        if not has_ties:
            return cum_w - 0.5 * w_s
        w_before = np.zeros(starts.shape[0], dtype=float)
        if starts.shape[0] > 1:
            w_before[1:] = cum_w[starts[1:] - 1]
        mid = 0.5 * (w_before + cum_w[ends])
        return np.repeat(mid, lens)

    def corr(self, w: np.ndarray) -> np.ndarray:
        w = np.asarray(w, dtype=float)
        if np.any(w < 0.0):
            raise ValueError("weights must be non-negative")
        W = float(w.sum())
        pos = w > 0.0
        if W <= 0.0 or pos.sum() < 2 or not np.all(np.isfinite(self._y[pos])) or float(np.ptp(self._y[pos])) == 0.0:
            return np.full(self.K, np.nan, dtype=float)

        y_ord, y_st, y_en, y_ln, y_ties = self._y_spec
        wy = w[y_ord]
        ry_s = self._ranks_sorted(wy, y_st, y_en, y_ln, y_ties)
        ry = np.empty(self.n, dtype=float)
        ry[y_ord] = ry_s
        my = float((w * ry).sum() / W)
        dy = ry - my
        vy = float((w * (dy * dy)).sum())
        if vy <= 0.0:
            return np.full(self.K, np.nan, dtype=float)
        w_dy = w * dy

        out = np.full(self.K, np.nan, dtype=float)
        for k, (ord_k, st_k, en_k, ln_k, ties_k) in enumerate(self._x_specs):
            col_pos = self._X[pos, k]
            if not np.all(np.isfinite(col_pos)) or float(np.ptp(col_pos)) == 0.0:
                continue
            ws = w[ord_k]
            rx_s = self._ranks_sorted(ws, st_k, en_k, ln_k, ties_k)
            mx = float((ws * rx_s).sum() / W)
            dx_s = rx_s - mx
            vx = float((ws * (dx_s * dx_s)).sum())
            if vx > 0.0:
                cov = float((w_dy[ord_k] * dx_s).sum())
                out[k] = cov / np.sqrt(vx * vy)
        return out


def rw_r_syn(S: np.ndarray, L: np.ndarray, ref_weights: np.ndarray) -> np.ndarray:
    """Reliability-weighted pooled r_syn per config across all (reference, level) items."""
    n_ref, n_lv, K = S.shape
    w_items = np.repeat(np.asarray(ref_weights, dtype=float), n_lv)
    X = S.reshape(n_ref * n_lv, K)
    y = -L.reshape(n_ref * n_lv).astype(float)
    return weighted_spearman_cols(X, y, w_items)


def rw_mc(S: np.ndarray, L: np.ndarray, ref_weights: np.ndarray, r_hum: np.ndarray) -> float:
    """Reliability-Weighted Meta-Correlation (RW-MC) across all K configs."""
    return stats.meta_correlation(rw_r_syn(S, L, ref_weights), r_hum)


def per_ref_spearman(S: np.ndarray, L: np.ndarray) -> np.ndarray:
    """Per-reference Spearman (N_ref, K) between S[i, :, k] and -L[i, :].

    Uses dynamic centering (safe for any number of levels M >= 2). References where
    a metric is constant contribute 0.0 so sparse metrics are not inflated.
    """
    R = rankdata(S, axis=1)
    R = R - R.mean(axis=1, keepdims=True)
    ry = rankdata(-L.astype(float), axis=1)
    ry = ry - ry.mean(axis=1, keepdims=True)
    num = np.einsum("nik,ni->nk", R, ry)
    den = np.sqrt((R * R).sum(axis=1) * (ry * ry).sum(axis=1)[:, None])
    const = (den == 0.0) | (~np.isfinite(den))
    with np.errstate(invalid="ignore", divide="ignore"):
        rho = np.where(const, 0.0, num / np.where(const, 1.0, den))
    return rho


def stratified_rw_r_syn(S: np.ndarray, L: np.ndarray, ref_weights: np.ndarray) -> np.ndarray:
    """Stratified Reliability-Weighted r_syn: weighted mean of per-reference Spearman."""
    w = np.asarray(ref_weights, dtype=float)
    W = float(w.sum())
    if W <= 0.0:
        return np.full(S.shape[-1], np.nan, dtype=float)
    rho = per_ref_spearman(S, L)
    return (w[:, None] * rho).sum(axis=0) / W


def stratified_rw_mc(S: np.ndarray, L: np.ndarray, ref_weights: np.ndarray, r_hum: np.ndarray) -> float:
    """Stratified Reliability-Weighted Meta-Correlation (Stratified RW-MC)."""
    return stats.meta_correlation(stratified_rw_r_syn(S, L, ref_weights), r_hum)


def family_mc(r_syn: np.ndarray, r_hum: np.ndarray, families: list[str]) -> float:
    """Family-level MC: average r_syn and r_hum within each metric family before Spearman."""
    fam_syn, _ = stats.family_level(r_syn, families)
    fam_hum, _ = stats.family_level(r_hum, families)
    return stats.meta_correlation(fam_syn, fam_hum)


def bootstrap_rw_and_family(
    sets: dict[str, dict],
    H: np.ndarray,
    h: np.ndarray,
    unit: np.ndarray,
    families: list[str],
    B: int = 1000,
    seed: int = 20261204,
    weight_key: str = "w_exp",
    paired_sets: bool = True,
) -> dict[str, dict[str, np.ndarray]]:
    """Paired cluster bootstrap for MC_all, MC_filtered, RW-MC (primary `weight_key`),
    Stratified RW-MC, and all 7-family Family-MC counterparts.

    When `paired_sets=True` and all sets share the same `n_ref`, a single reference
    resample is shared across generators so cross-generator differences are also paired.
    """
    rng = np.random.default_rng(seed)
    u_codes, u_inv = np.unique(unit, return_inverse=True)
    n_units = len(u_codes)
    hum_pre = PreSortedWeightedSpearman(H, h)

    syn_pre: dict[str, tuple[PreSortedWeightedSpearman, np.ndarray, int, int, np.ndarray, np.ndarray]] = {}
    n_refs_seen: set[int] = set()
    for name, d in sets.items():
        n_ref, n_lv, K = d["S"].shape
        n_refs_seen.add(n_ref)
        pre = PreSortedWeightedSpearman(
            d["S"].reshape(n_ref * n_lv, K),
            -d["L"].reshape(n_ref * n_lv).astype(float),
        )
        rho_ref = per_ref_spearman(d["S"], d["L"])
        w_prim = d[weight_key].astype(float) if weight_key in d else d["w_rel"].astype(float)
        syn_pre[name] = (pre, rho_ref, n_ref, n_lv, d["clean"].astype(float), w_prim)

    share_ref = paired_sets and len(n_refs_seen) == 1
    shared_n_ref = next(iter(n_refs_seen)) if share_ref else 0

    variants = (
        "mc_all", "mc_filtered", "mc_rw", "mc_strat_rw",
        "fam_all", "fam_filtered", "fam_rw", "fam_strat_rw",
    )
    out = {name: {v: np.empty(B, dtype=float) for v in variants} for name in sets}

    for b in range(B):
        u_counts = np.bincount(rng.integers(0, n_units, n_units), minlength=n_units).astype(float)
        w_h = u_counts[u_inv]
        r_hum = hum_pre.corr(w_h)
        fam_hum, _ = stats.family_level(r_hum, families)
        c_shared = (
            np.bincount(rng.integers(0, shared_n_ref, shared_n_ref), minlength=shared_n_ref).astype(float)
            if share_ref else None
        )

        for name, (pre, rho_ref, n_ref, n_lv, clean_f, w_prim) in syn_pre.items():
            c_ref = c_shared if c_shared is not None else np.bincount(rng.integers(0, n_ref, n_ref), minlength=n_ref).astype(float)
            w_eff = c_ref * w_prim
            W_eff = float(w_eff.sum())

            rs_all = pre.corr(np.repeat(c_ref, n_lv))
            rs_filt = pre.corr(np.repeat(c_ref * clean_f, n_lv))
            rs_rw = pre.corr(np.repeat(w_eff, n_lv))
            rs_srw = ((w_eff[:, None] * rho_ref).sum(axis=0) / W_eff) if W_eff > 0.0 else np.full(rho_ref.shape[1], np.nan)

            out[name]["mc_all"][b] = stats.meta_correlation(rs_all, r_hum)
            out[name]["mc_filtered"][b] = stats.meta_correlation(rs_filt, r_hum)
            out[name]["mc_rw"][b] = stats.meta_correlation(rs_rw, r_hum)
            out[name]["mc_strat_rw"][b] = stats.meta_correlation(rs_srw, r_hum)

            out[name]["fam_all"][b] = stats.meta_correlation(stats.family_level(rs_all, families)[0], fam_hum)
            out[name]["fam_filtered"][b] = stats.meta_correlation(stats.family_level(rs_filt, families)[0], fam_hum)
            out[name]["fam_rw"][b] = stats.meta_correlation(stats.family_level(rs_rw, families)[0], fam_hum)
            out[name]["fam_strat_rw"][b] = stats.meta_correlation(stats.family_level(rs_srw, families)[0], fam_hum)
    return out


def _weighted_wilcoxon_greater(diff: np.ndarray, w: np.ndarray) -> tuple[float, float]:
    """One-sided weighted signed-rank test (H1: diff > 0) and weighted standardized effect size.

    Returns (p_value, effect_size) where effect_size = weighted_mean(diff) / weighted_std(diff).
    """
    keep = w > 0.0
    if keep.sum() < 2:
        return 1.0, 0.0
    d = diff[keep]
    wk = w[keep]
    W = float(wk.sum())
    if W <= 0.0:
        return 1.0, 0.0

    w_mean = float((wk * d).sum() / W)
    w_var = float((wk * ((d - w_mean) ** 2)).sum() / W)
    eff = w_mean / np.sqrt(w_var) if w_var > 0.0 else 0.0

    nz = d != 0.0
    if nz.sum() < 2:
        return 1.0, eff
    dnz = d[nz]
    wnz = wk[nz]
    # Normalize weights to mean 1 and add +0.5 so uniform weights match standard Wilcoxon ranks 1..n
    wnz_norm = wnz * (float(wnz.size) / float(wnz.sum()))
    ranks = _weighted_avg_ranks_1d(np.abs(dnz), wnz_norm) + 0.5
    wr = wnz_norm * ranks
    t_pos = float(wr[dnz > 0.0].sum())
    e_t = 0.5 * float(wr.sum())
    var_t = 0.25 * float((wr * wr).sum())
    if var_t <= 0.0:
        return 1.0, eff
    z = (t_pos - e_t) / np.sqrt(var_t)
    p = float(norm.sf(z))
    return p, eff


def _unweighted_wilcoxon_greater(diff: np.ndarray) -> tuple[float, float]:
    """One-sided Wilcoxon signed-rank test (H1: diff > 0) and standardized effect size."""
    std = float(np.std(diff))
    eff = float(np.mean(diff) / std) if std > 0.0 else 0.0
    nz = diff[diff != 0.0]
    if nz.size < 2:
        return 1.0, eff
    try:
        res = wilcoxon(nz, alternative="greater", zero_method="wilcox")
        p = float(res.pvalue)
    except ValueError:
        p = 1.0
    return p, eff


def _sort_by_level(S: np.ndarray, L: np.ndarray) -> np.ndarray:
    """Sort S (N_ref, M, K) along axis 1 by ascending damage level L (N_ref, M)."""
    n_ref, n_lv, K = S.shape
    if n_lv < 2:
        raise ValueError("Need at least 2 damage levels")
    if L.shape != (n_ref, n_lv):
        raise ValueError(f"L shape {L.shape} does not match S[:2] {(n_ref, n_lv)}")
    order = np.argsort(L, axis=1, kind="stable")
    if np.all(order == np.arange(n_lv)[None, :]):
        return S
    return np.take_along_axis(S, order[:, :, None], axis=1)


def dhp_discernment(
    S: np.ndarray,
    L: np.ndarray,
    ref_weights: np.ndarray | None = None,
    alpha: float = 0.05,
    r_hum: np.ndarray | None = None,
) -> dict[str, np.ndarray | float]:
    """DHP-style statistical discernment across adjacent and all ordered level pairs."""
    S = _sort_by_level(S, L)
    _, n_lv, K = S.shape
    adj_pairs = [(i, i + 1) for i in range(n_lv - 1)]
    all_pairs = [(i, j) for i in range(n_lv) for j in range(i + 1, n_lv)]

    sig_frac_adj = np.empty(K, dtype=float)
    sig_frac_all = np.empty(K, dtype=float)
    mean_eff_adj = np.empty(K, dtype=float)
    mean_eff_all = np.empty(K, dtype=float)

    w = None if ref_weights is None else np.asarray(ref_weights, dtype=float)

    for k in range(K):
        p_adj, e_adj = [], []
        for i, j in adj_pairs:
            diff = S[:, i, k] - S[:, j, k]
            p, eff = _unweighted_wilcoxon_greater(diff) if w is None else _weighted_wilcoxon_greater(diff, w)
            p_adj.append(p < alpha)
            e_adj.append(eff)
        sig_frac_adj[k] = float(np.mean(p_adj))
        mean_eff_adj[k] = float(np.mean(e_adj))

        p_all, e_all = [], []
        for i, j in all_pairs:
            diff = S[:, i, k] - S[:, j, k]
            p, eff = _unweighted_wilcoxon_greater(diff) if w is None else _weighted_wilcoxon_greater(diff, w)
            p_all.append(p < alpha)
            e_all.append(eff)
        sig_frac_all[k] = float(np.mean(p_all))
        mean_eff_all[k] = float(np.mean(e_all))

    res: dict[str, np.ndarray | float] = {
        "sig_frac_adj": sig_frac_adj,
        "sig_frac_all": sig_frac_all,
        "mean_effect_adj": mean_eff_adj,
        "mean_effect_all": mean_eff_all,
    }
    if r_hum is not None:
        res["mc_sig_adj"] = stats.meta_correlation(sig_frac_adj, r_hum)
        res["mc_sig_all"] = stats.meta_correlation(sig_frac_all, r_hum)
        res["mc_effect_adj"] = stats.meta_correlation(mean_eff_adj, r_hum)
        res["mc_effect_all"] = stats.meta_correlation(mean_eff_all, r_hum)
    return res


def dual_perspective_local_acc(
    S: np.ndarray,
    L: np.ndarray,
    ref_weights: np.ndarray | None = None,
    r_hum: np.ndarray | None = None,
) -> dict[str, np.ndarray | float]:
    """Dual-Perspective-style local adjacent-pair accuracy (and all-pairs pairwise accuracy).

    For each adjacent pair (L_i, L_{i+1}), scores 1.0 if m_k(x_{L_i}) > m_k(x_{L_{i+1}}),
    0.5 on exact tie, and 0.0 otherwise. Averages across references (weighted by `ref_weights`
    if provided) and across pairs.
    """
    S = _sort_by_level(S, L)
    n_ref, n_lv, K = S.shape
    if ref_weights is None:
        w = np.full(n_ref, 1.0 / n_ref, dtype=float)
    else:
        w_raw = np.asarray(ref_weights, dtype=float)
        w_sum = float(w_raw.sum())
        if w_sum <= 0.0:
            nan_k = np.full(K, np.nan, dtype=float)
            res: dict[str, np.ndarray | float] = {"local_acc": nan_k, "global_acc": nan_k}
            if r_hum is not None:
                res["mc_local_acc"] = float("nan")
                res["mc_global_acc"] = float("nan")
            return res
        w = w_raw / w_sum

    # Adjacent pairs: (N_ref, n_lv - 1, K)
    diff_adj = S[:, :-1, :] - S[:, 1:, :]
    win_adj = (diff_adj > 0.0).astype(float) + 0.5 * (diff_adj == 0.0).astype(float)
    # Weighted mean over references, then mean over adjacent pairs
    local_acc = np.einsum("n,npk->k", w, win_adj) / float(n_lv - 1)

    # All ordered pairs (i < j): global pairwise concordance
    all_accs = np.zeros(K, dtype=float)
    n_pairs = 0
    for i in range(n_lv):
        for j in range(i + 1, n_lv):
            diff = S[:, i, :] - S[:, j, :]
            win = (diff > 0.0).astype(float) + 0.5 * (diff == 0.0).astype(float)
            all_accs += w @ win
            n_pairs += 1
    global_acc = all_accs / float(n_pairs)

    res: dict[str, np.ndarray | float] = {
        "local_acc": local_acc,
        "global_acc": global_acc,
    }
    if r_hum is not None:
        res["mc_local_acc"] = stats.meta_correlation(local_acc, r_hum)
        res["mc_global_acc"] = stats.meta_correlation(global_acc, r_hum)
    return res
