-- ============================================================================
-- M2 & M3: Unit Economics & The 12 Business Questions (Zippto Night Owl)
-- Dialect: DuckDB SQL (executable against data/raw/*.csv)
-- ============================================================================

-- Shared reusable temp view can be run together, and each Q1-Q12 block below
-- is written with a shared clean_orders CTE pattern for standalone execution.

-- ----------------------------------------------------------------------------
-- Reusable cleaned orders & cost enrichment view (run once per session)
-- ----------------------------------------------------------------------------
CREATE OR REPLACE TEMP VIEW v_orders_clean AS
WITH standardized AS (
    SELECT
        order_id,
        customer_id,
        store_id,
        rider_id,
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
dedup AS (
    SELECT * EXCLUDE (rn) FROM standardized WHERE rn = 1 AND NOT is_test
),
refunds AS (
    SELECT
        REPLACE(order_id, '-R', '') AS parent_order_id,
        ABS(gmv) AS refund_amount
    FROM dedup
    WHERE status = 'REFUNDED'
)
SELECT
    o.order_id,
    o.customer_id,
    o.store_id,
    o.rider_id,
    o.city,
    o.ts_ist,
    CAST(o.ts_ist AS DATE) AS date_ist,
    EXTRACT(HOUR FROM o.ts_ist) AS hour_ist,
    EXTRACT(HOUR FROM o.ts_ist) < 4 AS is_night,
    CASE WHEN EXTRACT(HOUR FROM o.ts_ist) < 4 THEN 'Night' ELSE 'Day' END AS day_night,
    o.ts_ist >= TIMESTAMP '2026-09-28 00:00:00' AS since_launch,
    o.gmv,
    o.discount,
    o.delivery_fee,
    o.promo_code,
    COALESCE(r.refund_amount, 0.0) AS refund_amount,
    o.gmv - COALESCE(r.refund_amount, 0.0) AS net_gmv,
    o.promised_minutes,
    o.delivered_minutes,
    o.delivered_minutes <= o.promised_minutes AS is_on_time,
    rc.rider_cost_per_order,
    7.0 AS packaging_cost,
    0.22 * (o.gmv - o.discount) + o.delivery_fee AS net_revenue,
    e.experiment_group
FROM dedup o
LEFT JOIN refunds r ON o.order_id = r.parent_order_id
LEFT JOIN read_csv_auto('../data/raw/cost_rider_by_hour.csv') rc ON EXTRACT(HOUR FROM o.ts_ist) = rc.hour
LEFT JOIN read_csv_auto('../data/raw/experiment_assignment.csv') e ON o.customer_id = e.customer_id
WHERE o.status = 'DELIVERED';

-- ============================================================================
-- Q1: How many delivered orders are there after cleaning (all 16 weeks)?
-- ============================================================================
SELECT COUNT(*) AS delivered_orders_all_16_weeks
FROM v_orders_clean;

-- ============================================================================
-- Q2: Net GMV (GMV minus refunds) by city since launch, ranked.
-- ============================================================================
SELECT
    city,
    COUNT(*) AS orders,
    ROUND(SUM(gmv), 2) AS gross_gmv,
    ROUND(SUM(refund_amount), 2) AS refunded_gmv,
    ROUND(SUM(net_gmv), 2) AS net_gmv,
    RANK() OVER (ORDER BY SUM(net_gmv) DESC) AS city_rank
FROM v_orders_clean
WHERE since_launch
GROUP BY city
ORDER BY net_gmv DESC;

-- ============================================================================
-- Q3: Share of orders since launch that are night orders (%).
-- ============================================================================
SELECT
    SUM(CASE WHEN is_night THEN 1 ELSE 0 END) AS night_orders,
    COUNT(*) AS total_orders_since_launch,
    ROUND(100.0 * SUM(CASE WHEN is_night THEN 1 ELSE 0 END) / COUNT(*), 4) AS night_order_share_pct
FROM v_orders_clean
WHERE since_launch;

-- ============================================================================
-- Q4: Average order value (GMV) of night and of day orders since launch.
-- ============================================================================
SELECT
    day_night,
    COUNT(*) AS orders,
    ROUND(AVG(gmv), 2) AS aov_gmv
FROM v_orders_clean
WHERE since_launch
GROUP BY day_night
ORDER BY day_night DESC;

-- ============================================================================
-- Q5: On-time % (delivered within promised minutes) for night and day orders since launch.
-- ============================================================================
SELECT
    day_night,
    COUNT(*) AS orders,
    SUM(CASE WHEN is_on_time THEN 1 ELSE 0 END) AS on_time_orders,
    ROUND(100.0 * AVG(CASE WHEN is_on_time THEN 1.0 ELSE 0.0 END), 2) AS on_time_pct
FROM v_orders_clean
WHERE since_launch
GROUP BY day_night
ORDER BY day_night DESC;

-- ============================================================================
-- Q6: Contribution margin per order for night and day orders since launch
--     (including store-nights with zero orders).
-- ============================================================================
WITH night_store_nights AS (
    SELECT
        s.store_id,
        s.city,
        d.night_date::DATE AS date_ist
    FROM read_csv_auto('../data/raw/stores.csv') s
    CROSS JOIN generate_series(DATE '2026-09-28', DATE '2026-11-22', INTERVAL 1 DAY) AS d(night_date)
    WHERE s.night_enabled
),
store_night_cost AS (
    SELECT SUM(2300.0) AS total_night_store_cost
    FROM night_store_nights
),
segment_agg AS (
    SELECT
        day_night,
        COUNT(*) AS orders,
        SUM(net_revenue) AS total_net_revenue,
        SUM(rider_cost_per_order) AS total_rider_cost,
        SUM(packaging_cost) AS total_packaging_cost
    FROM v_orders_clean
    WHERE since_launch
    GROUP BY day_night
)
SELECT
    sa.day_night,
    sa.orders,
    ROUND(sa.total_net_revenue / sa.orders, 2) AS net_rev_per_order,
    ROUND(sa.total_rider_cost / sa.orders, 2) AS rider_cost_per_order,
    ROUND(sa.total_packaging_cost / sa.orders, 2) AS packaging_per_order,
    ROUND(CASE WHEN sa.day_night = 'Night' THEN nsc.total_night_store_cost / sa.orders ELSE 0.0 END, 2) AS night_store_cost_per_order,
    ROUND(
        (sa.total_net_revenue - sa.total_rider_cost - sa.total_packaging_cost
         - CASE WHEN sa.day_night = 'Night' THEN nsc.total_night_store_cost ELSE 0.0 END) / sa.orders,
        2
    ) AS contribution_margin_per_order
FROM segment_agg sa
CROSS JOIN store_night_cost nsc
ORDER BY sa.day_night DESC;

-- ============================================================================
-- Q7: Which city has the most negative contribution margin per night order?
-- ============================================================================
WITH night_store_nights AS (
    SELECT
        s.city,
        COUNT(*) * 56 * 2300.0 AS city_night_store_cost
    FROM read_csv_auto('../data/raw/stores.csv') s
    WHERE s.night_enabled
    GROUP BY s.city
)
SELECT
    o.city,
    COUNT(*) AS night_orders,
    ROUND(
        (SUM(o.net_revenue) - SUM(o.rider_cost_per_order) - SUM(o.packaging_cost) - MAX(nsn.city_night_store_cost)) / COUNT(*),
        2
    ) AS night_cm_per_order
FROM v_orders_clean o
JOIN night_store_nights nsn ON o.city = nsn.city
WHERE o.since_launch AND o.is_night
GROUP BY o.city
ORDER BY night_cm_per_order ASC;

-- ============================================================================
-- Q8: Night repeat rate (% of night customers with >= 2 night orders since launch).
-- ============================================================================
WITH cust_night AS (
    SELECT customer_id, COUNT(*) AS night_orders
    FROM v_orders_clean
    WHERE since_launch AND is_night
    GROUP BY customer_id
)
SELECT
    COUNT(*) AS night_customers,
    SUM(CASE WHEN night_orders >= 2 THEN 1 ELSE 0 END) AS repeat_night_customers,
    ROUND(100.0 * SUM(CASE WHEN night_orders >= 2 THEN 1 ELSE 0 END) / COUNT(*), 2) AS night_repeat_rate_pct
FROM cust_night;

-- ============================================================================
-- Q9: Refund rate (refunded GMV as % of GMV) for night and day orders since launch.
-- ============================================================================
SELECT
    day_night,
    ROUND(SUM(gmv), 2) AS gross_gmv,
    ROUND(SUM(refund_amount), 2) AS refunded_gmv,
    ROUND(100.0 * SUM(refund_amount) / SUM(gmv), 2) AS refund_rate_pct
FROM v_orders_clean
WHERE since_launch
GROUP BY day_night
ORDER BY day_night DESC;

-- ============================================================================
-- Q10: How many duplicate order rows did you remove?
-- ============================================================================
SELECT
    COUNT(*) - COUNT(DISTINCT order_id) AS duplicate_order_rows_removed_total,
    COUNT(*) - COUNT(DISTINCT CASE WHEN NOT is_test THEN order_id END) - SUM(CASE WHEN is_test THEN 1 ELSE 0 END) AS non_test_duplicate_rows_removed
FROM read_csv_auto('../data/raw/orders.csv', types={'created_at': 'VARCHAR'});

-- ============================================================================
-- Q11: How many raw rows have timestamps stamped in UTC?
-- ============================================================================
SELECT
    SUM(CASE WHEN source_system = 'legacy_pos' OR created_at LIKE '%Z' THEN 1 ELSE 0 END) AS raw_utc_rows
FROM read_csv_auto('../data/raw/orders.csv', types={'created_at': 'VARCHAR'});

-- ============================================================================
-- Q12: Experiment night orders per assigned user & % lift since launch.
-- ============================================================================
WITH user_night AS (
    SELECT customer_id, COUNT(*) AS night_orders
    FROM v_orders_clean
    WHERE since_launch AND is_night
    GROUP BY customer_id
),
assigned AS (
    SELECT
        e.experiment_group,
        COUNT(*) AS assigned_users,
        COALESCE(SUM(u.night_orders), 0) AS total_night_orders,
        AVG(COALESCE(u.night_orders, 0)) AS night_orders_per_user
    FROM read_csv_auto('../data/raw/experiment_assignment.csv') e
    LEFT JOIN user_night u ON e.customer_id = u.customer_id
    GROUP BY e.experiment_group
)
SELECT
    experiment_group,
    assigned_users,
    total_night_orders,
    ROUND(night_orders_per_user, 4) AS night_orders_per_user,
    ROUND(
        100.0 * (night_orders_per_user - MIN(CASE WHEN experiment_group = 'control' THEN night_orders_per_user END) OVER ())
        / MIN(CASE WHEN experiment_group = 'control' THEN night_orders_per_user END) OVER (),
        2
    ) AS pct_lift_vs_control
FROM assigned
ORDER BY experiment_group DESC;

-- ============================================================================
-- M2 Breakdown: Contribution margin per order by Hour Band & City (since launch)
-- ============================================================================
WITH store_night_orders AS (
    SELECT
        store_id,
        date_ist,
        COUNT(*) AS sn_orders
    FROM v_orders_clean
    WHERE since_launch AND is_night
    GROUP BY store_id, date_ist
),
enriched AS (
    SELECT
        o.*,
        CASE
            WHEN o.hour_ist = 0 THEN '00:00-01:00 (Night)'
            WHEN o.hour_ist = 1 THEN '01:00-02:00 (Night)'
            WHEN o.hour_ist = 2 THEN '02:00-03:00 (Night)'
            WHEN o.hour_ist = 3 THEN '03:00-04:00 (Night)'
            WHEN o.hour_ist BETWEEN 6 AND 11 THEN '06:00-12:00 (Morning)'
            WHEN o.hour_ist BETWEEN 12 AND 16 THEN '12:00-17:00 (Afternoon)'
            WHEN o.hour_ist BETWEEN 17 AND 21 THEN '17:00-22:00 (Evening Peak)'
            ELSE '22:00-24:00 (Late Day)'
        END AS hour_band,
        CASE WHEN o.is_night THEN 2300.0 / sn.sn_orders ELSE 0.0 END AS alloc_night_store_cost
    FROM v_orders_clean o
    LEFT JOIN store_night_orders sn
        ON o.store_id = sn.store_id AND o.date_ist = sn.date_ist AND o.is_night
    WHERE o.since_launch
)
SELECT
    hour_band,
    city,
    COUNT(*) AS orders,
    ROUND(AVG(gmv), 2) AS aov,
    ROUND(AVG(net_revenue), 2) AS net_rev_per_order,
    ROUND(AVG(rider_cost_per_order), 2) AS rider_cost,
    ROUND(AVG(packaging_cost), 2) AS packaging_cost,
    ROUND(AVG(alloc_night_store_cost), 2) AS store_cost_alloc,
    ROUND(AVG(net_revenue - rider_cost_per_order - packaging_cost - alloc_night_store_cost), 2) AS cm_per_order
FROM enriched
GROUP BY hour_band, city
ORDER BY hour_band, city;
