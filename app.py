"""Streamlit front-end for the FP&A Forecasting Engine.

Run: streamlit run app.py
Deploys free on Streamlit Community Cloud straight from the GitHub repo.
"""
import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
import yfinance as yf

GREEN, RED, AMBER, GREY, CARD = "#30d158", "#ff453a", "#ffd60a", "#98989f", "#1c1c1e"

st.set_page_config(page_title="FP&A Forecasting Engine", layout="wide",
                   page_icon="📈")
st.markdown("""
<style>
  .block-container {padding-top: 1.6rem; max-width: 100%; padding-left: 3rem; padding-right: 3rem;}
  h1 {font-size: 2.4rem !important; letter-spacing: -0.02em;}
  [data-testid="stMetric"] {
      background: #1c1c1e; border: 1px solid #2c2c2e;
      border-radius: 16px; padding: 18px 20px;}
  [data-testid="stMetricLabel"] {color: #98989f;}
  [data-testid="stMetricValue"] {font-size: 1.9rem; font-weight: 700;}
  .stTextInput input, .stSlider {border-radius: 12px;}
  div[data-testid="stDataFrame"] {border-radius: 14px; overflow: hidden;}
  hr {border-color: #2c2c2e;}
</style>
""", unsafe_allow_html=True)

st.title("📈 FP&A Forecasting Engine")
st.caption("Scenario revenue forecast · margin bridge · sensitivity · "
           "budget vs actual — for any listed company.")

col1, col3 = st.columns([3, 1])
ticker = col1.text_input("Ticker", "RELIANCE.NS",
                         help="e.g. RELIANCE.NS, TCS.NS, AAPL, LLOY.L")
years_fwd = col3.slider("Forecast years", 1, 5, 3)


@st.cache_data(ttl=3600)
def company_name(tk):
    try:
        info = yf.Ticker(tk).info
        return info.get("longName") or info.get("shortName") or tk
    except Exception:
        return tk


company = company_name(ticker.strip().upper())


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
suffix = ticker.rsplit(".", 1)[-1].upper() if "." in ticker else ""
currency = {"NS": "INR", "BO": "INR", "L": "GBP"}.get(suffix, "USD")

chg = hist.growth.iloc[-1]
chg_col = GREEN if chg >= 0 else RED
st.markdown(
    f"<div style='font-size:1.6rem;font-weight:700'>{company}</div>"
    f"<div style='font-size:3.2rem;font-weight:800;line-height:1.05'>"
    f"{hist.revenue.iloc[-1]/1e9:,.0f} <span style='font-size:1.4rem;"
    f"color:#98989f'>{currency} bn revenue</span></div>"
    f"<div style='font-size:1.25rem;font-weight:700;color:{chg_col}'>"
    f"{chg:+.1%} <span style='color:#98989f;font-weight:400'>"
    f"latest year · CAGR {cagr:+.1%} · EBIT margin {margin:.1%}</span></div>",
    unsafe_allow_html=True)
st.write("")
m1, m2, m3, m4 = st.columns(4)
m1.metric(f"Revenue {last_year}", f"{hist.revenue.iloc[-1]/1e9:,.0f} bn",
          f"{hist.growth.iloc[-1]:+.1%} YoY")
m2.metric("Revenue CAGR", f"{cagr:+.1%}")
m3.metric("Growth volatility", f"{vol:.1%}")
m4.metric("Avg EBIT margin", f"{margin:.1%}")

scenarios = {"Worst": (max(cagr - vol, -0.05), margin - 0.02, RED, "dash"),
             "Base": (cagr, margin, GREEN, "solid"),
             "Best": (cagr + vol, margin + 0.02, AMBER, "dash")}
rows = []
fig = go.Figure()
fig.add_bar(x=[d.year for d in hist.index], y=hist.revenue / 1e9,
            name="Actual revenue", marker_color="#4a5d75",
            hovertemplate="%{x}: %{y:,.0f} bn<extra></extra>")
for name, (g, m, col, dash) in scenarios.items():
    revs = [hist.revenue.iloc[-1] * (1 + g) ** i
            for i in range(1, years_fwd + 1)]
    xs = [last_year] + [last_year + i for i in range(1, years_fwd + 1)]
    ys = [hist.revenue.iloc[-1] / 1e9] + [r / 1e9 for r in revs]
    rgb = tuple(int(col[i:i+2], 16) for i in (1, 3, 5))
    if name == "Base":
        fig.add_scatter(x=xs, y=ys, fill="tozeroy",
                        fillcolor=f"rgba{rgb + (0.16,)}",
                        line=dict(width=0), showlegend=False,
                        hoverinfo="skip")
    fig.add_scatter(x=xs, y=ys, name=f"{name} case", mode="lines+markers",
                    line=dict(color=col, width=3.5, dash=dash, shape="spline",
                              smoothing=0.6),
                    marker=dict(size=9, color="#000000",
                                line=dict(color=col, width=2.5)),
                    hovertemplate="%{x}: %{y:,.0f} bn<extra></extra>")
    fig.add_annotation(x=xs[-1], y=ys[-1], text=f"{ys[-1]:,.0f}",
                       showarrow=False, xshift=40, font=dict(
                           color=col, size=16, family="Arial Black"))
    rows.append({"Scenario": name, "Growth": f"{g:+.1%}",
                 "EBIT margin": f"{m:.1%}",
                 f"Revenue {last_year + years_fwd} (bn)":
                     round(revs[-1] / 1e9),
                 f"EBIT {last_year + years_fwd} (bn)":
                     round(revs[-1] * m / 1e9)})
fig.update_layout(
    template="plotly_dark", paper_bgcolor="#000000",
    plot_bgcolor="#000000", height=560,
    title=dict(text=f"Revenue: actual vs scenarios ({currency} bn)",
               font=dict(size=20)),
    legend=dict(orientation="h", y=1.1, x=0, font=dict(size=14)),
    xaxis=dict(dtick=1, gridcolor="#1c1c1e", tickfont=dict(size=14)),
    yaxis=dict(gridcolor="#2c2c2e", tickfont=dict(size=14)),
    margin=dict(l=10, r=90, t=80, b=10), hovermode="x unified")
st.plotly_chart(fig, use_container_width=True)
st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)

st.divider()
st.subheader(f"Sensitivity — {last_year + years_fwd} EBIT ({currency} bn)")
st.caption("Rows: annual revenue growth · Columns: EBIT margin")
growth_grid = np.arange(cagr - 0.06, cagr + 0.061, 0.02)
margin_grid = np.arange(margin - 0.04, margin + 0.041, 0.02)
sens = pd.DataFrame(
    [[round(hist.revenue.iloc[-1] * (1 + g) ** years_fwd * m / 1e9)
      for m in margin_grid] for g in growth_grid],
    index=[f"{g:+.0%}" for g in growth_grid],
    columns=[f"{m:.0%}" for m in margin_grid])
heat = go.Figure(go.Heatmap(
    z=sens.values, x=sens.columns, y=sens.index,
    colorscale=[[0, "#3d0c11"], [0.35, "#7f1d2d"], [0.55, "#57451a"], [0.75, "#1d4d2e"], [1, "#30d158"]],
    text=[[f"{v:,}" for v in row] for row in sens.values],
    texttemplate="%{text}", textfont=dict(size=13, color="#ffffff"),
    hovertemplate="Growth %{y}, margin %{x}: %{z:,} bn<extra></extra>",
    showscale=False))
heat.update_layout(template="plotly_dark", paper_bgcolor="#000000",
                   plot_bgcolor="#000000", height=360,
                   xaxis_title="EBIT margin", yaxis_title="Growth",
                   margin=dict(l=10, r=10, t=20, b=10))
st.plotly_chart(heat, use_container_width=True)

st.divider()
prior = hist.iloc[:-1]
prior_cagr = (prior.revenue.iloc[-1] / prior.revenue.iloc[0]) ** \
             (1 / (len(prior) - 1)) - 1
budget = prior.revenue.iloc[-1] * (1 + prior_cagr)
var = hist.revenue.iloc[-1] - budget
st.subheader(f"Budget vs actual {last_year}")
b1, b2, b3 = st.columns(3)
b1.metric("Trend budget", f"{budget/1e9:,.0f} bn")
b2.metric("Actual", f"{hist.revenue.iloc[-1]/1e9:,.0f} bn")
b3.metric("Variance", f"{var/1e9:+,.0f} bn", f"{var/budget:+.1%}")
st.caption("Source: Yahoo Finance reported financials. Trend model — "
           "descriptive only, not investment advice.")
