from pathlib import Path

import numpy as np
import pandas as pd


def _cached_download(tickers, start, csv_path, refresh):
    csv_path = Path(csv_path)
    if csv_path.exists() and not refresh:
        return pd.read_csv(csv_path, index_col=0, parse_dates=True)
    import yfinance as yf

    data = yf.download(tickers, start=start, auto_adjust=True, progress=False)["Close"]
    csv_path.parent.mkdir(parents=True, exist_ok=True)
    data.to_csv(csv_path)
    return data


def load_prices(tickers, start, csv_path, refresh=False):
    """Daily adjusted closes, kept from the first day every asset trades."""
    return _cached_download(tickers, start, csv_path, refresh)[tickers].dropna().sort_index()


def load_tbill(start, csv_path, refresh=False):
    """3-month T-bill yield (^IRX, annual, in %) as a daily series."""
    return _cached_download(["^IRX"], start, csv_path, refresh)["^IRX"].sort_index()


def monthly_returns(prices, lag_days=1):
    """Returns used to decide, and returns actually earned.

    signal[m]: month-end close of m-1 to month-end close of m. Weights for month m
    are estimated on signal returns up to m-1.
    traded[m]: from `lag_days` trading days after the m-1 month end to `lag_days`
    after the m month end, i.e. the trade is executed after the signal is known.
    A final month whose data stops before month end has no signal; its first
    days are only used to execute the previous month-end trade.
    """
    months = prices.index.to_period("M")
    month_end = np.flatnonzero(months[:-1] != months[1:]).tolist()
    last = prices.index[-1]
    if last >= last + pd.offsets.BMonthEnd(0):
        month_end.append(len(prices) - 1)
    dates = months[month_end].to_timestamp("M")

    values = prices.to_numpy()
    close = pd.DataFrame(values[month_end], index=dates, columns=prices.columns)
    executed = pd.DataFrame(
        [values[i + lag_days] if i + lag_days < len(values) else np.nan * values[0] for i in month_end],
        index=dates,
        columns=prices.columns,
    )
    signal, traded = close.pct_change(fill_method=None), executed.pct_change(fill_method=None)
    keep = signal.notna().all(axis=1) & traded.notna().all(axis=1)
    return signal[keep], traded[keep]


def monthly_risk_free(tbill, dates):
    """Return of holding a T-bill over each month, using the yield known at the start."""
    month_end_yield = tbill.groupby(tbill.index.to_period("M")).last()
    month_end_yield.index = month_end_yield.index.to_timestamp("M")
    return (month_end_yield.shift(1) / 100 / 12).reindex(dates).ffill().fillna(0)


def load(cfg, refresh=False):
    """Signal returns, traded returns and the monthly risk-free rate."""
    prices = load_prices(cfg["tickers"], cfg["start"], cfg["prices_csv"], refresh)
    signal, traded = monthly_returns(prices, cfg["lag_days"])
    tbill = load_tbill(cfg["start"], cfg["tbill_csv"], refresh)
    return signal, traded, monthly_risk_free(tbill, signal.index)
