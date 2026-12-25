-- ============================================================================
-- M2 & M3: Unit Economics & The 12 Business Questions (Zippto Night Owl)
-- ============================================================================
-- Definitions:
--   - Night: orders placed 00:00 to 04:00 IST
--   - Day:   all other hours
--   - Since Launch: placed on or after 2026-09-28 00:00:00 IST
--   - Scope: cleaned, delivered orders (unless explicitly stated otherwise)
--
-- Note:
--   Queries will be finalized against exact cleaned schema from
--   notebooks/02_Data_Cleaning.ipynb and sql/data_quality.sql.
-- ============================================================================

-- Q1: How many delivered orders are there after cleaning (all 16 weeks)?

-- Q2: Net GMV (GMV minus refunds) by city since launch, ranked.

-- Q3: Share of orders since launch that are night orders (%).

-- Q4: Average order value (GMV) of night and of day orders since launch.

-- Q5: On-time % (delivered within promised minutes) for night and day orders since launch.

-- Q6: Contribution margin per order for night and day orders since launch
--     (net revenue after discounts, minus rider, packaging, and night store cost,
--      including store-nights with no orders).

-- Q7: Which city has the most negative contribution margin per night order?

-- Q8: Night repeat rate: of customers with a night order since launch, what % placed 2 or more?

-- Q9: Refund rate (refunded GMV as % of GMV) for night and day orders since launch.

-- Q10: How many duplicate order rows did you remove?

-- Q11: How many raw rows have timestamps in UTC?

-- Q12: Experiment: night orders per assigned user in free-delivery vs control groups
--      since launch, and the % lift.

-- M2 Breakdown: Contribution margin per order by hour band and city.
