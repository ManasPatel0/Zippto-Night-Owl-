# Dashboard Deliverables (M5)

**Live Public URL (no login required):** [https://zippto-night-owl-manas.streamlit.app/](https://zippto-night-owl-manas.streamlit.app/)

An interactive executive **Streamlit** application (`dashboard/app.py`) built directly on `data/processed/orders_delivered_clean.parquet` and verified M1–M4 outputs.

### Key Capabilities (M5 + Bonus)
- **Executive Hero Banner & Decision Cards:** Instant summary of Night Unit Economics, Free-Delivery Novelty Decay, and CFO Action Plan
- **Interactive Slice Presets & Sidebar Filters:** One-click presets + granular filters for Weeks, Cities, Night/Day Window, Hour Bands, and Experiment Group
- **Download Center:** One-click downloads for `cfo_memo.pdf`, `business_analysis.pdf`, and `answers_12_questions.csv`
- **5 Interactive Tabs:**
  1. **Executive Overview & 12 Questions:** Weekly metric switcher (`Orders`, `Net GMV`, `Avg CM/Order`), City leaderboard with progress bars, searchable Q1–Q12 explorer with expandable DuckDB SQL, and M1 cleaning funnel
  2. **Unit Economics & Policy Simulator:** Per-order Waterfall (single-slice or Control vs Free Delivery comparison), Hour Band × City multi-metric heatmap, Store-Level Density vs Break-Even (`37.0` orders/store-night) scatter & drill-down table, and interactive **CFO Policy & Break-Even Simulator** with scenario presets
  3. **Experiment & Novelty Lab:** SRM/AA verification cards, confidence-banded Weeks 1–8 novelty decay chart, and city heterogeneity explorer
  4. **Bonus — Daytime Halo & 4-Week Forecast:** Pre/Post DiD daytime spillover comparison and scoped Holt-Winters 28-day forecast
  5. **Bonus — "Ask the Data" AI/SQL Chat:** Conversational `st.chat_message` assistant backed by live DuckDB SQL and auto-generated Plotly charts

### Run Locally
```bash
streamlit run dashboard/app.py
```
