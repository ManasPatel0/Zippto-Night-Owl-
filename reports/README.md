# Reports Directory (M6 & M7)

Generated PDF deliverables (reproducible via `python reports/generate_reports.py`):

1. **`cfo_memo.pdf`** (1 page — M6)
   - Clear executive recommendation (end free-delivery waiver immediately; retain Night Owl at ₹25 delivery fee in Bengaluru & Mumbai; consolidate Gurugram & Hyderabad from 4 hubs to 2 or pause until >37 orders/store-night)
   - 3 quantitative pieces of evidence + city-by-arm unit economics table + risks & actions

2. **`business_analysis.pdf`** (5 pages — Complete Report)
   - Page 1: Embedded 1-page CFO Memo
   - Page 2: M1 Data Quality Audit (`340,249` raw -> `316,981` cleaned delivered) & M2 Unit Economics by Hour Band & City
   - Page 3: M3 Answer Table for all 12 Business Questions with reproducible DuckDB SQL
   - Page 4: M4 Experiment Readout (SRM, AA balance, 95% CIs, Mann-Whitney robustness, Weeks 1–8 novelty decay)
   - Page 5: Bonus Daytime Halo & 4-Week Night Demand Forecast + M7 AI Judgment
