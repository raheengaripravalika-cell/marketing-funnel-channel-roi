-- 03_funnel_stage_and_trend.sql
-- Question: How is spend split across funnel stages, and is
-- Conversion-stage efficiency improving or worsening over time?
--
-- This file returns the monthly Conversion-stage trend. The funnel-stage
-- split is in outputs/funnel_stage_summary.csv (same aggregation, grouped
-- by funnel_stage instead of month).
--
-- Reading the trend honestly: monthly ROAS can move because performance
-- changed OR because the platform/objective mix changed that month.
-- Before claiming "efficiency improved", check whether Google Search
-- (the highest-ROAS platform) simply took a bigger share of spend.

SELECT
    month,
    COUNT(*)                                AS campaign_days,
    ROUND(SUM(spend), 2)                    AS spend_usd,
    SUM(impressions)                        AS impressions,
    SUM(clicks)                             AS clicks,
    SUM(conversions)                        AS conversions,
    ROUND(SUM(revenue), 2)                  AS revenue_usd,
    ROUND(100.0 * SUM(clicks) / SUM(impressions), 3)   AS ctr_pct,
    ROUND(100.0 * SUM(conversions) / SUM(clicks), 3)   AS click_to_conversion_pct,
    ROUND(SUM(spend) / SUM(conversions), 2)            AS cost_per_conversion_usd,
    ROUND(SUM(revenue) / SUM(spend), 3)                AS roas,

    -- Share of this month's Conversion spend that went to Google Search.
    -- If ROAS and this share rise together, mix is doing the work.
    ROUND(
        100.0 * SUM(CASE WHEN platform = 'Google Search' THEN spend ELSE 0 END)
        / SUM(spend), 1
    ) AS google_search_spend_share_pct
FROM campaigns
WHERE funnel_stage = 'Conversion'
GROUP BY month
ORDER BY month;
