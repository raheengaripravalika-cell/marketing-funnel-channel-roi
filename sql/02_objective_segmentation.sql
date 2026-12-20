-- 02_objective_segmentation.sql
-- Question: How do platforms compare when Sales and Leads campaigns are
-- judged separately, and which platform/objective combinations look
-- efficient, average, or wasteful?
--
-- CASE WHEN is SQL's if/else. Here it does two jobs:
--   1. Labels the cost metric correctly: CPA for Sales, CPL for Leads.
--   2. Buckets each platform/objective into an efficiency tier based on
--      ROAS, so a manager can scan the table without reading every number.
--
-- Tier thresholds are a judgement call, stated openly so they can be
-- challenged: ROAS >= 2 "Efficient", 1-2 "Marginal", < 1 "Loss-making"
-- (revenue does not cover spend). They are NOT statistical tests.

WITH platform_objective AS (
    -- First aggregate to one row per platform + objective.
    SELECT
        platform,
        objective,
        COUNT(*)              AS campaign_days,
        SUM(spend)            AS spend_usd,
        SUM(impressions)      AS impressions,
        SUM(clicks)           AS clicks,
        SUM(conversions)      AS conversions,
        SUM(revenue)          AS revenue_usd
    FROM campaigns
    WHERE funnel_stage = 'Conversion'
    GROUP BY platform, objective
)
SELECT
    platform,
    objective,
    campaign_days,
    ROUND(spend_usd, 2)    AS spend_usd,
    conversions,
    ROUND(revenue_usd, 2)  AS revenue_usd,
    ROUND(100.0 * clicks / impressions, 3)      AS ctr_pct,
    ROUND(100.0 * conversions / clicks, 3)      AS click_to_conversion_pct,
    ROUND(spend_usd / clicks, 3)                AS cpc_usd,

    -- Same formula, different business meaning depending on objective.
    CASE
        WHEN objective = 'Sales' THEN 'CPA (cost per sale)'
        WHEN objective = 'Leads' THEN 'CPL (cost per lead)'
        ELSE 'Cost per conversion'
    END AS cost_metric_name,
    ROUND(spend_usd / conversions, 2)           AS cost_per_conversion_usd,
    ROUND(revenue_usd / conversions, 2)         AS revenue_per_conversion_usd,
    ROUND(revenue_usd / spend_usd, 3)           AS roas,

    CASE
        WHEN revenue_usd / spend_usd >= 2 THEN 'Efficient (ROAS >= 2)'
        WHEN revenue_usd / spend_usd >= 1 THEN 'Marginal (ROAS 1-2)'
        ELSE 'Loss-making (ROAS < 1)'
    END AS efficiency_tier
FROM platform_objective
ORDER BY objective, roas DESC;
