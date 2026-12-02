"""Run every strategy, print the metrics and save two charts to reports/.

    python main.py             # use cached prices
    python main.py --refresh   # download prices again
"""

import sys
from pathlib import Path

import matplotlib.pyplot as plt

from backtest import load_config
from backtest.data import load_prices, monthly_returns
from backtest.engine import run_all
from backtest.metrics import drawdown, table


def main():
    cfg = load_config()
    prices = load_prices(cfg["tickers"], cfg["start"], cfg["prices_csv"], "--refresh" in sys.argv)
    returns = monthly_returns(prices)
    results, _ = run_all(returns, cfg)

    stats = table(results, cfg["risk_free"])
    print(f"{returns.index[cfg['window_months']]:%b %Y} to {returns.index[-1]:%b %Y}, net of costs\n")
    print(stats.to_string(float_format="{:.3f}".format))

    out = Path("reports")
    out.mkdir(exist_ok=True)
    stats.to_csv(out / "metrics.csv")

    fig, (top, bottom) = plt.subplots(2, 1, figsize=(10, 7), sharex=True, height_ratios=[2, 1])
    for name, res in results.items():
        (1 + res["returns"]).cumprod().plot(ax=top, label=name, lw=1.2)
        drawdown(res["returns"]).plot(ax=bottom, lw=1)
    top.set_ylabel("Growth of 1")
    top.legend(frameon=False, ncol=2)
    bottom.set_ylabel("Drawdown")
    fig.tight_layout()
    fig.savefig(out / "performance.png", dpi=150)
    print(f"\nSaved {out / 'metrics.csv'} and {out / 'performance.png'}")


if __name__ == "__main__":
    main()
