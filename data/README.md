# Dataset Directory

Extracted **Zippto Night Owl (`zippto_night_owl_v1.1`)** raw dataset files live in `data/raw/` and cleaned outputs produced by `02_Data_Cleaning.ipynb` live in `data/processed/`.

## Raw Files Inventory (`data/raw/`)

| File | Rows | Key Columns | Purpose |
|---|---:|---|---|
| `orders.csv` | 340,249 | `order_id`, `customer_id`, `store_id`, `rider_id`, `city`, `created_at`, `source_system`, `status`, `gmv`, `discount`, `delivery_fee`, `promo_code`, `promised_minutes`, `delivered_minutes`, `is_test` | 16 weeks of raw orders (`2026-08-03` onward), incl. refunds & planted data quality issues |
| `customers.csv` | 42,000 | `customer_id`, `city`, `signup_date` | Customer master across 4 cities (`Bengaluru`, `Mumbai`, `Gurugram`, `Hyderabad`) |
| `experiment_assignment.csv` | 42,000 | `customer_id`, `experiment_group`, `assigned_at` | 50/50 launch split (`free_delivery`: 21,098; `control`: 20,902) on `2026-09-28` |
| `stores.csv` | 28 | `store_id`, `city`, `night_enabled` | 7 stores/city (4 night-enabled, 3 day-only per city; 16 night-enabled total) |
| `riders.csv` | 240 | `rider_id`, `city` | Rider dimension table |
| `cost_rider_by_hour.csv` | 24 | `hour`, `rider_cost_per_order` | Rider payout: `₹58` (`00–03`), `₹42` (`04–05`, `22–23`), `₹34` (`06–21`) |
| `cost_sheet.json` | — | `gross_margin_on_goods`, `packaging_cost_per_order`, `night_store_cost_per_store_per_night_inr` | `22%` gross margin on `(GMV - discount)` + `delivery_fee`; `₹7` packaging; `₹2,300` / night-enabled store / night |
| `questions.md` | — | — | Official definitions & 12 business questions |

## Key Planted Issues Discovered in Audit (M1)

1. **Duplicate `order_id` rows (3,702 duplicate rows):** `1,133` are exact full-row duplicates and `2,569` differ only in `source_system`/`created_at` (UTC vs IST) and/or `city` casing/alias. All `3,702` pairs collapse cleanly once timestamps and city names are standardized.
2. **Mixed UTC & IST timestamps (`102,224` raw UTC rows):** `legacy_pos` rows are stamped in UTC (`...Z`), while `app` rows are stamped in IST (`Asia/Kolkata`). Converting UTC to IST is critical because `18:30–22:29 UTC` corresponds to `00:00–03:59 IST` (the Night window).
3. **City spelling variants (`102,359` raw rows affected):** Variants such as `Bombay`, `mumbai`, `Bangalore`, `BLR`, `bengaluru `, `Gurgaon`, `gurugram`, `Hyd`, and `hyderabad ` map to the 4 canonical city names.
4. **Refunds as separate negative rows (`10,128` raw rows / `10,005` unique `-R` rows):** Linked 1-to-1 to parent `DELIVERED` orders via `order_id` (`Oxxxxxxx-R` -> `Oxxxxxxx`). Refund rows are timestamped `+6 hours` after their parent order, so refund attribution to Night/Day and pre/post-launch must follow the **parent order**.
5. **Test orders (`917` raw rows / `900` unique `order_id`s):** Flagged by `is_test == True` and `customer_id == 'C_TEST_QA'`.
6. **Non-delivered statuses:** `CANCELLED` orders (`8,793` raw / `8,661` unique non-test) must be excluded from delivered order metrics.
