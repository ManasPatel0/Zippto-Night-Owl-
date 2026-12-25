-- ============================================================================
-- M4: Free-Delivery Experiment Readout (Zippto Night Owl)
-- ============================================================================
-- Purpose:
--   1. Randomization / Sample Ratio Mismatch (SRM) & baseline covariate balance
--   2. Conversion rate (% of assigned users placing >= 1 night order)
--   3. Order frequency (night orders per assigned user, lift %)
--   4. AOV and contribution margin per order / per assigned user
--   5. Week-by-week cohort trend to detect novelty vs sustained habit effect
--
-- Note:
--   Queries will be finalized once experiment_assignment & clean_orders schemas
--   are verified.
-- ============================================================================

-- 1. Assignment balance check (Free Delivery vs Control across cities)

-- 2. Primary experiment KPIs by treatment group (since launch)

-- 3. Weekly trend (Weeks 1–8 since launch) for novelty effect inspection
