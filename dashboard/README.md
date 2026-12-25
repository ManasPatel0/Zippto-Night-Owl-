# Dashboard Deliverables (M5)

## Live Dashboard Requirement

Per the Round 2 submission rules:
- Accepted platforms: **Power BI, Looker Studio, Metabase, Tableau Public, or Streamlit**
- **Must open in an incognito window without requiring login**
- Required metrics:
  - Orders, GMV, AOV, Contribution Margin per Order, Repeat Rate, On-Time %
- Required filters & interactivity:
  - City, Hour Band (Night vs Day / granular hour buckets), Week, Experiment Group, plus drill-down capability

## Files in This Folder

- `dashboard.pbix` *(place Power BI Desktop workbook here if using Power BI)*
- *(Optional / Recommended for public no-login hosting)* `app.py` for Streamlit Community Cloud deployment (also supports Bonus "Ask the Data" chat and 4-week demand forecast).

> **Important Note on Power BI:** Publishing a `.pbix` to a public incognito URL via Power BI Service ("Publish to web") requires a Power BI Pro/organization tenant with public embed enabled by an admin. If your account cannot create a public no-login Power BI link, a Streamlit app (`dashboard/app.py`) using the exact same cleaned data and verified SQL/notebook metrics satisfies the live link requirement cleanly.
