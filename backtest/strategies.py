"""Long-only allocation rules. Each takes a window of returns and returns weights."""

import numpy as np
from scipy.optimize import minimize
from sklearn.covariance import LedoitWolf


def sample_cov(r):
    return np.cov(r, rowvar=False)


def shrunk_cov(r):
    return LedoitWolf().fit(r).covariance_


def optimize(objective, n, max_weight=1.0):
    """Minimise objective over long-only weights summing to 1."""
    x0 = np.full(n, 1 / n)
    res = minimize(
        objective,
        x0,
        method="SLSQP",
        bounds=[(0, max_weight)] * n,
        constraints={"type": "eq", "fun": lambda w: w.sum() - 1},
        options={"ftol": 1e-12, "maxiter": 500},  # monthly variances are ~1e-4
    )
    w = res.x if res.success else x0
    w = np.clip(w, 0, None)
    return w / w.sum()


def equal_weight(r, p):
    n = r.shape[1]
    return np.full(n, 1 / n)


def minimum_variance(r, p):
    cov = shrunk_cov(r)
    return optimize(lambda w: w @ cov @ w, r.shape[1])


def _mean_variance(r, cov, p):
    mu = r.mean(axis=0)
    lam = p["risk_aversion"]
    return optimize(lambda w: -(mu @ w - lam / 2 * w @ cov @ w), r.shape[1], p["max_weight"])


def markowitz(r, p):
    return _mean_variance(r, sample_cov(r), p)


def robust_markowitz(r, p):
    return _mean_variance(r, shrunk_cov(r), p)


def risk_parity(r, p):
    # Equal risk contributions: argmin 1/2 w'Sw - 1/n sum(log w), then rescale.
    cov = shrunk_cov(r)
    n = r.shape[1]
    res = minimize(
        lambda w: 0.5 * w @ cov @ w - np.log(w).sum() / n,
        np.full(n, 1 / n),
        bounds=[(1e-6, None)] * n,
    )
    return res.x / res.x.sum()


def max_diversification(r, p):
    cov = shrunk_cov(r)
    vol = np.sqrt(np.diag(cov))
    return optimize(lambda w: -(w @ vol) / np.sqrt(w @ cov @ w), r.shape[1])


STRATEGIES = {
    "equal_weight": equal_weight,
    "minimum_variance": minimum_variance,
    "markowitz": markowitz,
    "robust_markowitz": robust_markowitz,
    "risk_parity": risk_parity,
    "max_diversification": max_diversification,
}
