-- ============================================================
-- Marketing Dashboard — Sample Analytical Queries
-- Great to walk through in interviews to show SQL fluency.
-- ============================================================

USE marketing_dashboard;


-- ── Q1. Top 5 campaigns by ROAS ─────────────────────────────
-- "Which campaigns are delivering the highest return?"
SELECT
    campaign_name,
    channel,
    ROUND(actual_spend,   0)  AS spend,
    ROUND(total_revenue,  0)  AS revenue,
    roas,
    conversions
FROM v_campaign_kpis
ORDER BY roas DESC
LIMIT 5;


-- ── Q2. Where in the funnel are we losing the most leads? ───
-- Surfaces the stage with the steepest drop-off across all channels.
SELECT
    channel,
    imp_to_click_pct   AS "Imp→Click %",
    click_to_lead_pct  AS "Click→Lead %",
    lead_to_mql_pct    AS "Lead→MQL %",
    mql_to_sql_pct     AS "MQL→SQL %",
    sql_to_opp_pct     AS "SQL→Opp %",
    opp_to_conv_pct    AS "Opp→Conv %"
FROM v_funnel_dropoff
ORDER BY conversions DESC;


-- ── Q3. Month-over-month revenue growth ─────────────────────
-- Calculates MoM Δ using LAG() — shows window function fluency.
SELECT
    month,
    SUM(revenue)                                                          AS revenue,
    LAG(SUM(revenue)) OVER (ORDER BY month)                               AS prev_month_revenue,
    ROUND(
        (SUM(revenue) - LAG(SUM(revenue)) OVER (ORDER BY month))
        / NULLIF(LAG(SUM(revenue)) OVER (ORDER BY month), 0) * 100,
    1)                                                                    AS mom_growth_pct
FROM v_monthly_trends
GROUP BY month
ORDER BY month;


-- ── Q4. Channel budget efficiency ───────────────────────────
-- Compares how each channel converts budget → revenue relative to its peers.
SELECT
    channel,
    ROUND(SUM(total_spend), 0)                                            AS total_spend,
    ROUND(SUM(total_revenue), 0)                                          AS total_revenue,
    ROUND(AVG(roas), 2)                                                   AS avg_roas,
    ROUND(AVG(cpa),  2)                                                   AS avg_cpa,
    ROUND(AVG(cpl),  2)                                                   AS avg_cpl,
    -- Rank channels so we can quickly see who's most efficient
    RANK() OVER (ORDER BY AVG(roas) DESC)                                 AS roas_rank
FROM v_channel_performance
GROUP BY channel
ORDER BY avg_roas DESC;


-- ── Q5. Underperforming campaigns (spend > budget, low ROAS) ─
-- Flags campaigns that overspent AND returned below 2x ROAS.
SELECT
    campaign_name,
    channel,
    ROUND(total_budget,   0)  AS budget,
    ROUND(actual_spend,   0)  AS spend,
    ROUND(total_revenue,  0)  AS revenue,
    roas,
    budget_used_pct
FROM v_campaign_kpis
WHERE roas < 2.0
  AND budget_used_pct > 90
ORDER BY roas ASC;


-- ── Q6. Daily spend vs. revenue rolling 7-day average ───────
-- Useful for spotting seasonality without single-day noise.
SELECT
    date,
    SUM(spend)                                                            AS daily_spend,
    SUM(revenue)                                                          AS daily_revenue,
    ROUND(AVG(SUM(spend))   OVER (ORDER BY date ROWS BETWEEN 6 PRECEDING AND CURRENT ROW), 2) AS spend_7d_avg,
    ROUND(AVG(SUM(revenue)) OVER (ORDER BY date ROWS BETWEEN 6 PRECEDING AND CURRENT ROW), 2) AS revenue_7d_avg
FROM daily_metrics
GROUP BY date
ORDER BY date;
