from pathlib import Path

import pandas as pd


def load_prices(tickers, start, csv_path, refresh=False):
    """Daily adjusted closes, cached to CSV."""
    csv_path = Path(csv_path)
    if csv_path.exists() and not refresh:
        prices = pd.read_csv(csv_path, index_col=0, parse_dates=True)
    else:
        import yfinance as yf

        prices = yf.download(tickers, start=start, auto_adjust=True, progress=False)["Close"]
        csv_path.parent.mkdir(parents=True, exist_ok=True)
        prices.to_csv(csv_path)
    return prices[tickers].sort_index()


def monthly_returns(prices):
    """Month-end simple returns, keeping only months where every asset trades."""
    month_end = prices.groupby(prices.index.to_period("M")).last()
    month_end.index = month_end.index.to_timestamp("M")
    return month_end.pct_change().dropna()
