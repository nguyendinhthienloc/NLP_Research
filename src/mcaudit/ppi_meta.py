"""Prediction-Powered Inference (PPI / PPI++) for debiased metric-to-human correlation.

Operates on real human-rated system outputs (zero distribution mismatch):
both the cheap neural proxy f(x) and the gold human score h(x) are evaluated on
the exact same candidate outputs x. Given f(x) on all N outputs and h(x) on a
small labeled subset of size n << N, PPI rectifies the proxy correlation without
bias while reducing variance relative to human-only estimation.
"""
from __future__ import annotations

import numpy as np
from scipy.stats import rankdata, t as student_t

from . import stats


def _zscore_ranks_matrix(X: np.ndarray) -> np.ndarray:
    """Rank-transform each column of X (n, K) and standardize to mean 0, std 1."""
    R = rankdata(X, axis=0)
    R = R - R.mean(axis=0, keepdims=True)
    sd = R.std(axis=0, keepdims=True)
    with np.errstate(invalid="ignore", divide="ignore"):
        Z = np.where(sd > 0.0, R / np.where(sd > 0.0, sd, 1.0), 0.0)
    return Z


def _zscore_ranks_1d(y: np.ndarray) -> np.ndarray:
    r = rankdata(y)
    r = r - r.mean()
    sd = float(r.std())
    return r / sd if sd > 0.0 else np.zeros_like(r)


def _corr_influence(Z_X: np.ndarray, z_y: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Compute Spearman correlations (K,) and first-order influence vectors (n, K)
    from standardized rank arrays Z_X (n, K) and z_y (n,).
    """
    n = Z_X.shape[0]
    r = (z_y @ Z_X) / float(n)
    # Influence function of Pearson correlation on standardized variables:
    # psi_i = z_{x,i} * z_{y,i} - (r / 2) * (z_{x,i}^2 + z_{y,i}^2)
    psi = Z_X * z_y[:, None] - 0.5 * r[None, :] * (Z_X * Z_X + (z_y * z_y)[:, None])
    return r, psi


def ppi_estimate(
    M_all: np.ndarray,
    proxy_all: np.ndarray,
    h_labeled: np.ndarray,
    labeled_idx: np.ndarray,
    alpha: float = 0.05,
    theta_proxy_all: np.ndarray | None = None,
) -> dict[str, np.ndarray]:
    """Compute proxy-only, human-only, standard PPI (lambda=1), and tuned PPI++
    (optimal lambda_k in [0, 1]) estimates and analytical (1 - alpha) CIs.

    Parameters
    ----------
    M_all : (N, K) array
        Scores of K candidate metrics on all N real system outputs.
    proxy_all : (N,) array
        Scores of the cheap proxy f(x) on all N outputs (held out from M_all).
    h_labeled : (n,) array
        Gold human scores on the labeled subset `labeled_idx`.
    labeled_idx : (n,) integer array
        Indices into 0..N-1 of the labeled subset.
    alpha : float
        Significance level for two-sided confidence intervals (default 0.05 -> 95% CI).
    theta_proxy_all : (K,) optional precomputed `spearman_cols(M_all, proxy_all)`.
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

    # Standard PPI (lambda = 1): theta_proxy_all + (theta_hum_n - theta_proxy_n)
    theta_ppi = theta_proxy_all + (theta_hum_n - theta_proxy_n)

    # Optimal power-tuning lambda_k in [0, 1] minimizing Var(psi_hum - lambda * psi_proxy)
    cov_hp = (psi_hum * psi_proxy).sum(axis=0) / max(n - 1, 1)
    var_p = (psi_proxy * psi_proxy).sum(axis=0) / max(n - 1, 1)
    with np.errstate(invalid="ignore", divide="ignore"):
        lam = np.where(var_p > 1e-12, cov_hp / np.where(var_p > 1e-12, var_p, 1.0), 0.0)
    lam = np.clip(lam, 0.0, 1.0)

    # PPI++: theta_hum_n + lam * (theta_proxy_all - theta_proxy_n)
    theta_ppipp = theta_hum_n + lam * (theta_proxy_all - theta_proxy_n)

    # Finite-population-corrected SEs around the finite-population oracle (N outputs)
    fpc = max(1.0 - float(n) / float(N), 0.0)
    var_hum = (psi_hum * psi_hum).sum(axis=0) / max(n - 1, 1)
    diff_ppi = psi_hum - psi_proxy
    var_ppi = (diff_ppi * diff_ppi).sum(axis=0) / max(n - 1, 1)
    diff_ppipp = psi_hum - lam[None, :] * psi_proxy
    var_ppipp = (diff_ppipp * diff_ppipp).sum(axis=0) / max(n - 1, 1)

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
        "ci_hum_lo": theta_hum_n - crit * se_hum,
        "ci_hum_hi": theta_hum_n + crit * se_hum,
        "ci_ppi_lo": theta_ppi - crit * se_ppi,
        "ci_ppi_hi": theta_ppi + crit * se_ppi,
        "ci_ppipp_lo": theta_ppipp - crit * se_ppipp,
        "ci_ppipp_hi": theta_ppipp + crit * se_ppipp,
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
    """Run Monte Carlo simulation over R random draws per budget n comparing:
    (i) proxy-only, (ii) human-only (n), (iii) standard PPI (lambda=1), (iv) PPI++.

    Returns dict with:
        - `theta_oracle`: (K,) full-human Spearman correlation
        - `theta_proxy_all`: (K,) proxy-only Spearman correlation
        - `summary_rows`: list of dicts per (budget, method) with mean/median RMSE to oracle,
          mean/median MC to oracle, mean 95% CI coverage, mean CI width, and mean lambda.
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
            raise ValueError(f"Budget n={n} must be < N={N}")

        methods = ("human_only", "ppi", "ppipp")
        rmses = {m: np.empty(R, dtype=float) for m in methods}
        mcs = {m: np.empty(R, dtype=float) for m in methods}
        covs = {m: np.empty(R, dtype=float) for m in methods}
        widths = {m: np.empty(R, dtype=float) for m in methods}
        lambdas = np.empty(R, dtype=float)

        for r_idx in range(R):
            idx = rng.choice(N, size=n, replace=False)
            est = ppi_estimate(
                M_all, proxy_all, h_all[idx], idx, alpha=alpha, theta_proxy_all=theta_proxy_all
            )
            lambdas[r_idx] = float(np.nanmean(est["lambda"]))

            for m_key, th_key, lo_key, hi_key in (
                ("human_only", "theta_hum_n", "ci_hum_lo", "ci_hum_hi"),
                ("ppi", "theta_ppi", "ci_ppi_lo", "ci_ppi_hi"),
                ("ppipp", "theta_ppipp", "ci_ppipp_lo", "ci_ppipp_hi"),
            ):
                th = est[th_key]
                lo = est[lo_key]
                hi = est[hi_key]
                rmses[m_key][r_idx] = float(np.sqrt(np.nanmean((th - theta_oracle) ** 2)))
                mcs[m_key][r_idx] = float(stats.meta_correlation(th, theta_oracle))
                covered = (lo <= theta_oracle) & (theta_oracle <= hi)
                covs[m_key][r_idx] = float(np.nanmean(covered))
                widths[m_key][r_idx] = float(np.nanmean(hi - lo))

        # Add proxy-only row at this budget for easy plotting/table comparison
        summary_rows.append(
            {
                "n": int(n),
                "method": "proxy_only",
                "R": int(R),
                "rmse_mean": proxy_rmse,
                "rmse_sd": 0.0,
                "mc_mean": proxy_mc,
                "mc_sd": 0.0,
                "mc_median": proxy_mc,
                "ci95_coverage": float("nan"),
                "ci95_width_mean": float("nan"),
                "lambda_mean": 1.0,
            }
        )
        for m_key in methods:
            summary_rows.append(
                {
                    "n": int(n),
                    "method": m_key,
                    "R": int(R),
                    "rmse_mean": float(np.nanmean(rmses[m_key])),
                    "rmse_sd": float(np.nanstd(rmses[m_key])),
                    "mc_mean": float(np.nanmean(mcs[m_key])),
                    "mc_sd": float(np.nanstd(mcs[m_key])),
                    "mc_median": float(np.nanmedian(mcs[m_key])),
                    "ci95_coverage": float(np.nanmean(covs[m_key])),
                    "ci95_width_mean": float(np.nanmean(widths[m_key])),
                    "lambda_mean": float(np.nanmean(lambdas)) if m_key == "ppipp" else (1.0 if m_key == "ppi" else 0.0),
                }
            )

    return {
        "theta_oracle": theta_oracle,
        "theta_proxy_all": theta_proxy_all,
        "summary_rows": summary_rows,
    }
