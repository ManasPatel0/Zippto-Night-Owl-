-- ============================================================================
-- M1: Data Quality Audit & Cleaning Pipeline (Zippto Night Owl)
-- ============================================================================
-- Purpose:
--   Identify, quantify (before/after counts), and fix all data quality issues:
--     1. Duplicate order rows
--     2. City spelling inconsistencies
--     3. Mixed UTC and IST timestamps (critical for 00:00–04:00 IST window)
--     4. Refunds stored as negative rows
--     5. Test / internal orders
--     6. Non-delivered orders & missing/invalid values
--
-- Note:
--   Table and column names below are template placeholders until raw dataset
--   schemas are inspected in notebooks/01_Data_Exploration.ipynb.
-- ============================================================================

-- 1. Raw row count baseline
-- SELECT COUNT(*) AS raw_order_rows FROM raw_orders;

-- 2. Duplicate order audit (exact & order_id level)
-- SELECT COUNT(*) AS duplicate_rows FROM (...);

-- 3. Timestamp timezone audit (UTC vs IST rows)
-- SELECT COUNT(*) AS utc_timestamp_rows FROM (...);

-- 4. City spelling audit
-- SELECT city, COUNT(*) AS row_count FROM raw_orders GROUP BY city ORDER BY row_count DESC;

-- 5. Negative GMV / refund rows audit
-- SELECT COUNT(*) AS negative_or_refund_rows FROM raw_orders WHERE ...;

-- 6. Test orders audit
-- SELECT COUNT(*) AS test_order_rows FROM raw_orders WHERE ...;

-- 7. Clean orders view / table creation & final post-cleaning delivered count
-- CREATE OR REPLACE TABLE clean_orders AS ...;
