-- ============================================================
-- Marketing Dashboard — Analytical Views
-- Execute after schema.sql and data load.
-- All four views feed directly into Power BI.
-- ============================================================

USE marketing_dashboard;

-- ── 1. Channel-level performance ────────────────────────────
-- Power BI Page 1: ROAS by Channel bar chart + donut spend share
DROP VIEW IF EXISTS v_channel_performance;
CREATE VIEW v_channel_performance AS
SELECT
    c.channel,
    SUM(dm.spend)                                                  AS total_spend,
    SUM(dm.revenue)                                                AS total_revenue,
    ROUND(SUM(dm.revenue)      / NULLIF(SUM(dm.spend), 0),   2)   AS roas,
    SUM(dm.impressions)                                            AS total_impressions,
    SUM(dm.clicks)                                                 AS total_clicks,
    ROUND(SUM(dm.clicks)       / NULLIF(SUM(dm.impressions), 0) * 100, 2) AS ctr_pct,
    SUM(dm.conversions)                                            AS total_conversions,
    ROUND(SUM(dm.spend)        / NULLIF(SUM(dm.conversions), 0),  2)   AS cpa,
    ROUND(SUM(dm.conversions)  / NULLIF(SUM(dm.clicks), 0) * 100, 2)   AS click_to_conv_pct,
    SUM(dm.leads)                                                  AS total_leads,
    ROUND(SUM(dm.spend)        / NULLIF(SUM(dm.leads), 0),        2)   AS cpl
FROM daily_metrics dm
JOIN campaigns      c  ON dm.campaign_id = c.campaign_id
GROUP BY c.channel
ORDER BY total_revenue DESC;


-- ── 2. Funnel drop-off by channel ───────────────────────────
-- Power BI Page 2: Funnel chart data + stage conversion table
DROP VIEW IF EXISTS v_funnel_dropoff;
CREATE VIEW v_funnel_dropoff AS
SELECT
    c.channel,
    SUM(dm.impressions)   AS impressions,
    SUM(dm.clicks)        AS clicks,
    SUM(dm.leads)         AS leads,
    SUM(dm.mqls)          AS mqls,
    SUM(dm.sqls)          AS sqls,
    SUM(dm.opportunities) AS opportunities,
    SUM(dm.conversions)   AS conversions,

    -- Stage-to-stage conversion rates (the lines that appear in interview discussions)
    ROUND(SUM(dm.clicks)        / NULLIF(SUM(dm.impressions),   0) * 100, 2) AS imp_to_click_pct,
    ROUND(SUM(dm.leads)         / NULLIF(SUM(dm.clicks),        0) * 100, 2) AS click_to_lead_pct,
    ROUND(SUM(dm.mqls)          / NULLIF(SUM(dm.leads),         0) * 100, 2) AS lead_to_mql_pct,
    ROUND(SUM(dm.sqls)          / NULLIF(SUM(dm.mqls),          0) * 100, 2) AS mql_to_sql_pct,
    ROUND(SUM(dm.opportunities) / NULLIF(SUM(dm.sqls),          0) * 100, 2) AS sql_to_opp_pct,
    ROUND(SUM(dm.conversions)   / NULLIF(SUM(dm.opportunities), 0) * 100, 2) AS opp_to_conv_pct,

    -- End-to-end: how many impressions does it take to get one conversion?
    ROUND(SUM(dm.conversions) / NULLIF(SUM(dm.impressions), 0) * 10000, 2)  AS conv_per_10k_imp
FROM daily_metrics dm
JOIN campaigns      c  ON dm.campaign_id = c.campaign_id
GROUP BY c.channel
ORDER BY conversions DESC;


-- ── 3. Campaign KPIs (deep-dive) ────────────────────────────
-- Power BI Page 3: Scatter plot source + KPI table
DROP VIEW IF EXISTS v_campaign_kpis;
CREATE VIEW v_campaign_kpis AS
SELECT
    c.campaign_id,
    c.campaign_name,
    c.channel,
    c.objective,
    c.total_budget,
    SUM(dm.spend)                                                           AS actual_spend,
    ROUND(SUM(dm.spend)       / NULLIF(c.total_budget, 0) * 100,      1)   AS budget_used_pct,
    SUM(dm.revenue)                                                         AS total_revenue,
    ROUND(SUM(dm.revenue)     / NULLIF(SUM(dm.spend), 0),             2)   AS roas,
    SUM(dm.impressions)                                                     AS impressions,
    SUM(dm.clicks)                                                          AS clicks,
    ROUND(SUM(dm.clicks)      / NULLIF(SUM(dm.impressions), 0) * 100, 2)   AS ctr_pct,
    SUM(dm.leads)                                                           AS leads,
    ROUND(SUM(dm.spend)       / NULLIF(SUM(dm.leads), 0),             2)   AS cpl,
    SUM(dm.conversions)                                                     AS conversions,
    ROUND(SUM(dm.spend)       / NULLIF(SUM(dm.conversions), 0),       2)   AS cpa,
    ROUND(SUM(dm.conversions) / NULLIF(SUM(dm.leads), 0) * 100,       2)   AS lead_conv_rate_pct,
    -- Net profit proxy (revenue - spend); ignores fixed costs
    ROUND(SUM(dm.revenue)     - SUM(dm.spend),                         2)   AS gross_profit
FROM daily_metrics dm
JOIN campaigns      c  ON dm.campaign_id = c.campaign_id
GROUP BY c.campaign_id, c.campaign_name, c.channel, c.objective, c.total_budget
ORDER BY roas DESC;


-- ── 4. Monthly trends (spend vs revenue) ────────────────────
-- Power BI Page 1: Line/area trend chart
DROP VIEW IF EXISTS v_monthly_trends;
CREATE VIEW v_monthly_trends AS
SELECT
    DATE_FORMAT(dm.date, '%Y-%m')                                       AS month,
    c.channel,
    SUM(dm.spend)                                                        AS spend,
    SUM(dm.revenue)                                                      AS revenue,
    ROUND(SUM(dm.revenue) / NULLIF(SUM(dm.spend), 0), 2)                AS roas,
    SUM(dm.impressions)                                                  AS impressions,
    SUM(dm.clicks)                                                       AS clicks,
    SUM(dm.leads)                                                        AS leads,
    SUM(dm.conversions)                                                  AS conversions
FROM daily_metrics dm
JOIN campaigns      c  ON dm.campaign_id = c.campaign_id
GROUP BY DATE_FORMAT(dm.date, '%Y-%m'), c.channel
ORDER BY month, channel;
