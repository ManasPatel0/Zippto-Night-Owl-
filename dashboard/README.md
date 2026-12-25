# Dashboard Deliverables (M5 + Clickable M1–M7 & Bonus Views)

**Live Public URL (no login required):** [https://zippto-night-owl-manas.streamlit.app/](https://zippto-night-owl-manas.streamlit.app/)

An interactive executive **Streamlit** application (`dashboard/app.py`) with **clickable top-bar buttons** (`Overview`, `M1`–`M7`, and `Bonus`) so evaluators can jump straight to any requirement:

1. **🏠 Overview:** Executive Verdict Cards, Weekly Trajectory metric switcher, City Leaderboard, and M3 12-Question Explorer.
2. **✅ M1 Data Quality:** Audit table, raw→clean reconciliation funnel (`340,249 → 316,981`), UTC→IST midnight window rescue (`15,729` orders), and DuckDB SQL viewer.
3. **✅ M2 Unit Economics:** Waterfall (`Filtered Slice` vs `Control ₹25 vs Free Delivery ₹0`), Hour Band × City matrix, and Hour-Band / Night-City tables.
4. **✅ M3 12 Questions:** Keyword-searchable cards + Compact Answer Table + reproducible DuckDB SQL.
5. **✅ M4 Experiment:** SRM & AA validation, Welch + Mann-Whitney readout with 95% CIs, Weeks 1–8 novelty decay chart, and City Heterogeneity Explorer.
6. **✅ M5 Drill-Down & Sim:** Store-Level Density vs Break-Even (`37.0` orders/store-night) scatter, City → Store drill-down, and interactive **CFO Policy & Break-Even Simulator**.
7. **✅ M6 CFO Memo:** Formatted 1-page CFO Decision Memo + City × Arm profitability table + sidebar PDF download.
8. **✅ M7 AI Judgment:** Structured 3-card AI judgment (where AI helped, verification, and 3 concrete failures fixed).
9. **🌟 Bonus:** Daytime Habit Halo DiD chart, scoped 4-Week Holt-Winters forecast, and conversational DuckDB **"Ask the Data" Chat**.

### Run Locally
```bash
streamlit run dashboard/app.py
```
