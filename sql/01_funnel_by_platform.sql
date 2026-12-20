-- 01_funnel_by_platform.sql
-- Question: For Conversion-stage campaigns only, how does each platform
-- perform through the funnel (impressions -> clicks -> conversions),
-- and what does each step cost?
--
-- Why Conversion-stage only? Revenue is only populated for Sales/Leads
-- (Conversion) campaigns in this dataset. Including Awareness rows would
-- punish platforms that run more top-of-funnel activity, which is a mix
-- effect, not an efficiency effect.
--
-- KPI rule used everywhere in this project: sum first, then divide.
-- CTR = total clicks / total impressions. Never average row-level CTRs,
-- because that gives a $20 campaign the same weight as a $3,000 one.
--
-- SQLite dialect. For MySQL/PostgreSQL the only change needed is that
-- division of integers may need CAST(... AS DECIMAL) in some setups.

SELECT
    platform,
    COUNT(*)                                   AS campaign_days,
    ROUND(SUM(spend), 2)                       AS spend_usd,
    SUM(impressions)                           AS impressions,
    SUM(clicks)                                AS clicks,
    SUM(conversions)                           AS conversions,
    ROUND(SUM(revenue), 2)                     AS revenue_usd,

    -- Funnel conversion rates (%)
    ROUND(100.0 * SUM(clicks)      / SUM(impressions), 3) AS ctr_pct,
    ROUND(100.0 * SUM(conversions) / SUM(clicks), 3)      AS click_to_conversion_pct,
    ROUND(100.0 * SUM(conversions) / SUM(impressions), 4) AS impression_to_conversion_pct,

    -- Unit costs (USD). Cost per conversion mixes Sales (CPA) and Leads
    -- (CPL) here; file 02 splits them, because a sale and a lead are
    -- not worth the same money.
    ROUND(SUM(spend) / SUM(clicks), 3)         AS cpc_usd,
    ROUND(SUM(spend) / SUM(conversions), 2)    AS cost_per_conversion_usd,

    -- Return on ad spend: revenue per $1 of spend.
    ROUND(SUM(revenue) / SUM(spend), 3)        AS roas
FROM campaigns
WHERE funnel_stage = 'Conversion'
GROUP BY platform
ORDER BY roas DESC;
