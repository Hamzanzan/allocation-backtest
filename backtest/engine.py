"""Monthly walk-forward backtest.

Weights for month t are estimated on the trailing window of signal returns up
to t-1 and earn the traded return of month t, executed after the signal is
known (see data.monthly_returns). Weights drift with prices between
rebalances; turnover is measured against the drifted weights, starting from
cash, and charged at cost_bps.
"""

import numpy as np
import pandas as pd

from .regimes import stressed_probability
from .strategies import STRATEGIES


def run(signal, traded, choose_weights, window, cost_bps):
    s, r = signal.to_numpy(), traded.to_numpy()
    dates = signal.index[window:]
    weights, gross, turnover = [], [], []
    held = np.zeros(s.shape[1])

    for t in range(window, len(s)):
        w = choose_weights(t, s[t - window : t])
        turnover.append(np.abs(w - held).sum())
        ret = w @ r[t]
        held = w * (1 + r[t]) / (1 + ret)
        weights.append(w)
        gross.append(ret)

    turnover = pd.Series(turnover, index=dates)
    gross = pd.Series(gross, index=dates)
    return {
        "returns": gross - turnover * cost_bps / 1e4,
        "weights": pd.DataFrame(weights, index=dates, columns=signal.columns),
        "turnover": turnover,
    }


def run_all(signal, traded, cfg):
    window, cost = cfg["window_months"], cfg["cost_bps"]
    results = {}
    for name, fn in STRATEGIES.items():
        results[name] = run(signal, traded, lambda t, win, fn=fn: fn(win, cfg), window, cost)

    # Regime switch: calm strategy, or the defensive one when the model
    # (fitted on data up to the rebalance date) says we are in the stressed state.
    reg = cfg["regime"]
    p_stress = stressed_probability(
        signal[reg["reference"]], reg["min_history"], reg["refit_every"]
    )
    calm, stressed = STRATEGIES[reg["calm"]], STRATEGIES[reg["stressed"]]

    def switch(t, win):
        # weights for month t are set at the end of month t-1
        fn = stressed if p_stress.iloc[t - 1] > 0.5 else calm
        return fn(win, cfg)

    results["regime_switch"] = run(signal, traded, switch, window, cost)
    return results, p_stress
