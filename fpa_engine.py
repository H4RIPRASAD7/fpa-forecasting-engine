"""
FP&A Forecasting Engine
-----------------------
Pick any listed company. The engine pulls its reported annual revenue and
EBIT, then builds what an FP&A analyst actually builds:

  1. Revenue forecast   - 3 years forward under base / best / worst scenarios
  2. Margin bridge      - EBIT forecast from scenario revenue x EBIT margin
  3. Sensitivity table  - EBIT across growth rates and margins
  4. Budget vs actual   - backtest: what last year's "budget" (prior trend)
                          predicted vs what actually happened, with variance

Usage:  python fpa_engine.py RELIANCE.NS "Reliance Industries"
        python fpa_engine.py AAPL "Apple"
        python fpa_engine.py LLOY.L "Lloyds Banking Group"

Data: Yahoo Finance via yfinance. Descriptive modelling only,
not investment advice.
"""

import sys
import numpy as np
import pandas as pd
import yfinance as yf
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

TICKER = sys.argv[1] if len(sys.argv) > 1 else "RELIANCE.NS"
COMPANY = sys.argv[2] if len(sys.argv) > 2 else "Reliance Industries"
SUFFIX = TICKER.rsplit(".", 1)[-1].upper() if "." in TICKER else ""
CURRENCY = {"NS": "INR", "BO": "INR", "L": "GBP"}.get(SUFFIX, "USD")
BASE = TICKER.split(".")[0].upper()
FORECAST_YEARS = 3

# ---------------------------------------------------------------- data
stmt = yf.Ticker(TICKER).income_stmt
rev = stmt.loc["Operating Revenue"].dropna().sort_index()
ebit = stmt.loc["EBIT"].dropna().sort_index()
hist = pd.DataFrame({"revenue": rev, "ebit": ebit}).dropna()
hist["margin"] = hist["ebit"] / hist["revenue"]
hist["growth"] = hist["revenue"].pct_change()
years = [d.year for d in hist.index]
print(f"{COMPANY} ({TICKER})  |  {len(hist)} reported years: {years[0]}-{years[-1]}")
print(hist.assign(revenue_bn=(hist.revenue/1e9).round(1),
                  margin_pct=(hist.margin*100).round(1),
                  growth_pct=(hist.growth*100).round(1))
      [["revenue_bn", "margin_pct", "growth_pct"]].to_string())

# ------------------------------------------------------------- scenarios
n = len(hist) - 1
cagr = (hist.revenue.iloc[-1] / hist.revenue.iloc[0]) ** (1 / n) - 1
vol = hist.growth.std()
margin_now = hist.margin.iloc[-3:].mean()          # 3-yr avg margin
scenarios = {
    "Worst": (max(cagr - vol, -0.05), margin_now - 0.02),
    "Base":  (cagr,                   margin_now),
    "Best":  (cagr + vol,             margin_now + 0.02),
}
print(f"\nRevenue CAGR {cagr:+.1%}  |  growth volatility {vol:.1%}  |  "
      f"avg EBIT margin {margin_now:.1%}")

fc_years = [years[-1] + i for i in range(1, FORECAST_YEARS + 1)]
forecast = {}
for name, (g, m) in scenarios.items():
    revs = [hist.revenue.iloc[-1] * (1 + g) ** i
            for i in range(1, FORECAST_YEARS + 1)]
    forecast[name] = pd.DataFrame(
        {"revenue": revs, "ebit": [r * m for r in revs]}, index=fc_years)
    print(f"{name:5s} growth {g:+.1%}  margin {m:.1%}  ->  "
          f"{fc_years[-1]} revenue {revs[-1]/1e9:,.0f}bn {CURRENCY}, "
          f"EBIT {revs[-1]*m/1e9:,.0f}bn")

# ---------------------------------------------------------- sensitivity
growth_grid = np.arange(cagr - 0.06, cagr + 0.061, 0.02)
margin_grid = np.arange(margin_now - 0.04, margin_now + 0.041, 0.02)
sens = pd.DataFrame(
    [[hist.revenue.iloc[-1] * (1 + g) ** FORECAST_YEARS * m / 1e9
      for m in margin_grid] for g in growth_grid],
    index=[f"{g:+.0%}" for g in growth_grid],
    columns=[f"{m:.0%}" for m in margin_grid])
print(f"\nSensitivity: {fc_years[-1]} EBIT ({CURRENCY} bn) — "
      f"rows = revenue growth, cols = EBIT margin")
print(sens.round(0).to_string())

# ------------------------------------------------------ budget vs actual
# "Budget" for the latest year = prior-year revenue grown at the CAGR
# known before that year. Variance = actual - budget.
prior = hist.iloc[:-1]
prior_cagr = (prior.revenue.iloc[-1] / prior.revenue.iloc[0]) ** \
             (1 / (len(prior) - 1)) - 1
budget_rev = prior.revenue.iloc[-1] * (1 + prior_cagr)
actual_rev = hist.revenue.iloc[-1]
var = actual_rev - budget_rev
print(f"\nBudget vs actual {years[-1]}: budget {budget_rev/1e9:,.0f}bn, "
      f"actual {actual_rev/1e9:,.0f}bn, variance {var/1e9:+,.0f}bn "
      f"({var/budget_rev:+.1%})")

# ---------------------------------------------------------------- chart
BG, TXT, SUB = "#000000", "#ffffff", "#98989f"
GREEN, RED, AMBER = "#30d158", "#ff453a", "#ffd60a"
plt.rcParams["font.family"] = "DejaVu Sans"
fig, (ax, ax2) = plt.subplots(2, 1, figsize=(13, 7.5), dpi=150,
                              gridspec_kw={"height_ratios": [2.4, 1],
                                           "hspace": 0.35})
fig.patch.set_facecolor(BG)
for a in (ax, ax2):
    a.set_facecolor(BG)
    for s in a.spines.values():
        s.set_visible(False)
    a.tick_params(colors=SUB, labelsize=10, length=0)
    a.grid(axis="y", color="#2c2c2e", linewidth=0.7, zorder=0)

fig.text(0.07, 0.945, f"{COMPANY} — FP&A forecast", fontsize=20,
         fontweight="bold", color=TXT)
fig.text(0.07, 0.905,
         f"Revenue CAGR {cagr:+.1%}  ·  EBIT margin {margin_now:.1%}  ·  "
         f"{BASE} · {CURRENCY} bn", fontsize=12, color=SUB)

x_hist = years
ax.bar(x_hist, hist.revenue / 1e9, width=0.55, color="#48484a",
       label="Actual revenue", zorder=3)
style = {"Worst": (RED, "--"), "Base": (GREEN, "-"), "Best": (AMBER, "--")}
for name, (col, ls) in style.items():
    xs = [years[-1]] + fc_years
    ys = [hist.revenue.iloc[-1] / 1e9] + list(forecast[name].revenue / 1e9)
    ax.plot(xs, ys, color=col, linewidth=2.4, linestyle=ls, marker="o",
            markersize=5, markerfacecolor=BG, markeredgewidth=1.8,
            label=f"{name} case", zorder=5)
    ax.annotate(f"{ys[-1]:,.0f}", (xs[-1], ys[-1]), xytext=(8, 0),
                textcoords="offset points", color=col, fontsize=11,
                fontweight="bold", va="center")
ax.set_ylabel(f"Revenue ({CURRENCY} bn)", color=SUB, fontsize=10.5)
ax.legend(loc="upper left", frameon=False, fontsize=10,
          labelcolor=TXT, ncol=4)
ax.set_xticks(x_hist + fc_years)

# sensitivity heatmap
im = ax2.imshow(sens.values, cmap="RdYlGn", aspect="auto")
ax2.set_xticks(range(len(sens.columns)), sens.columns)
ax2.set_yticks(range(len(sens.index)), sens.index)
ax2.set_xlabel("EBIT margin", color=SUB)
ax2.set_ylabel("Growth", color=SUB)
ax2.set_title(f"Sensitivity — {fc_years[-1]} EBIT ({CURRENCY} bn)",
              color=TXT, fontsize=12, loc="left")
for i in range(sens.shape[0]):
    for j in range(sens.shape[1]):
        ax2.text(j, i, f"{sens.values[i, j]:,.0f}", ha="center",
                 va="center", fontsize=9, color="#000000")
ax2.grid(False)

fig.text(0.07, 0.02,
         f"Budget vs actual {years[-1]}: {var/budget_rev:+.1%} variance  ·  "
         f"Source: Yahoo Finance reported financials  ·  "
         f"descriptive model, not investment advice",
         fontsize=9, color=SUB)
fig.subplots_adjust(left=0.07, right=0.96, top=0.86, bottom=0.09)
out = f"{BASE.lower()}_fpa_forecast.png"
plt.savefig(out, dpi=200, facecolor=BG)
print(f"\nChart saved: {out}")

# machine-readable summary for the README
pd.DataFrame({
    "scenario": list(scenarios),
    "growth": [v[0] for v in scenarios.values()],
    "margin": [v[1] for v in scenarios.values()],
    f"revenue_{fc_years[-1]}_bn": [forecast[k].revenue.iloc[-1] / 1e9
                                   for k in scenarios],
    f"ebit_{fc_years[-1]}_bn": [forecast[k].ebit.iloc[-1] / 1e9
                                for k in scenarios],
}).to_csv(f"{BASE.lower()}_forecast_summary.csv", index=False)
sens.to_csv(f"{BASE.lower()}_sensitivity.csv")
