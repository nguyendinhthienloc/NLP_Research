"""Prediction-Powered Inference (PPI / PPI++) for debiased metric-to-human correlation.

Operates on real human-rated system outputs (zero distribution mismatch):
both the cheap proxy f(y) and the gold human score h(y) are evaluated on the
exact same candidate outputs y. Given f(y) on all N outputs and h(y) on a small
labeled subset of size n << N, power-tuned PPI++ estimates:

    theta_ppipp = theta_hum_n + lam * (theta_proxy_all - theta_proxy_n)

where lam in [0, 1] is estimated via K-fold cross-fitting on the labeled subset
to avoid in-sample variance underestimation and overfitting at small n.
"""
from __future__ import annotations

import numpy as np
from scipy.stats import rankdata, t as student_t

from . import stats


def _zscore_ranks_matrix(X: np.ndarray) -> np.ndarray:
    """Rank-transform each column of X (n, K) and standardize to mean 0, std 1.

    Columns that are constant or contain NaN/non-finite values are returned as NaN
    (never silently coerced to 0.0).
    """
    n, K = X.shape
    Z = np.full((n, K), np.nan, dtype=float)
    for k in range(K):
        col = X[:, k]
        if not np.all(np.isfinite(col)):
            continue
        if float(np.ptp(col)) == 0.0:
            continue
        r = rankdata(col)
        r = r - r.mean()
        sd = float(r.std())
        if sd > 0.0:
            Z[:, k] = r / sd
    return Z


def _zscore_ranks_1d(y: np.ndarray) -> np.ndarray:
    """Rank-transform 1D vector and standardize; returns all-NaN if constant or non-finite."""
    if not np.all(np.isfinite(y)) or float(np.ptp(y)) == 0.0:
        return np.full_like(y, np.nan, dtype=float)
    r = rankdata(y)
    r = r - r.mean()
    sd = float(r.std())
    return r / sd if sd > 0.0 else np.full_like(y, np.nan, dtype=float)


def _corr_influence(Z_X: np.ndarray, z_y: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Compute Spearman correlations (K,) and first-order influence vectors (n, K)
    from standardized rank arrays Z_X (n, K) and z_y (n,). Propagates NaN cleanly.
    """
    n = Z_X.shape[0]
    r = (z_y @ Z_X) / float(n)
    psi = Z_X * z_y[:, None] - 0.5 * r[None, :] * (Z_X * Z_X + (z_y * z_y)[:, None])
    return r, psi


def _fit_lambda_from_psi(psi_hum: np.ndarray, psi_proxy: np.ndarray) -> np.ndarray:
    """Optimal variance-minimizing lambda_k in [0, 1] from influence vectors."""
    n = psi_hum.shape[0]
    denom = max(n - 1, 1)
    cov_hp = (psi_hum * psi_proxy).sum(axis=0) / denom
    var_p = (psi_proxy * psi_proxy).sum(axis=0) / denom
    with np.errstate(invalid="ignore", divide="ignore"):
        lam = np.where(np.isfinite(var_p) & (var_p > 1e-12), cov_hp / np.where(var_p > 1e-12, var_p, 1.0), 0.0)
    lam = np.where(np.isfinite(lam), np.clip(lam, 0.0, 1.0), 0.0)
    return lam


def ppi_estimate(
    M_all: np.ndarray,
    proxy_all: np.ndarray,
    h_labeled: np.ndarray,
    labeled_idx: np.ndarray,
    alpha: float = 0.05,
    theta_proxy_all: np.ndarray | None = None,
    n_folds: int = 5,
) -> dict[str, np.ndarray]:
    """Compute proxy-only, human-only, standard PPI (lambda=1), and cross-fitted PPI++
    (optimal lambda_k in [0, 1]) estimates and analytical (1 - alpha) CIs.

    Cross-fitting lambda_k across `n_folds` on the labeled subset prevents in-sample
    overfitting and SE underestimation at small n. Constant columns / constant proxy
    subsamples cleanly fall back to NaN (for invalid columns) or lambda=0 (for constant proxy).
    """
    N, K = M_all.shape
    n = len(labeled_idx)
    if theta_proxy_all is None:
        theta_proxy_all = stats.spearman_cols(M_all, proxy_all)

    M_n = M_all[labeled_idx]
    f_n = proxy_all[labeled_idx]

    Z_M = _zscore_ranks_matrix(M_n)
    z_h = _zscore_ranks_1d(h_labeled)
    z_f = _zscore_ranks_1d(f_n)

    theta_hum_n, psi_hum = _corr_influence(Z_M, z_h)
    theta_proxy_n, psi_proxy = _corr_influence(Z_M, z_f)

    # Standard PPI (lambda = 1): unbiased only when proxy is non-constant on labeled_idx
    proxy_ok = np.isfinite(theta_proxy_n) & np.isfinite(theta_proxy_all)
    theta_ppi = np.where(proxy_ok, theta_hum_n + (theta_proxy_all - theta_proxy_n), np.nan)

    # Cross-fitted power-tuning lambda_k in [0, 1] to prevent in-sample SE deflation
    n_eff_folds = min(max(int(n_folds), 2), n)
    if n >= 10 and np.all(np.isfinite(z_h)) and np.all(np.isfinite(z_f)):
        fold_ids = np.arange(n) % n_eff_folds
        lam_folds = np.zeros((n_eff_folds, K), dtype=float)
        diff_cf = np.empty((n, K), dtype=float)
        for fold in range(n_eff_folds):
            tr = fold_ids != fold
            va = ~tr
            lam_f = _fit_lambda_from_psi(psi_hum[tr], psi_proxy[tr])
            lam_folds[fold] = lam_f
            diff_cf[va] = psi_hum[va] - lam_f[None, :] * psi_proxy[va]
        lam = lam_folds.mean(axis=0)
        var_ppipp = (diff_cf * diff_cf).sum(axis=0) / max(n - 1, 1)
    else:
        lam = _fit_lambda_from_psi(psi_hum, psi_proxy)
        diff_ppipp = psi_hum - lam[None, :] * psi_proxy
        var_ppipp = (diff_ppipp * diff_ppipp).sum(axis=0) / max(n - 1, 1)

    # When proxy is constant on labeled subset, safely fall back to human_only (lam = 0)
    lam = np.where(proxy_ok, lam, 0.0)
    theta_ppipp = np.where(proxy_ok, theta_hum_n + lam * (theta_proxy_all - theta_proxy_n), theta_hum_n)

    # Clip point estimates to valid correlation range [-1, 1]
    theta_ppi = np.clip(theta_ppi, -1.0, 1.0)
    theta_ppipp = np.clip(theta_ppipp, -1.0, 1.0)

    # Finite-population-corrected SEs around the finite-population oracle (N outputs)
    fpc = max(1.0 - float(n) / float(N), 0.0)
    var_hum = (psi_hum * psi_hum).sum(axis=0) / max(n - 1, 1)
    diff_ppi = psi_hum - psi_proxy
    var_ppi = np.where(proxy_ok, (diff_ppi * diff_ppi).sum(axis=0) / max(n - 1, 1), np.nan)
    var_ppipp = np.where(proxy_ok, var_ppipp, var_hum)

    se_hum = np.sqrt(fpc * var_hum / float(n))
    se_ppi = np.sqrt(fpc * var_ppi / float(n))
    se_ppipp = np.sqrt(fpc * var_ppipp / float(n))

    crit = float(student_t.ppf(1.0 - alpha / 2.0, df=max(n - 1, 1)))

    return {
        "theta_proxy_all": theta_proxy_all,
        "theta_hum_n": theta_hum_n,
        "theta_ppi": theta_ppi,
        "theta_ppipp": theta_ppipp,
        "lambda": lam,
        "se_hum": se_hum,
        "se_ppi": se_ppi,
        "se_ppipp": se_ppipp,
        "ci_hum_lo": np.clip(theta_hum_n - crit * se_hum, -1.0, 1.0),
        "ci_hum_hi": np.clip(theta_hum_n + crit * se_hum, -1.0, 1.0),
        "ci_ppi_lo": np.clip(theta_ppi - crit * se_ppi, -1.0, 1.0),
        "ci_ppi_hi": np.clip(theta_ppi + crit * se_ppi, -1.0, 1.0),
        "ci_ppipp_lo": np.clip(theta_ppipp - crit * se_ppipp, -1.0, 1.0),
        "ci_ppipp_hi": np.clip(theta_ppipp + crit * se_ppipp, -1.0, 1.0),
    }


def simulate_ppi_budgets(
    M_all: np.ndarray,
    proxy_all: np.ndarray,
    h_all: np.ndarray,
    budgets: tuple[int, ...] = (20, 50, 100, 200),
    R: int = 200,
    seed: int = 20261205,
    alpha: float = 0.05,
) -> dict[str, object]:
    """Run Monte Carlo simulation over R uniform-without-replacement draws per budget n
    comparing (i) proxy-only, (ii) human-only (n), (iii) standard PPI, (iv) cross-fitted PPI++.
    """
    N, K = M_all.shape
    rng = np.random.default_rng(seed)

    theta_oracle = stats.spearman_cols(M_all, h_all)
    theta_proxy_all = stats.spearman_cols(M_all, proxy_all)

    proxy_rmse = float(np.sqrt(np.nanmean((theta_proxy_all - theta_oracle) ** 2)))
    proxy_mc = float(stats.meta_correlation(theta_proxy_all, theta_oracle))

    summary_rows: list[dict] = []
    for n in budgets:
        if n >= N:
            continue
        rmses = {m: np.empty(R, dtype=float) for m in ("human_only", "ppi", "ppipp")}
        mcs = {m: np.empty(R, dtype=float) for m in ("human_only", "ppi", "ppipp")}
        covs = {m: np.empty(R, dtype=float) for m in ("human_only", "ppi", "ppipp")}
        widths = {m: np.empty(R, dtype=float) for m in ("human_only", "ppi", "ppipp")}
        lams = np.empty(R, dtype=float)

        for r in range(R):
            idx = rng.choice(N, size=n, replace=False)
            est = ppi_estimate(
                M_all, proxy_all, h_all[idx], idx, alpha=alpha, theta_proxy_all=theta_proxy_all
            )
            lams[r] = float(np.nanmean(est["lambda"]))

            for m_key, th_key, lo_key, hi_key in (
                ("human_only", "theta_hum_n", "ci_hum_lo", "ci_hum_hi"),
                ("ppi", "theta_ppi", "ci_ppi_lo", "ci_ppi_hi"),
                ("ppipp", "theta_ppipp", "ci_ppipp_lo", "ci_ppipp_hi"),
            ):
                th = est[th_key]
                lo = est[lo_key]
                hi = est[hi_key]
                valid = np.isfinite(th) & np.isfinite(theta_oracle) & np.isfinite(lo) & np.isfinite(hi)
                rmses[m_key][r] = float(np.sqrt(np.mean((th[valid] - theta_oracle[valid]) ** 2))) if valid.any() else np.nan
                mcs[m_key][r] = float(stats.meta_correlation(th, theta_oracle))
                covs[m_key][r] = float(np.mean((lo[valid] <= theta_oracle[valid]) & (theta_oracle[valid] <= hi[valid]))) if valid.any() else np.nan
                widths[m_key][r] = float(np.mean(hi[valid] - lo[valid])) if valid.any() else np.nan

        summary_rows.append(
            {
                "n": n,
                "method": "proxy_only",
                "R": R,
                "rmse_mean": proxy_rmse,
                "rmse_sd": 0.0,
                "mc_mean": proxy_mc,
                "mc_sd": 0.0,
                "mc_median": proxy_mc,
                "ci95_coverage": np.nan,
                "ci95_width_mean": np.nan,
                "lambda_mean": 1.0,
            }
        )
        for m_key in ("human_only", "ppi", "ppipp"):
            summary_rows.append(
                {
                    "n": n,
                    "method": m_key,
                    "R": R,
                    "rmse_mean": float(np.nanmean(rmses[m_key])),
                    "rmse_sd": float(np.nanstd(rmses[m_key], ddof=1)),
                    "mc_mean": float(np.nanmean(mcs[m_key])),
                    "mc_sd": float(np.nanstd(mcs[m_key], ddof=1)),
                    "mc_median": float(np.nanmedian(mcs[m_key])),
                    "ci95_coverage": float(np.nanmean(covs[m_key])),
                    "ci95_width_mean": float(np.nanmean(widths[m_key])),
                    "lambda_mean": (
                        0.0 if m_key == "human_only" else (1.0 if m_key == "ppi" else float(np.nanmean(lams)))
                    ),
                }
            )

    return {
        "theta_oracle": theta_oracle,
        "theta_proxy_all": theta_proxy_all,
        "summary_rows": summary_rows,
    }
