# Dataset Directory

Place the **Zippto Night Owl (`zippto_night_owl_v1.1`)** raw dataset files here before running the cleaning and analysis notebooks.

## Expected Contents (per Project Brief)

- **Orders (~300,000 rows over 16 weeks):** Order timestamps, status, GMV, promo codes/discounts, refunds, delivery promise & actual duration, customer/store/rider references.
- **Dimension / Mapping Tables:** Customers, stores, riders, and free-delivery experiment assignment.
- **Cost Sheet:** Rider cost per order by hour, night store fixed/operating costs, and packaging cost per order.
- **`questions.md`:** Reference file containing the 12 business questions.

## Data Organization Convention

```
data/
├── raw/        # Unmodified extracted source files (do not edit manually)
├── processed/  # Cleaned tables exported by 02_Data_Cleaning.ipynb
└── README.md
```

## Known Data Quality Areas to Audit (M1)

1. **Duplicate order rows** (exact and key-level duplicates)
2. **City spelling inconsistencies** (casing, typos, aliases across tables)
3. **Mixed UTC and IST timestamps** (critical around the `00:00–04:00 IST` midnight boundary)
4. **Refunds represented as negative rows** (separate vs linked order records)
5. **Test / internal orders** (QA or synthetic test accounts/stores)
6. **Order statuses** (delivered vs cancelled/failed, since business metrics evaluate cleaned, delivered orders)

> **Note:** Populate exact filenames, schemas, row counts, and before/after cleaning totals once the dataset is loaded and audited in `notebooks/01_Data_Exploration.ipynb` and `notebooks/02_Data_Cleaning.ipynb`.
