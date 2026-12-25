-- ============================================================================
-- M4: Free-Delivery Experiment Readout (Zippto Night Owl)
-- Dialect: DuckDB SQL (requires v_orders_clean or standalone CSV read)
-- ============================================================================

-- 1. Randomization / Sample Ratio Mismatch (SRM) by City
SELECT
    c.city,
    COUNT(*) AS total_assigned,
    SUM(CASE WHEN e.experiment_group = 'free_delivery' THEN 1 ELSE 0 END) AS free_delivery_users,
    SUM(CASE WHEN e.experiment_group = 'control' THEN 1 ELSE 0 END) AS control_users,
    ROUND(100.0 * AVG(CASE WHEN e.experiment_group = 'free_delivery' THEN 1.0 ELSE 0.0 END), 2) AS free_delivery_share_pct
FROM read_csv_auto('../data/raw/experiment_assignment.csv') e
JOIN read_csv_auto('../data/raw/customers.csv') c ON e.customer_id = c.customer_id
GROUP BY c.city
ORDER BY total_assigned DESC;

-- 2. Primary Experiment Readout (Conversion, Frequency, AOV, Contribution Margin)
WITH standardized AS (
    SELECT
        order_id, customer_id, store_id, city,
        CASE
            WHEN source_system = 'legacy_pos' THEN (created_at::TIMESTAMPTZ AT TIME ZONE 'Asia/Kolkata')
            ELSE strptime(created_at, '%Y-%m-%d %H:%M:%S')::TIMESTAMP
        END AS ts_ist,
        source_system, status, gmv, discount, delivery_fee, is_test,
        ROW_NUMBER() OVER (PARTITION BY order_id ORDER BY source_system ASC) AS rn
    FROM read_csv_auto('../data/raw/orders.csv', types={'created_at': 'VARCHAR'})
),
night_orders AS (
    SELECT
        o.order_id,
        o.customer_id,
        o.store_id,
        CAST(o.ts_ist AS DATE) AS date_ist,
        CAST(FLOOR(DATE_DIFF('day', TIMESTAMP '2026-09-28 00:00:00', o.ts_ist) / 7.0) AS INT) + 1 AS post_week,
        o.gmv,
        o.discount,
        o.delivery_fee,
        0.22 * (o.gmv - o.discount) + o.delivery_fee AS net_rev,
        rc.rider_cost_per_order,
        7.0 AS pkg_cost
    FROM standardized o
    JOIN read_csv_auto('../data/raw/cost_rider_by_hour.csv') rc ON EXTRACT(HOUR FROM o.ts_ist) = rc.hour
    WHERE o.rn = 1 AND NOT o.is_test AND o.status = 'DELIVERED'
      AND o.ts_ist >= TIMESTAMP '2026-09-28 00:00:00'
      AND EXTRACT(HOUR FROM o.ts_ist) < 4
),
sn AS (
    SELECT store_id, date_ist, COUNT(*) AS sn_cnt
    FROM night_orders
    GROUP BY 1, 2
),
orders_cm AS (
    SELECT
        n.*,
        2300.0 / sn.sn_cnt AS store_cost_alloc,
        n.net_rev - n.rider_cost_per_order - n.pkg_cost - (2300.0 / sn.sn_cnt) AS cm_per_order
    FROM night_orders n
    JOIN sn ON n.store_id = sn.store_id AND n.date_ist = sn.date_ist
),
user_rollup AS (
    SELECT
        e.customer_id,
        e.experiment_group,
        COALESCE(COUNT(o.order_id), 0) AS night_orders,
        COALESCE(SUM(o.gmv), 0.0) AS night_gmv,
        COALESCE(SUM(o.cm_per_order), 0.0) AS night_cm
    FROM read_csv_auto('../data/raw/experiment_assignment.csv') e
    LEFT JOIN orders_cm o ON e.customer_id = o.customer_id
    GROUP BY 1, 2
)
SELECT
    experiment_group,
    COUNT(*) AS assigned_users,
    SUM(CASE WHEN night_orders >= 1 THEN 1 ELSE 0 END) AS converted_users,
    ROUND(100.0 * AVG(CASE WHEN night_orders >= 1 THEN 1.0 ELSE 0.0 END), 2) AS conversion_pct,
    SUM(night_orders) AS total_night_orders,
    ROUND(AVG(night_orders), 4) AS orders_per_user,
    ROUND(SUM(night_gmv) / NULLIF(SUM(night_orders), 0), 2) AS night_aov,
    ROUND(SUM(night_cm) / NULLIF(SUM(night_orders), 0), 2) AS cm_per_order,
    ROUND(AVG(night_cm), 2) AS cm_per_user
FROM user_rollup
GROUP BY experiment_group
ORDER BY experiment_group DESC;

-- 3. Weekly Novelty Effect (Weeks 1 to 8 since 2026-09-28)
WITH standardized AS (
    SELECT
        order_id, customer_id,
        CASE
            WHEN source_system = 'legacy_pos' THEN (created_at::TIMESTAMPTZ AT TIME ZONE 'Asia/Kolkata')
            ELSE strptime(created_at, '%Y-%m-%d %H:%M:%S')::TIMESTAMP
        END AS ts_ist,
        source_system, status, is_test,
        ROW_NUMBER() OVER (PARTITION BY order_id ORDER BY source_system ASC) AS rn
    FROM read_csv_auto('../data/raw/orders.csv', types={'created_at': 'VARCHAR'})
),
night_orders AS (
    SELECT
        customer_id,
        CAST(FLOOR(DATE_DIFF('day', TIMESTAMP '2026-09-28 00:00:00', ts_ist) / 7.0) AS INT) + 1 AS post_week
    FROM standardized
    WHERE rn = 1 AND NOT is_test AND status = 'DELIVERED'
      AND ts_ist >= TIMESTAMP '2026-09-28 00:00:00'
      AND EXTRACT(HOUR FROM ts_ist) < 4
),
group_sizes AS (
    SELECT experiment_group, COUNT(*) AS n_users
    FROM read_csv_auto('../data/raw/experiment_assignment.csv')
    GROUP BY experiment_group
),
weekly_counts AS (
    SELECT
        n.post_week,
        e.experiment_group,
        COUNT(*) AS orders
    FROM night_orders n
    JOIN read_csv_auto('../data/raw/experiment_assignment.csv') e ON n.customer_id = e.customer_id
    GROUP BY 1, 2
)
SELECT
    w.post_week,
    MAX(CASE WHEN w.experiment_group = 'control' THEN w.orders END) AS control_orders,
    MAX(CASE WHEN w.experiment_group = 'free_delivery' THEN w.orders END) AS free_delivery_orders,
    ROUND(MAX(CASE WHEN w.experiment_group = 'control' THEN 1.0 * w.orders / gs.n_users END), 4) AS control_orders_per_user,
    ROUND(MAX(CASE WHEN w.experiment_group = 'free_delivery' THEN 1.0 * w.orders / gs.n_users END), 4) AS trt_orders_per_user,
    ROUND(
        100.0 * (
            MAX(CASE WHEN w.experiment_group = 'free_delivery' THEN 1.0 * w.orders / gs.n_users END)
            - MAX(CASE WHEN w.experiment_group = 'control' THEN 1.0 * w.orders / gs.n_users END)
        ) / MAX(CASE WHEN w.experiment_group = 'control' THEN 1.0 * w.orders / gs.n_users END),
        2
    ) AS lift_pct
FROM weekly_counts w
JOIN group_sizes gs ON w.experiment_group = gs.experiment_group
GROUP BY w.post_week
ORDER BY w.post_week;
