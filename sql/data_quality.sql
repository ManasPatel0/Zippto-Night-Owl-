-- ============================================================================
-- M1: Data Quality Audit & Cleaning Pipeline (Zippto Night Owl)
-- Dialect: DuckDB SQL (executable directly against data/raw/*.csv)
-- ============================================================================

-- 1. Raw row baseline & UTC timestamp count (Q11)
SELECT
    COUNT(*) AS raw_order_rows,
    SUM(CASE WHEN source_system = 'legacy_pos' OR created_at LIKE '%Z' THEN 1 ELSE 0 END) AS raw_utc_rows,
    SUM(CASE WHEN is_test THEN 1 ELSE 0 END) AS raw_test_rows,
    COUNT(*) - COUNT(DISTINCT order_id) AS raw_duplicate_order_id_rows
FROM read_csv_auto('../data/raw/orders.csv', types={'created_at': 'VARCHAR'});

-- 2. City spelling audit (raw variants -> canonical 4 cities)
SELECT
    city AS raw_city,
    CASE
        WHEN LOWER(TRIM(city)) IN ('bengaluru', 'bangalore', 'blr') THEN 'Bengaluru'
        WHEN LOWER(TRIM(city)) IN ('mumbai', 'bombay') THEN 'Mumbai'
        WHEN LOWER(TRIM(city)) IN ('gurugram', 'gurgaon') THEN 'Gurugram'
        WHEN LOWER(TRIM(city)) IN ('hyderabad', 'hyd') THEN 'Hyderabad'
        ELSE 'OTHER'
    END AS clean_city,
    COUNT(*) AS row_count
FROM read_csv_auto('../data/raw/orders.csv', types={'created_at': 'VARCHAR'})
GROUP BY 1, 2
ORDER BY 2, 3 DESC;

-- 3. Deterministic standardization & deduplication CTE
WITH standardized AS (
    SELECT
        order_id,
        customer_id,
        store_id,
        rider_id,
        city AS raw_city,
        CASE
            WHEN LOWER(TRIM(city)) IN ('bengaluru', 'bangalore', 'blr') THEN 'Bengaluru'
            WHEN LOWER(TRIM(city)) IN ('mumbai', 'bombay') THEN 'Mumbai'
            WHEN LOWER(TRIM(city)) IN ('gurugram', 'gurgaon') THEN 'Gurugram'
            WHEN LOWER(TRIM(city)) IN ('hyderabad', 'hyd') THEN 'Hyderabad'
            ELSE TRIM(city)
        END AS city,
        CASE
            WHEN source_system = 'legacy_pos'
                THEN (created_at::TIMESTAMPTZ AT TIME ZONE 'Asia/Kolkata')
            ELSE strptime(created_at, '%Y-%m-%d %H:%M:%S')::TIMESTAMP
        END AS ts_ist,
        source_system,
        status,
        gmv,
        discount,
        delivery_fee,
        promo_code,
        promised_minutes,
        delivered_minutes,
        is_test,
        ROW_NUMBER() OVER (PARTITION BY order_id ORDER BY source_system ASC) AS rn
    FROM read_csv_auto('../data/raw/orders.csv', types={'created_at': 'VARCHAR'})
),
deduplicated AS (
    SELECT * EXCLUDE (rn)
    FROM standardized
    WHERE rn = 1
),
non_test AS (
    SELECT *
    FROM deduplicated
    WHERE NOT is_test
),
refunds AS (
    SELECT
        REPLACE(order_id, '-R', '') AS parent_order_id,
        ABS(gmv) AS refund_amount
    FROM non_test
    WHERE status = 'REFUNDED'
),
clean_delivered AS (
    SELECT
        o.*,
        COALESCE(r.refund_amount, 0.0) AS refund_amount,
        o.gmv - COALESCE(r.refund_amount, 0.0) AS net_gmv,
        EXTRACT(HOUR FROM o.ts_ist) AS hour_ist,
        EXTRACT(HOUR FROM o.ts_ist) < 4 AS is_night,
        o.ts_ist >= TIMESTAMP '2026-09-28 00:00:00' AS since_launch,
        o.delivered_minutes <= o.promised_minutes AS is_on_time
    FROM non_test o
    LEFT JOIN refunds r
        ON o.order_id = r.parent_order_id
    WHERE o.status = 'DELIVERED'
)
-- 4. Before / After Cleaning Waterfall Reconciliation
SELECT '01_raw_rows' AS stage, COUNT(*) AS rows FROM read_csv_auto('../data/raw/orders.csv', types={'created_at': 'VARCHAR'})
UNION ALL
SELECT '02_after_deduplication', COUNT(*) FROM deduplicated
UNION ALL
SELECT '03_after_removing_test_orders', COUNT(*) FROM non_test
UNION ALL
SELECT '04_clean_delivered_orders_Q1', COUNT(*) FROM clean_delivered;
