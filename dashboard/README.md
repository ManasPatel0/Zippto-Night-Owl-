# Dashboard Deliverables (M5)

## Live Dashboard (`dashboard/app.py`)

An interactive **Streamlit** application (`dashboard/app.py`) built directly on the cleaned dataset (`data/processed/orders_delivered_clean.parquet`) and verified M1–M4 outputs.

### Features Included (M5 + Bonus)
- **KPI Strip:** Delivered Orders, Gross & Net GMV, AOV, Contribution Margin per Order (with store-night fixed cost allocation), Repeat Rate, and On-Time %
- **Sidebar Filters:** Time Period (`Since Launch Weeks 9–16`, `All 16 Weeks`, `Pre-Launch`), Weeks, Cities, Night/Day Window, Granular Hour Bands, and Experiment Group
- **Tabs & Drill-Down:**
  1. **Overview & 12 Questions:** Weekly trend, city table, verified M3 12-question answer key, and M1 data quality audit waterfall
  2. **Unit Economics & Drill-Down:** Per-order Margin Waterfall, Hour Band × City heatmap, and interactive **City → Store** drill-down vs break-even store density (`~37.1` orders/store-night)
  3. **Experiment & Novelty Effect:** SRM/AA validation, 95% CIs, **Weeks 1–8 novelty decay chart**, and City × Experiment interaction
  4. **Bonus — Daytime Halo & 4-Week Forecast:** DiD daytime spillover check and Holt-Winters 28-day night demand forecast
  5. **Bonus — "Ask the Data" Chat:** Live DuckDB SQL query assistant over the cleaned dataset

### Run Locally
```bash
streamlit run dashboard/app.py
```

### Deploy Public No-Login Link (Streamlit Community Cloud)
1. Go to [share.streamlit.io](https://share.streamlit.io/) and sign in with GitHub (`ManasPatel0`).
2. Click **Create app** -> select repo `ManasPatel0/Zippto-Night-Owl-`, branch `main`, and main file path `dashboard/app.py`.
3. Click **Deploy** (uses `requirements.txt` and reads files directly from the repo — opens in any incognito browser without login).
