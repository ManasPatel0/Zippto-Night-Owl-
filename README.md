# Zippto Night Owl — Late-Night Delivery Unit Economics & Experiment Analysis

Analysis of Zippto's **Night Owl** (00:00–04:00 IST) 10-minute grocery delivery launch across 4 cities, evaluating data quality, unit economics, experiment lift from waived delivery fees, and a data-backed CFO recommendation.

---

## Business Context

Zippto launched midnight-to-4 AM delivery across 4 cities 8 weeks ago (on **28 September 2026, 00:00 IST**) and waived the delivery fee for a random 50% of users:
- **CFO hypothesis:** Late-night deliveries burn cash due to low order density, higher night rider payouts, and fixed dark-store operating costs.
- **Growth hypothesis:** Late-night orders build customer habit and drive retention/order frequency.

---

## Project Structure

```
Zippto-Night-Owl/
│
├── data/
│   └── README.md                   # Dataset schema, timeline & cleaning definitions
│
├── notebooks/
│   ├── 01_Data_Exploration.ipynb   # Schema audit, missingness, anomalies & distributions
│   ├── 02_Data_Cleaning.ipynb      # Reproducible cleaning pipeline & before/after counts (M1)
│   ├── 03_Unit_Economics.ipynb     # Margin build-up by hour/city & 12 business questions (M2, M3)
│   └── 04_Experiment_Analysis.ipynb# Randomization check, lift, CIs & novelty effect (M4)
│
├── sql/
│   ├── data_quality.sql            # SQL checks & cleaning logic for planted data issues (M1)
│   ├── business_questions.sql      # Queries for all 12 business questions & margin build-up (M2, M3)
│   └── experiment_analysis.sql     # SQL readout for A/B experiment metrics & weekly cohorts (M4)
│
├── dashboard/
│   └── README.md                   # Dashboard specs (Power BI / Streamlit live public link) (M5)
│
├── reports/
│   └── README.md                   # Deliverables guide for business_analysis.pdf & cfo_memo.pdf (M6, M7)
│
├── .gitignore
├── README.md
└── requirements.txt
```

---

## Mandatory Requirements Checklist

- **M1 — Data Quality:** Audit and fix duplicates, city spelling inconsistencies, mixed UTC/IST timestamps, negative refund rows, and test orders, with exact row counts before and after.
- **M2 — Unit Economics:** Full margin build-up (`GMV -> Net Revenue after discounts -> Rider, Packaging & Night Store Costs`, including zero-order store-nights) by hour band and city.
- **M3 — The 12 Business Questions:** Answer table with reproducible SQL queries and matching numbers across repo, report, and dashboard.
- **M4 — Experiment Readout:** Randomization/SRM check, impact on conversion, frequency, AOV, and margin with significance tests & 95% confidence intervals, plus weekly novelty-effect analysis.
- **M5 — Live Dashboard:** Public no-login interactive dashboard with orders, GMV, AOV, margin/order, repeat rate, and on-time %, filtered by city, hour band, week, and experiment group with drill-down.
- **M6 — CFO Memo (1 Page):** Clear Go / No-Go / Conditional decision backed by 3 quantitative pieces of evidence and key risks.
- **M7 — AI Judgment:** Document where AI helped, how outputs were verified, and one specific instance where AI was wrong.
- **Bonus:** Daytime halo analysis (do night users order more during the day?), 4-week night demand forecast, and interactive "Ask the Data" chat.

---

## Key Definitions

- **Night Window:** Orders placed `00:00` to `04:00` IST.
- **Day Window:** All orders outside `00:00` to `04:00` IST.
- **Since Launch:** Orders placed on or after `2026-09-28 00:00:00 IST`.
- **Analysis Scope:** Cleaned, **delivered** orders (unless a question explicitly refers to raw counts or refunds).

---

## Setup

```bash
pip install -r requirements.txt
```
