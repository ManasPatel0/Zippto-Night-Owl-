# Zippto Night Owl — Late-Night Delivery Unit Economics & Experiment Analysis

**Live Public Dashboard (no login):** [https://zippto-night-owl-manas.streamlit.app/](https://zippto-night-owl-manas.streamlit.app/)

End-to-end data quality audit, unit economics build-up, randomized experiment readout, interactive Streamlit dashboard, and CFO decision memo evaluating Zippto's **00:00–04:00 IST Night Owl** launch across 4 cities (`Bengaluru`, `Mumbai`, `Gurugram`, `Hyderabad`).

---

## Executive Verdict

- **Overall Night Unit Economics:** Night orders (`29,343` since launch, `16.89%` share) lose **`-₹21.52 / order`** (`-₹631,513` over 8 weeks) compared to **`+₹97.17 / order`** during the day (`144,383` orders).
- **Why Nights Lose Money (2 Drivers):**
  1. **Free-Delivery Waiver Burns Cash Without Lasting Habit:** Although free delivery raised night orders/user by **`+14.85%`** (`0.7467` vs `0.6501`, `p = 1.66e-10`), it did **not** lift new-user conversion (`21.53%` vs `21.18%`, `p = 0.377`), worsened CM/order by **`₹24.60`** (`-₹8.31` → `-₹32.91`), and its weekly lift decayed from **`+36.57%` in Week 1** to **`-0.03%` in Week 8 (`p = 0.994`)**.
  2. **Hub Fixed-Cost Density in Gurugram & Hyderabad:** With the standard **`₹25` delivery fee (`control`)**, **`Bengaluru` (`+₹10.58/order`)** and **`Mumbai` (`+₹4.31/order`)** are already contribution-margin positive (~40–45 orders/store-night vs ~37.1 break-even), whereas **`Gurugram` (`-₹37.14`)** and **`Hyderabad` (`-₹38.24`)** sit well below break-even (~23 orders/store-night).
- **CFO Decision:** End the blanket free-delivery waiver immediately (test MOV-gated waivers `≥ ₹599`); continue Night Owl at `₹25` fee in Bengaluru & Mumbai; consolidate Gurugram & Hyderabad from 4 night hubs to 2 (or pause) until density exceeds ~37 orders/store-night.

---

## Repository Structure

```
Zippto-Night-Owl/
│
├── data/
│   ├── raw/                        # zippto_night_owl_v1.1 source CSVs, JSON & questions.md
│   ├── processed/                  # Cleaned Parquet & verified M1–M4 CSV summaries
│   └── README.md
│
├── notebooks/
│   ├── 01_Data_Exploration.ipynb   # Raw table schemas, anomaly & refund linkage discovery
│   ├── 02_Data_Cleaning.ipynb      # Deterministic cleaning pipeline & M1 audit waterfall
│   ├── 03_Unit_Economics.ipynb     # M2 margin build-up, M3 12 questions, Halo & 4W forecast
│   └── 04_Experiment_Analysis.ipynb# M4 SRM/AA balance, 95% CIs, MWU robustness & novelty decay
│
├── sql/
│   ├── data_quality.sql            # DuckDB SQL cleaning & before/after reconciliation (M1)
│   ├── business_questions.sql      # Reproducible DuckDB SQL for Q1–Q12 & hour-band margins (M2, M3)
│   └── experiment_analysis.sql     # DuckDB SQL for SRM, primary lift & Weeks 1–8 novelty (M4)
│
├── dashboard/
│   ├── app.py                      # Interactive Streamlit dashboard + Ask-the-Data SQL chat (M5 + Bonus)
│   └── README.md                   # Local run & public no-login Streamlit Cloud deploy guide
│
├── reports/
│   ├── cfo_memo.pdf                # Strict 1-page CFO decision memo (M6)
│   ├── business_analysis.pdf       # Full 5-page report (incl. embedded 1-page CFO memo, M1–M7, Bonus)
│   ├── generate_reports.py         # Reproducible ReportLab PDF generator
│   ├── figures/                    # High-DPI charts embedded in reports
│   └── README.md
│
├── .gitignore
├── README.md
└── requirements.txt
```

---

## Verified Answers to the 12 Business Questions (M3)

| # | Question | Verified Answer |
|---:|---|---|
| 1 | Delivered orders after cleaning (all 16 weeks) | **316,981** |
| 2 | Net GMV by city since launch (ranked) | **1. Bengaluru:** ₹32,123,771.74; **2. Mumbai:** ₹29,164,027.49; **3. Gurugram:** ₹17,017,372.66; **4. Hyderabad:** ₹16,815,852.52 |
| 3 | Share of orders since launch that are night (%) | **16.89%** (29,343 / 173,726) |
| 4 | AOV (GMV) of night and day orders since launch | **Night:** ₹475.08 \| **Day:** ₹575.30 |
| 5 | On-time % for night and day orders since launch | **Night:** 80.31% \| **Day:** 66.58% |
| 6 | Contribution margin / order (night vs day, incl. store-nights) | **Night:** -₹21.52 \| **Day:** +₹97.17 |
| 7 | City with most negative night CM per order | **Hyderabad** (-₹52.14/order) |
| 8 | Night repeat rate (≥ 2 night orders since launch) | **85.72%** (7,687 / 8,968) |
| 9 | Refund rate (refunded GMV % of GMV, night vs day) | **Night:** 2.72% \| **Day:** 1.81% |
| 10 | Duplicate order rows removed | **3,702** total (3,685 non-test + 17 test) |
| 11 | Raw rows stamped in UTC | **102,224** |
| 12 | Experiment night orders / assigned user & % lift | **Free delivery:** 0.7467 \| **Control:** 0.6501 \| **Lift:** +14.85% |

---

## Reproducibility & Dashboard

```bash
pip install -r requirements.txt

# Launch the interactive dashboard locally (or deploy dashboard/app.py on Streamlit Community Cloud)
streamlit run dashboard/app.py

# Regenerate the 1-page CFO memo and 5-page business analysis PDFs
python reports/generate_reports.py
```

For public no-login submission on Streamlit Community Cloud, point [share.streamlit.io](https://share.streamlit.io/) to `ManasPatel0/Zippto-Night-Owl-`, branch `main`, main file `dashboard/app.py`.
