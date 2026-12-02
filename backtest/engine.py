"""Monthly walk-forward backtest.

Weights chosen at the end of month t use only the trailing window up to t and
earn month t+1 returns. Between rebalances weights drift with prices; turnover
is measured against those drifted weights and charged at cost_bps.
"""

import numpy as np
import pandas as pd

from .regimes import stressed_probability
from .strategies import STRATEGIES


def run(returns, choose_weights, window, cost_bps):
    r = returns.to_numpy()
    dates = returns.index[window:]
    weights, gross, turnover = [], [], []
    held = None

    for t in range(window, len(r)):
        w = choose_weights(t, r[t - window : t])
        turnover.append(0.0 if held is None else np.abs(w - held).sum())
        ret = w @ r[t]
        held = w * (1 + r[t]) / (1 + ret)
        weights.append(w)
        gross.append(ret)

    turnover = pd.Series(turnover, index=dates)
    gross = pd.Series(gross, index=dates)
    return {
        "returns": gross - turnover * cost_bps / 1e4,
        "weights": pd.DataFrame(weights, index=dates, columns=returns.columns),
        "turnover": turnover,
    }


def run_all(returns, cfg):
    window, cost = cfg["window_months"], cfg["cost_bps"]
    results = {}
    for name, fn in STRATEGIES.items():
        results[name] = run(returns, lambda t, win, fn=fn: fn(win, cfg), window, cost)

    # Regime switch: calm strategy, or the defensive one when the model
    # (fitted on data up to the rebalance date) says we are in the stressed state.
    reg = cfg["regime"]
    p_stress = stressed_probability(
        returns[reg["reference"]], reg["min_history"], reg["refit_every"]
    )
    calm, stressed = STRATEGIES[reg["calm"]], STRATEGIES[reg["stressed"]]

    def switch(t, win):
        # weights for month t are set at the end of month t-1
        fn = stressed if p_stress.iloc[t - 1] > 0.5 else calm
        return fn(win, cfg)

    results["regime_switch"] = run(returns, switch, window, cost)
    return results, p_stress
