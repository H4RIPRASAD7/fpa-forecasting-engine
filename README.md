# FP&A Forecasting Engine

A dynamic financial planning & analysis model in Python. Pick any listed
company and it builds the core FP&A workflow from reported financials:

1. **Revenue forecast** — 3 years forward under base / best / worst scenarios,
   driven by the company's own revenue CAGR and growth volatility
2. **Margin bridge** — EBIT forecast from scenario revenue × EBIT margin
3. **Sensitivity table** — forecast EBIT across growth rates and margins
4. **Budget vs actual** — backtest: what a trend-based "budget" predicted for
   the latest year vs what actually happened, with variance

![Reliance Industries FP&A forecast](reliance_fpa_forecast.png)

## Example run — Reliance Industries (RELIANCE.NS)

- Reported revenue CAGR **+6.4%**, average EBIT margin **13.7%**
- 2029 revenue: worst ₹11,512bn · base ₹12,733bn · best ₹14,037bn
- Budget vs actual 2026: **+4.5% variance** (actual beat trend budget)

The same engine runs unchanged on any ticker — TCS, Apple, Lloyds, etc.
Currency and labels follow the ticker suffix (`.NS`/`.BO` INR, `.L` GBP,
otherwise USD).

## Run it

```bash
pip install -r requirements.txt
python fpa_engine.py RELIANCE.NS "Reliance Industries"
python fpa_engine.py AAPL "Apple"
```

Or use the interactive Streamlit app:

```bash
streamlit run app.py
```

## Method

- **Base case** growth = historical revenue CAGR; margin = 3-year average
  EBIT margin
- **Best / worst** growth = CAGR ± historical growth volatility;
  margin ± 2pp
- **Sensitivity** flexes growth (±6pp) against margin (±4pp) on final-year EBIT
- **Budget vs actual** sets the latest year's budget from the CAGR known
  before that year, then measures variance — the same discipline as a
  rolling forecast review

## Limitations

- Trend extrapolation, not driver-based forecasting: no segment, price/volume
  or guidance inputs
- Short reported history from the data source (typically 4 annual periods)
- Descriptive modelling only — not investment advice

## Stack

Python · pandas · NumPy · yfinance · matplotlib · Streamlit
