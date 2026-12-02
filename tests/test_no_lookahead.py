"""Results up to any date must not change when later data is removed.

    python -m pytest tests
"""

import numpy as np

from backtest import load_config
from backtest.data import load, load_prices, monthly_returns
from backtest.engine import run_all

CFG = load_config()
SIGNAL, TRADED, _ = load(CFG)
FULL, P_FULL = run_all(SIGNAL, TRADED, CFG)


def test_truncated_history_gives_same_weights_and_returns():
    for cut in ["2012-06", "2016-12", "2020-03", "2023-09"]:
        part, p_part = run_all(SIGNAL.loc[:cut], TRADED.loc[:cut], CFG)
        for name, res in part.items():
            np.testing.assert_array_equal(res["weights"].values, FULL[name]["weights"].loc[:cut].values)
            np.testing.assert_array_equal(res["returns"].values, FULL[name]["returns"].loc[:cut].values)
        np.testing.assert_array_equal(p_part.values, P_FULL.loc[:cut].values)


def test_mid_month_cut_keeps_completed_months():
    prices = load_prices(CFG["tickers"], CFG["start"], CFG["prices_csv"])
    signal, traded = monthly_returns(prices.loc[:"2020-03-17"], CFG["lag_days"])
    assert signal.index[-1] < np.datetime64("2020-03-01")
    np.testing.assert_allclose(signal.values, SIGNAL.loc[signal.index].values)
    np.testing.assert_allclose(traded.values, TRADED.loc[traded.index].values)
