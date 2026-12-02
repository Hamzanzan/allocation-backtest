# Allocation backtest

Compares six long-only allocation rules on a six-ETF multi-asset universe
(SPY, EFA, IEF, TLT, GLD, DBC) with a monthly walk-forward backtest, plus a
regime-switching variant driven by a Markov-switching volatility model.

![Growth and drawdowns](reports/performance.png)

## Method

- Daily adjusted closes from Yahoo Finance, cached in `data/`.
- At each month end, weights are estimated on the trailing 36 months of month-end returns.
  The trade is executed at the close one trading day later, and held until the next
  rebalance. An unfinished last month is never used as a signal.
- Weights drift with prices between rebalances. Turnover is measured against the drifted
  weights, starting from cash, and charged 5 bps per unit.
- Sharpe and Sortino are in excess of the 3-month T-bill (^IRX), using the yield known at the
  start of each month.
- Strategies: equal weight, minimum variance, Markowitz (sample covariance), Markowitz with
  Ledoit-Wolf covariance, risk parity (equal risk contributions) and maximum diversification.
- Regime switch: robust Markowitz in calm markets, minimum variance when a two-state
  Markov-switching model on SPY puts more than 50% on the high-volatility state. The model is
  refitted every 12 months on data available at the time and read through filtered
  probabilities.
- `tests/test_no_lookahead.py` re-runs the backtest on data cut at several dates and checks
  that every weight and return before the cut is identical to the full run.

## Results (Mar 2009 to Nov 2026, net of costs)

| Strategy | CAGR | Vol | Sharpe | Sharpe gap to EW, 95% CI | Max DD | Turnover / yr |
|---|---|---|---|---|---|---|
| Max diversification | 7.0% | 7.1% | 0.79 | [-0.15, +0.28] | -15.4% | 0.8 |
| Risk parity | 7.1% | 7.3% | 0.78 | [-0.11, +0.19] | -15.4% | 0.5 |
| Minimum variance | 6.1% | 6.2% | 0.75 | [-0.25, +0.29] | -15.0% | 0.8 |
| Equal weight | 7.6% | 8.4% | 0.74 | - | -14.4% | 0.4 |
| Markowitz | 7.7% | 10.2% | 0.64 | [-0.49, +0.28] | -17.9% | 2.4 |
| Robust Markowitz | 7.7% | 10.4% | 0.63 | [-0.50, +0.27] | -17.0% | 2.3 |
| Regime switch | 6.8% | 9.0% | 0.62 | [-0.51, +0.26] | -16.0% | 3.4 |

Confidence intervals come from a block bootstrap (6-month blocks) on paired monthly returns.

| Sharpe by sub-period | Mar 2009 - Dec 2017 | Jan 2018 - Nov 2026 |
|---|---|---|
| Minimum variance | 1.45 | 0.25 |
| Max diversification | 1.36 | 0.38 |
| Risk parity | 1.24 | 0.44 |
| Equal weight | 1.00 | 0.53 |
| Markowitz | 0.96 | 0.36 |
| Regime switch | 0.94 | 0.37 |
| Robust Markowitz | 0.90 | 0.40 |

What the numbers say:

- No rule beats equal weight with statistical confidence: every interval contains zero.
- The risk-based rules led in 2009-2017, when bonds and equities moved in opposite
  directions. After 2018, and especially in 2022 when both fell together, the ranking
  reverses and equal weight comes first. The full-period ranking depends on the period chosen.
- Both Markowitz variants trade about 6x more than equal weight and keep one asset at the
  60% cap three months out of four. Shrinking the covariance barely helps: the noise is in
  the expected returns.
- Regime switching does not improve on its calm-market strategy and has the highest turnover.

## Limitations

- The six ETFs are a standard choice today, partly because gold and Treasuries did well over
  this period. The universe itself is picked with hindsight.
- The settings (36-month window, risk aversion 5, 60% cap, regime strategies) were not tuned
  on these results, but they were not validated on separate data either. The app makes it easy
  to tune them on the full history, which would overfit.
- Costs are a flat 5 bps per unit of turnover, with no bid-ask spread or market impact.
- Yahoo adjusted prices are rebuilt by the vendor and can change slightly between downloads.

## Run

```
pip install -r requirements.txt
python main.py              # metrics, sub-periods, reports/performance.png
python main.py --refresh    # download prices again
python -m pytest tests      # look-ahead tests
streamlit run app.py        # interactive version
```

Settings live in `config.yaml`.

## Layout

```
backtest/
  data.py         prices, signal and traded monthly returns, T-bill rate
  strategies.py   allocation rules
  regimes.py      walk-forward Markov-switching regimes
  engine.py       backtest loop, drift and costs
  metrics.py      performance statistics and bootstrap intervals
tests/            look-ahead tests
main.py           command-line run
app.py            Streamlit app
```
