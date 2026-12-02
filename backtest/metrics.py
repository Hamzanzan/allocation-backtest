import numpy as np
import pandas as pd


def drawdown(returns):
    wealth = (1 + returns).cumprod()
    return wealth / wealth.cummax() - 1


def summary(result, risk_free=0.0):
    r = result["returns"]
    excess = r - ((1 + risk_free) ** (1 / 12) - 1)
    years = len(r) / 12
    cagr = (1 + r).prod() ** (1 / years) - 1
    vol = r.std() * np.sqrt(12)
    downside = np.sqrt((np.minimum(excess, 0) ** 2).mean()) * np.sqrt(12)
    mdd = drawdown(r).min()
    return {
        "CAGR": cagr,
        "Volatility": vol,
        "Sharpe": excess.mean() * 12 / vol,
        "Sortino": excess.mean() * 12 / downside,
        "Max drawdown": mdd,
        "Calmar": cagr / -mdd,
        "Turnover / yr": result["turnover"].mean() * 12,
    }


def table(results, risk_free=0.0):
    rows = {name: summary(res, risk_free) for name, res in results.items()}
    return pd.DataFrame(rows).T.sort_values("Sharpe", ascending=False)
