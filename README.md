# Allocation backtest

Compares six long-only allocation rules on a six-ETF multi-asset universe
(SPY, EFA, IEF, TLT, GLD, DBC) with a monthly walk-forward backtest, plus a
regime-switching variant driven by a Markov-switching volatility model.

![Growth and drawdowns](reports/performance.png)

## Method

- Month-end returns from daily adjusted closes (Yahoo Finance, cached in `data/prices.csv`).
- At each month end, weights are estimated on the trailing 36 months and held for the next month.
- Weights drift with prices between rebalances. Turnover is measured against the drifted
  weights and charged 5 bps per unit.
- Strategies: equal weight, minimum variance, Markowitz (sample covariance), Markowitz with
  Ledoit-Wolf covariance, risk parity (equal risk contributions) and maximum diversification.
- Regime switch: robust Markowitz in calm markets, minimum variance when a two-state
  Markov-switching model on SPY puts more than 50% on the high-volatility state. The model is
  refitted every 12 months on data available at the time, and the state comes from filtered
  probabilities, so the signal never uses future data.

## Results (Mar 2009 to Mar 2026, net of costs)

| Strategy | CAGR | Vol | Sharpe | Max DD | Turnover / yr |
|---|---|---|---|---|---|
| Max diversification | 7.3% | 6.9% | 1.06 | -14.9% | 0.7 |
| Minimum variance | 6.2% | 6.0% | 1.05 | -14.9% | 0.7 |
| Risk parity | 7.3% | 7.2% | 1.02 | -16.4% | 0.4 |
| Equal weight | 7.8% | 8.2% | 0.96 | -16.0% | 0.3 |
| Regime switch | 7.7% | 8.7% | 0.90 | -16.8% | 3.3 |
| Markowitz | 8.8% | 10.2% | 0.88 | -20.2% | 2.3 |
| Robust Markowitz | 8.9% | 10.4% | 0.87 | -18.4% | 2.3 |

What stands out:

- The risk-based rules (max diversification, minimum variance, risk parity) give the best
  risk-adjusted returns without using any return forecast.
- Both Markowitz variants earn more but trade about 7x more than equal weight and have one
  asset at the 60% cap in three months out of four. Shrinking the covariance barely helps:
  the noise is in the expected returns.
- Regime switching improves only slightly on its calm-market strategy (Sharpe 0.90 vs 0.87)
  at the cost of the highest turnover, and stays behind the simple risk-based rules.

## Run

```
pip install -r requirements.txt
python main.py              # metrics table + reports/performance.png
python main.py --refresh    # download prices again
streamlit run app.py        # interactive version
```

Settings live in `config.yaml`.

## Layout

```
backtest/
  data.py         prices and monthly returns
  strategies.py   allocation rules
  regimes.py      walk-forward Markov-switching regimes
  engine.py       backtest loop, drift and costs
  metrics.py      performance statistics
main.py           command-line run
app.py            Streamlit app
```
