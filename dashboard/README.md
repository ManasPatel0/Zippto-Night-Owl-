# Dashboard Deliverables (M5 + Full M1–M7 Showcase)

**Live Public URL (no login required):** [https://zippto-night-owl-manas.streamlit.app/](https://zippto-night-owl-manas.streamlit.app/)

An interactive executive **Streamlit** application (`dashboard/app.py`) showcasing **all mandatory requirements (`M1`–`M7`) and all 3 Bonus items**:

1. **Tab 1 (`Overview · M1 & M3`):** Weekly trajectory switcher, City leaderboard with progress bars, searchable 12-question explorer + Compact Table with DuckDB SQL (`M3`), and Data Quality Audit Table + Funnel (`M1`).
2. **Tab 2 (`Unit Economics · M2 & M5`):** Waterfall switcher (`Filtered Slice` vs `Control ₹25 vs Free Delivery ₹0`), multi-metric Hour Band × City heatmap, Hour-Band & City tables (`M2`), Store-Level Density vs Break-Even scatter + City→Store drill-down (`M5`), and interactive **CFO Policy & Break-Even Simulator**.
3. **Tab 3 (`Experiment · M4`):** SRM & AA diagnostics, Welch + Mann-Whitney readout with 95% CIs, confidence-banded Weeks 1–8 novelty decay chart, and City Heterogeneity Explorer.
4. **Tab 4 (`CFO Memo & AI · M6 & M7`):** Full formatted **1-page CFO Memo (`M6`)** with city × experiment profitability table, plus **AI Judgment (`M7`)** cards detailing where AI helped, how outputs were cross-verified, and 3 data bugs caught and fixed.
5. **Tab 5 (`Bonus: Halo & Forecast`):** Pre/Post DiD daytime habit check + scoped 4-week Holt-Winters night demand forecast.
6. **Tab 6 (`Bonus: Ask the Data`):** Conversational `st.chat_message` assistant powered by live DuckDB SQL and Plotly charts.

### Run Locally
```bash
streamlit run dashboard/app.py
```
