"""Run every strategy, print the metrics and save two charts to reports/.

    python main.py             # use cached prices
    python main.py --refresh   # download prices again
"""

import sys
from pathlib import Path

import matplotlib.pyplot as plt

from backtest import load_config
from backtest.data import load
from backtest.engine import run_all
from backtest.metrics import drawdown, table


def main():
    cfg = load_config()
    signal, traded, rf = load(cfg, refresh="--refresh" in sys.argv)
    results, _ = run_all(signal, traded, cfg)

    dates = results["equal_weight"]["returns"].index
    stats = table(results, rf)
    print(f"{dates[0]:%b %Y} to {dates[-1]:%b %Y}, net of costs, excess of T-bills\n")
    print(stats.to_string(float_format="{:.2f}".format))

    # Same statistics on each half of the sample, to see whether the ranking holds.
    half = dates[len(dates) // 2]
    for label, part in [("first half", dates < half), ("second half", dates >= half)]:
        sub = {k: {**v, "returns": v["returns"][part], "turnover": v["turnover"][part]} for k, v in results.items()}
        sharpes = table(sub, rf)["Sharpe"]
        print(f"\nSharpe, {label} ({dates[part][0]:%b %Y} to {dates[part][-1]:%b %Y}):")
        print(sharpes.to_string(float_format="{:.2f}".format))

    out = Path(__file__).parent / "reports"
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
