# 🦉 Zippto Night Owl — Late-Night Delivery Unit Economics & Experiment Analysis

[![Live Dashboard](https://img.shields.io/badge/Live%20Dashboard-Streamlit%20App-FF4B4B?style=for-the-badge&logo=streamlit&logoColor=white)](https://zippto-night-owl-manas.streamlit.app/)
[![Business Report](https://img.shields.io/badge/Full%20Report-5--Page%20PDF-1E3A5F?style=for-the-badge&logo=adobeacrobatreader&logoColor=white)](https://github.com/ManasPatel0/Zippto-Night-Owl-/blob/main/reports/business_analysis.pdf)
[![CFO Memo](https://img.shields.io/badge/CFO%20Memo-1--Page%20PDF-059669?style=for-the-badge&logo=adobeacrobatreader&logoColor=white)](https://github.com/ManasPatel0/Zippto-Night-Owl-/blob/main/reports/cfo_memo.pdf)

End-to-end data quality audit, unit economics build-up, randomized experiment readout, interactive Streamlit dashboard, and CFO decision memo evaluating Zippto's **00:00–04:00 IST Night Owl** launch across 4 cities (`Bengaluru`, `Mumbai`, `Gurugram`, `Hyderabad`).

---

## 🧭 Evaluation Checklist Map (`M1`–`M7` + Bonus)

Every requirement is reproducible across the repository **and** explorable interactively inside the live Streamlit dashboard:

| Req | Deliverable | Repo Implementation | Live Dashboard Tab |
|---|---|---|---|
| **M1** | Data Quality Audit (before/after counts & fixes) | [02_Data_Cleaning.ipynb](notebooks/02_Data_Cleaning.ipynb) · [data_quality.sql](sql/data_quality.sql) | **Tab 1:** `Overview · M1 & M3` |
| **M2** | Unit Economics by Hour Band & City | [03_Unit_Economics.ipynb](notebooks/03_Unit_Economics.ipynb) · [business_questions.sql](sql/business_questions.sql) | **Tab 2:** `Unit Economics · M2 & M5` |
| **M3** | The 12 Business Questions + Queries | [business_questions.sql](sql/business_questions.sql) · [answers_12_questions.csv](data/processed/answers_12_questions.csv) | **Tab 1:** `Overview · M1 & M3` |
| **M4** | Free-Delivery Experiment & Novelty Decay | [04_Experiment_Analysis.ipynb](notebooks/04_Experiment_Analysis.ipynb) · [experiment_analysis.sql](sql/experiment_analysis.sql) | **Tab 3:** `Experiment · M4` |
| **M5** | Interactive Filtered Dashboard + Drill-Down | [dashboard/app.py](dashboard/app.py) | **All Tabs + Tab 2 Store Drill-Down & Simulator** |
| **M6** | 1-Page CFO Decision Memo | [cfo_memo.pdf](reports/cfo_memo.pdf) · [business_analysis.pdf](reports/business_analysis.pdf) (Page 1) | **Tab 4:** `CFO Memo & AI · M6 & M7` |
| **M7** | AI Judgment (Helped, Verified, Failed) | [business_analysis.pdf](reports/business_analysis.pdf) (Page 5) | **Tab 4:** `CFO Memo & AI · M6 & M7` |
| **Bonus** | Daytime Halo · 4-Week Forecast · Ask-the-Data Chat | [03_Unit_Economics.ipynb](notebooks/03_Unit_Economics.ipynb) · [dashboard/app.py](dashboard/app.py) | **Tab 5 & Tab 6** |

---

## Executive Verdict

- **Overall Night Unit Economics:** Night orders (`29,343` since launch, `16.89%` share) lose **`-₹21.52 / order`** (`-₹631,513` over 8 weeks) compared to **`+₹97.17 / order`** during the day (`144,383` orders).
- **Driver 1 — Free-Delivery Waiver Burns Cash Without Lasting Habit:** Waiving the `₹25` fee raised night orders/user by **`+14.85%`** (`0.7467` vs `0.6501`, `p = 1.66e-10`), **but** did not lift conversion (`21.53%` vs `21.18%`, `p = 0.377`), worsened unit margin by **`₹24.60/order`** (`-₹8.31` → `-₹32.91`), drove zero daytime halo (`+0.95%, p = 0.275`), and decayed from **`+36.57%` in Week 1** to **`-0.03%` in Week 8 (`p = 0.994`)**.
- **Driver 2 — Store-Night Density in Gurugram & Hyderabad:** Under the standard **`₹25` delivery fee (`control`)**, **`Bengaluru` (`+₹10.58/order`)** and **`Mumbai` (`+₹4.31/order`)** are already contribution-margin positive (~40–45 orders/store-night vs ~37.0 paid break-even), whereas **`Gurugram` (`-₹37.14`)** and **`Hyderabad` (`-₹38.24`)** sit below break-even (~23 orders/store-night).
- **CFO Decision:** End the blanket free-delivery waiver immediately (test MOV-gated waivers `≥ ₹599`); retain Night Owl at `₹25` fee in Bengaluru & Mumbai; consolidate Gurugram & Hyderabad from 4 night hubs to 2 (or pause) until density exceeds 37 orders/store-night.

---

## Visual Highlights

![Unit Economics Breakdown](reports/figures/unit_economics_breakdown.png)
![Experiment Novelty Decay](reports/figures/experiment_novelty_decay.png)
![4-Week Night Demand Forecast](reports/figures/night_demand_forecast.png)

---

## Interactive Findings Summary (Click to Expand)

<details>
<summary><b>M1: Data Quality Audit (340,249 Raw → 316,981 Clean Delivered Orders)</b></summary>

| Issue | Rows Affected | Before | After | Fix Applied |
|---|---:|---:|---:|---|
| Raw rows in `orders.csv` | 340,249 | 340,249 | 340,249 | Baseline raw extract |
| Mixed UTC timestamps (`legacy_pos`) | 102,224 | 340,249 | 340,249 | Parsed UTC (`...Z`) and converted to `Asia/Kolkata` (`+05:30` IST) |
| City spelling variants | 102,359 | 340,249 | 340,249 | Normalized aliases/casing/whitespace to 4 canonical cities |
| Duplicate `order_id` rows | 3,702 | 340,249 | 336,547 | Deduplicated on `order_id` (`1,133` exact + `2,569` cross-system/city) |
| Test / QA orders (`is_test=True`) | 900 | 336,547 | 335,647 | Removed `C_TEST_QA` records (`917` raw rows / `900` unique) |
| Negative refund rows (`-R`) | 10,005 | 335,647 | 325,642 | Linked via parent `order_id` so refund inherits parent IST time & window |
| Cancelled orders excluded | 8,661 | 325,642 | 316,981 | Filtered to `status == 'DELIVERED'` |

</details>

<details>
<summary><b>M3: Verified Answers to All 12 Business Questions</b></summary>

| # | Question | Verified Answer |
|---:|---|---|
| 1 | Delivered orders after cleaning (all 16 weeks) | **316,981** |
| 2 | Net GMV by city since launch (ranked) | **1. Bengaluru:** ₹32,123,771.74; **2. Mumbai:** ₹29,164,027.49; **3. Gurugram:** ₹17,017,372.66; **4. Hyderabad:** ₹16,815,852.52 |
| 3 | Share of orders since launch that are night (%) | **16.89%** (`29,343 / 173,726`) |
| 4 | AOV (GMV) of night and day orders since launch | **Night:** ₹475.08 \| **Day:** ₹575.30 |
| 5 | On-time % for night and day orders since launch | **Night:** 80.31% \| **Day:** 66.58% |
| 6 | Contribution margin / order (night vs day, incl. store-nights) | **Night:** -₹21.52 \| **Day:** +₹97.17 |
| 7 | City with most negative night CM per order | **Hyderabad** (`-₹52.14 / order`) |
| 8 | Night repeat rate (≥ 2 night orders since launch) | **85.72%** (`7,687 / 8,968`) |
| 9 | Refund rate (refunded GMV % of GMV, night vs day) | **Night:** 2.72% \| **Day:** 1.81% |
| 10 | Duplicate order rows removed | **3,702** total (`3,685` non-test + `17` test) |
| 11 | Raw rows stamped in UTC | **102,224** |
| 12 | Experiment night orders / assigned user & % lift | **Free delivery:** `0.7467` \| **Control:** `0.6501` \| **Lift:** `+14.85%` |

</details>

<details>
<summary><b>M7: AI Judgment (Where AI Helped, How We Verified & 3 Caught Failures)</b></summary>

1. **Where AI Helped:** Accelerated building the DuckDB SQL & pandas cleaning pipeline, non-parametric Mann-Whitney U robustness checks, Holt-Winters 4-week demand forecast, ReportLab PDF reports, and the interactive Streamlit dashboard + Ask-the-Data SQL assistant.
2. **How Outputs Were Verified:** Reconciled every single Q1–Q12 and experiment number independently across Jupyter notebooks (`pandas`) and DuckDB SQL, verified 1-to-1 parent linkage across all `10,005` refund rows, checked all `896` store-nights, and ran automated Streamlit `AppTest` checks across every filter, preset, simulator, and chat branch.
3. **Where AI / Naive Logic Was Wrong (and Fixed):**
   - *+6h Refund Timestamp Shift:* Naive filtering on `REFUNDED` rows' own `created_at` misses all `1,357` night refunds (stamped `+6h` at `06:00–09:59 IST`), mislabels `2,946` day refunds as night, and leaks `33` pre-launch refunds post-launch; joining via parent `order_id` fixed Q2 and Q9.
   - *DuckDB CSV Sniffer Coercion:* `read_csv_auto` inferred `created_at` as `TIMESTAMPTZ`, crashing `LIKE '%Z'` until `types={'created_at': 'VARCHAR'}` was enforced.
   - *Shallow Exact-Row Deduplication:* `df.drop_duplicates()` removes only `1,133` exact rows, missing `2,569` cross-system (`legacy_pos`/`app`) and city-alias duplicates out of `3,702` duplicate `order_id`s.

</details>

---

## Repository Structure

```
Zippto-Night-Owl/
├── .streamlit/config.toml          # Clean light executive theme
├── data/
│   ├── raw/                        # zippto_night_owl_v1.1 CSVs, JSON & questions.md
│   ├── processed/                  # Cleaned Parquet & verified M1–M4 CSV summaries
│   └── README.md
├── notebooks/
│   ├── 01_Data_Exploration.ipynb
│   ├── 02_Data_Cleaning.ipynb
│   ├── 03_Unit_Economics.ipynb
│   └── 04_Experiment_Analysis.ipynb
├── sql/
│   ├── data_quality.sql
│   ├── business_questions.sql
│   └── experiment_analysis.sql
├── dashboard/
│   ├── app.py                      # Interactive Streamlit app (M1–M7 + Bonus)
│   └── README.md
├── reports/
│   ├── cfo_memo.pdf                # Strict 1-page CFO decision memo (M6)
│   ├── business_analysis.pdf       # Full 5-page report (incl. Page 1 CFO memo, M1–M7, Bonus)
│   ├── generate_reports.py
│   ├── figures/
│   └── README.md
├── README.md
└── requirements.txt
```

---

## Run Locally

```bash
pip install -r requirements.txt
streamlit run dashboard/app.py
python reports/generate_reports.py
```
