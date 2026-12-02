import numpy as np
import pandas as pd


def drawdown(returns):
    wealth = (1 + returns).cumprod()
    return wealth / wealth.cummax() - 1


def sharpe(excess):
    return excess.mean() / excess.std() * np.sqrt(12)


def summary(result, rf):
    r = result["returns"]
    excess = r - rf.reindex(r.index)
    years = len(r) / 12
    cagr = (1 + r).prod() ** (1 / years) - 1
    downside = np.sqrt((np.minimum(excess, 0) ** 2).mean()) * np.sqrt(12)
    mdd = drawdown(r).min()
    return {
        "CAGR": cagr,
        "Volatility": r.std() * np.sqrt(12),
        "Sharpe": sharpe(excess),
        "Sortino": excess.mean() * 12 / downside,
        "Max drawdown": mdd,
        "Calmar": cagr / -mdd,
        "Turnover / yr": result["turnover"].mean() * 12,
    }


def sharpe_gap_ci(excess, bench_excess, n_boot=2000, block=6, seed=0):
    """95% interval for Sharpe(strategy) - Sharpe(benchmark).

    Stationary-block bootstrap on paired monthly returns, so the correlation
    between the two strategies and short-term autocorrelation are kept.
    """
    x, b = excess.to_numpy(), bench_excess.to_numpy()
    n, rng = len(x), np.random.default_rng(seed)
    gaps = []
    for _ in range(n_boot):
        starts = rng.integers(0, n, size=n // block + 1)
        idx = (starts[:, None] + np.arange(block)).ravel()[:n] % n
        xs, bs = x[idx], b[idx]
        gaps.append((xs.mean() / xs.std() - bs.mean() / bs.std()) * np.sqrt(12))
    return np.percentile(gaps, [2.5, 97.5])


def table(results, rf, benchmark="equal_weight"):
    rows = {name: summary(res, rf) for name, res in results.items()}
    out = pd.DataFrame(rows).T
    bench = results[benchmark]["returns"]
    bench_excess = bench - rf.reindex(bench.index)
    lo, hi = [], []
    for name, res in results.items():
        r = res["returns"]
        l, h = sharpe_gap_ci(r - rf.reindex(r.index), bench_excess)
        lo.append(l)
        hi.append(h)
    out["Sharpe vs EW, 95% low"] = lo
    out["Sharpe vs EW, 95% high"] = hi
    return out.sort_values("Sharpe", ascending=False)
