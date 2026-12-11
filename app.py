"""Streamlit front-end for the FP&A Forecasting Engine.

Run: streamlit run app.py
Deploys free on Streamlit Community Cloud straight from the GitHub repo.
"""
import numpy as np
import pandas as pd
import streamlit as st
import yfinance as yf

st.set_page_config(page_title="FP&A Forecasting Engine", layout="wide")
st.title("FP&A Forecasting Engine")
st.caption("Scenario revenue forecast, margin bridge, sensitivity and "
           "budget-vs-actual — for any listed company.")

col1, col2 = st.columns(2)
ticker = col1.text_input("Ticker (e.g. RELIANCE.NS, TCS.NS, AAPL, LLOY.L)",
                         "RELIANCE.NS")
company = col2.text_input("Company name", "Reliance Industries")
years_fwd = st.slider("Forecast years", 1, 5, 3)


@st.cache_data(ttl=3600)
def load(tk):
    stmt = yf.Ticker(tk).income_stmt
    hist = pd.DataFrame({
        "revenue": stmt.loc["Operating Revenue"],
        "ebit": stmt.loc["EBIT"],
    }).dropna().sort_index()
    hist["margin"] = hist.ebit / hist.revenue
    hist["growth"] = hist.revenue.pct_change()
    return hist


try:
    hist = load(ticker.strip().upper())
except Exception as e:
    st.error(f"Could not load financials for {ticker}: {e}")
    st.stop()

cagr = (hist.revenue.iloc[-1] / hist.revenue.iloc[0]) ** \
       (1 / (len(hist) - 1)) - 1
vol = hist.growth.std()
margin = hist.margin.iloc[-3:].mean()
last_year = hist.index[-1].year

m1, m2, m3 = st.columns(3)
m1.metric("Revenue CAGR", f"{cagr:+.1%}")
m2.metric("Growth volatility", f"{vol:.1%}")
m3.metric("Avg EBIT margin", f"{margin:.1%}")

scenarios = {"Worst": (max(cagr - vol, -0.05), margin - 0.02),
             "Base": (cagr, margin),
             "Best": (cagr + vol, margin + 0.02)}
rows, chart = [], pd.DataFrame({"Actual": hist.revenue / 1e9})
chart.index = [d.year for d in hist.index]
for name, (g, m) in scenarios.items():
    revs = [hist.revenue.iloc[-1] * (1 + g) ** i
            for i in range(1, years_fwd + 1)]
    chart[name] = pd.Series(
        [hist.revenue.iloc[-1] / 1e9] + [r / 1e9 for r in revs],
        index=[last_year] + [last_year + i
                             for i in range(1, years_fwd + 1)])
    rows.append({"Scenario": name, "Growth": f"{g:+.1%}",
                 "Margin": f"{m:.1%}",
                 f"Revenue {last_year + years_fwd} (bn)":
                     round(revs[-1] / 1e9),
                 f"EBIT {last_year + years_fwd} (bn)":
                     round(revs[-1] * m / 1e9)})

st.subheader(f"{company} — revenue: actual vs scenarios (bn)")
st.line_chart(chart)
st.dataframe(pd.DataFrame(rows), use_container_width=True)

st.subheader(f"Sensitivity — {last_year + years_fwd} EBIT (bn)")
growth_grid = np.arange(cagr - 0.06, cagr + 0.061, 0.02)
margin_grid = np.arange(margin - 0.04, margin + 0.041, 0.02)
sens = pd.DataFrame(
    [[round(hist.revenue.iloc[-1] * (1 + g) ** years_fwd * m / 1e9)
      for m in margin_grid] for g in growth_grid],
    index=[f"{g:+.0%}" for g in growth_grid],
    columns=[f"{m:.0%}" for m in margin_grid])
st.dataframe(sens.style.background_gradient(cmap="RdYlGn"),
             use_container_width=True)

prior = hist.iloc[:-1]
prior_cagr = (prior.revenue.iloc[-1] / prior.revenue.iloc[0]) ** \
             (1 / (len(prior) - 1)) - 1
budget = prior.revenue.iloc[-1] * (1 + prior_cagr)
var = hist.revenue.iloc[-1] - budget
st.subheader(f"Budget vs actual {last_year}")
st.metric("Variance", f"{var / 1e9:+,.0f} bn",
          f"{var / budget:+.1%} vs trend budget")
st.caption("Source: Yahoo Finance reported financials. Trend model, "
           "not investment advice.")
