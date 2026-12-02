"""streamlit run app.py"""

import pandas as pd
import plotly.express as px
import streamlit as st

from backtest import load_config
from backtest.data import load_prices, monthly_returns
from backtest.engine import run_all
from backtest.metrics import drawdown, table

st.set_page_config(page_title="Allocation backtest", layout="wide")
cfg = load_config()

with st.sidebar:
    st.header("Settings")
    cfg["window_months"] = st.slider("Estimation window (months)", 12, 120, cfg["window_months"], 6)
    cfg["cost_bps"] = st.slider("Transaction cost (bps)", 0, 50, cfg["cost_bps"])
    cfg["risk_aversion"] = st.slider("Risk aversion (Markowitz)", 1.0, 20.0, cfg["risk_aversion"], 0.5)
    cfg["max_weight"] = st.slider("Max weight (Markowitz)", 0.2, 1.0, cfg["max_weight"], 0.05)


@st.cache_data(show_spinner="Running backtest…")
def backtest(settings):
    cfg_ = {**cfg, **dict(settings)}
    prices = load_prices(cfg_["tickers"], cfg_["start"], cfg_["prices_csv"])
    return run_all(monthly_returns(prices), cfg_)


keys = ("window_months", "cost_bps", "risk_aversion", "max_weight")
results, p_stress = backtest(tuple((k, cfg[k]) for k in keys))
first = next(iter(results.values()))["returns"].index

st.title("Allocation backtest")
st.caption(
    f"{', '.join(cfg['tickers'])} · monthly rebalancing · "
    f"{first[0]:%b %Y} to {first[-1]:%b %Y} · net of costs"
)

stats = table(results, cfg["risk_free"])
pct = ["CAGR", "Volatility", "Max drawdown"]
st.dataframe(
    stats.style.format("{:.1%}", subset=pct).format("{:.2f}", subset=stats.columns.difference(pct)),
    width="stretch",
)

shown = st.multiselect("Strategies", list(results), default=list(results))
growth = pd.DataFrame({k: (1 + results[k]["returns"]).cumprod() for k in shown})
dd = pd.DataFrame({k: drawdown(results[k]["returns"]) for k in shown})

left, right = st.columns(2)
left.plotly_chart(px.line(growth, title="Growth of 1", labels={"value": "", "variable": ""}), width="stretch")
right.plotly_chart(
    px.line(dd, title="Drawdown", labels={"value": "", "variable": ""}).update_yaxes(tickformat=".0%"),
    width="stretch",
)

left, right = st.columns(2)
pick = left.selectbox("Weights of", list(results), index=list(results).index("risk_parity"))
left.plotly_chart(
    px.area(results[pick]["weights"], labels={"value": "", "variable": ""}).update_yaxes(tickformat=".0%"),
    width="stretch",
)
right.markdown("**Probability of the stressed regime** (SPY, known at each date)")
right.plotly_chart(
    px.area(p_stress.dropna(), labels={"value": "", "index": ""}).update_layout(showlegend=False),
    width="stretch",
)
