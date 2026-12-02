"""Walk-forward volatility regimes from a two-state Markov-switching model.

At each date the model only sees returns up to that date, and the state is
read from the filtered (not smoothed) probabilities, so there is no look-ahead.
"""

import warnings

import pandas as pd
from statsmodels.tsa.regime_switching.markov_regression import MarkovRegression


def _model(returns):
    return MarkovRegression(returns.to_numpy(), k_regimes=2, switching_variance=True)


def stressed_probability(returns, min_history=60, refit_every=12):
    """P(high-vol state | data up to t) for every month t. NaN before min_history."""
    out = pd.Series(index=returns.index, dtype=float)
    params = None
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        for i in range(min_history, len(returns) + 1):
            history = returns.iloc[:i]
            model = _model(history)
            if params is None or (i - min_history) % refit_every == 0:
                params = model.fit(disp=False).params
            filtered = model.filter(params).filtered_marginal_probabilities[-1]
            # params end with the two state variances; the larger one is "stressed"
            stressed = int(params[-1] > params[-2])
            out.iloc[i - 1] = filtered[stressed]
    return out
