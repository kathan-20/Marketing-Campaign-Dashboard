# Marketing Campaign & Funnel Performance Dashboard
## Complete Project Explanation Document

---

## 1. Project Overview

This project is an end-to-end data analytics solution that answers two core business questions:
- **Which marketing channels deliver the best return on investment?**
- **Where in the funnel are we losing prospects?**

The project simulates a real-world marketing analytics pipeline used by digital marketing teams to evaluate campaign performance across multiple channels including Google Search, Facebook, Instagram, LinkedIn, Email, and Organic SEO.

---

## 2. Business Problem

Marketing teams spend thousands of dollars across multiple channels without always knowing which ones are actually driving revenue. This dashboard helps marketing managers and business stakeholders:

- Compare ROAS (Return on Ad Spend) across channels
- Identify which funnel stage has the highest drop-off rate
- Find underperforming campaigns that are wasting budget
- Track monthly spend vs revenue trends to spot seasonality
- Calculate key KPIs: CPA, CPL, CTR, and Conversion Rate

---

## 3. Tools & Technologies Used

| Tool | Purpose |
|---|---|
| **Python** | Data generation, cleaning, and ETL pipeline |
| **MySQL** | Data storage, schema design, and analytical views |
| **Power BI** | Interactive 3-page dashboard with DAX measures |
| **pandas** | Data manipulation and cleaning |
| **mysql-connector-python** | Python-MySQL integration |
| **openpyxl** | Excel export for Power BI data source |

---

## 4. Dataset

### Source
Synthetic dataset generated using Python to simulate 6 months (Jan–Jun 2024) of real marketing campaign data across 15 campaigns and 7 channels.

### Campaigns
| Channel | Campaigns | Budget |
|---|---|---|
| Google Search | Brand, Competitor, Product Keywords | $19,000 |
| Google Display | Remarketing, Prospecting | $7,000 |
| Facebook | Awareness, Retargeting | $9,500 |
| Instagram | Stories, Feed | $6,500 |
| LinkedIn | B2B Sponsored, Lead Gen Forms | $12,000 |
| Email | Newsletter, Drip, Re-engagement | $2,400 |
| Organic SEO | Organic Traffic | $0 |

### Data Quality Issues Introduced (for ETL demonstration)
| Issue | Count | How Fixed |
|---|---|---|
| Mixed date formats (YYYY-MM-DD, MM/DD/YYYY, Month DD YYYY) | ~30% of rows | Multi-format strptime parser |
| Missing revenue values | ~12% of rows | Imputed from campaign avg revenue/conversion |
| Negative spend rows (ad refunds) | 8 rows | Quarantined to audit CSV |
| Duplicate rows | 20 rows | drop_duplicates() |
| Missing channel names | 2 campaigns | Backfilled via campaign_id lookup |
| Funnel monotonicity breaks | Multiple | Each stage capped at parent stage |

---

## 5. Python ETL Pipeline

### Script 1: generate_synthetic_data.py
**Purpose:** Creates raw CSV files with realistic but intentionally dirty data

**Key techniques:**
- Binomial sampling for funnel stage counts (realistic probabilistic model)
- Per-campaign ROAS targets to ensure realistic channel differentiation
- Seasonal multipliers (March +15%, June +22%)
- Campaign-level performance modifiers (0.85x to 1.20x)
- Poisson distribution for daily conversion counts

**Output:**
- `campaigns_raw.csv` — 15 campaigns with 2 missing channel names
- `daily_metrics_raw.csv` — 2,750 rows with all data quality issues injected

---

### Script 2: clean_data.py
**Purpose:** Fixes all data quality issues and prepares clean data for MySQL

**Steps performed:**
1. Parse all date formats into standard YYYY-MM-DD
2. Remove 20 duplicate rows
3. Quarantine 8 negative spend rows to `audit_negative_spend.csv`
4. Fill missing impressions with 0
5. Fill missing revenue using campaign-level average revenue per conversion
6. Enforce funnel monotonicity (each stage ≤ previous stage)
7. Backfill 2 missing channel names from lookup dictionary

**Output:**
- `campaigns.csv` — 15 clean rows
- `daily_metrics.csv` — 2,722 clean rows
- `audit_negative_spend.csv` — 8 quarantined refund rows

---

### Script 3: load_to_mysql.py
**Purpose:** Loads clean data into MySQL database

**Key features:**
- Creates database and tables automatically if they don't exist
- Uses `ON DUPLICATE KEY UPDATE` for idempotent loads (safe to re-run)
- Batch inserts in groups of 500 rows for performance
- Row count verification after each load
- Uses `use_pure=True` for MySQL 9.x compatibility

---

### main.py
**Purpose:** Single entry point to run the entire pipeline

```
python main.py
```
Runs all 3 steps in sequence automatically.

---

## 6. MySQL Database

### Schema
**campaigns table** — 15 rows, one per campaign
- campaign_id, campaign_name, channel, objective, start_date, end_date, total_budget, status

**daily_metrics table** — 2,722 rows, one per campaign per day
- metric_id, campaign_id, date, impressions, clicks, spend, leads, mqls, sqls, opportunities, conversions, revenue

### Analytical Views (4 views)

**v_channel_performance**
- Aggregates all metrics by channel
- Calculates: ROAS, CTR, CPA, CPL, conversion rate
- Used for: Page 1 bar chart and donut chart

**v_funnel_dropoff**
- Shows stage-by-stage conversion rates by channel
- Calculates: imp→click%, click→lead%, lead→MQL%, MQL→SQL%, SQL→opp%, opp→conv%
- Used for: Page 2 drop-off table

**v_campaign_kpis**
- Full KPI set per individual campaign
- Calculates: ROAS, CPA, CPL, CTR, budget utilization%, gross profit
- Used for: Page 3 scatter plot, CPA chart, KPI table

**v_monthly_trends**
- Monthly spend, revenue, leads, conversions by channel
- Used for: Page 1 line chart

---

## 7. Power BI Dashboard

### Page 1 — Executive Overview
**Purpose:** Give leadership a quick snapshot of overall performance

**Visuals:**
- 3 Slicers: Channel, Date Range, Objective (synced across all pages)
- 4 KPI Cards: Total Spend ($58.8K), Total Revenue ($153.7K), ROAS (2.61x), Total Conversions (469)
- Line Chart: Monthly Spend vs Revenue trend (Jan–Jun 2024)
- Bar Chart: ROAS by Channel with conditional colors (Green ≥3x, Orange 2-3x, Red <2x)
- Donut Chart: Spend distribution by channel

**Key Insight:** Email delivers 6x ROAS with only 4.1% of total budget — the most efficient channel.

---

### Page 2 — Funnel Analysis
**Purpose:** Show where prospects drop off in the marketing funnel

**Visuals:**
- Funnel Chart: Clicks (248,980) → Leads (16,652) → MQLs (9,115) → SQLs (4,994) → Opportunities (1,355) → Conversions (469)
- Bar Chart: Leads generated by channel
- Drop-off Table: Stage conversion rates per channel

**Key Insight:** The biggest drop-off is Click→Lead (6.7%) meaning landing pages need optimization. LinkedIn has the best lead quality (highest MQL rate at 45-65%).

---

### Page 3 — Campaign Deep Dive
**Purpose:** Identify individual campaign over and under-performers

**Visuals:**
- Scatter Plot: Spend vs Revenue (bubble size = conversions, color = channel)
- Bar Chart: CPA by Campaign (sorted ascending — lower is better)
- KPI Table: All campaign metrics with sortable columns

**Key Insight:** Google Brand Keywords delivers the highest revenue ($32.4K) with a 3.92x ROAS. Facebook Awareness has the highest CPA ($268) — a candidate for budget reallocation.

---

## 8. Key Metrics Explained

| Metric | Formula | What It Means |
|---|---|---|
| **ROAS** | Revenue ÷ Ad Spend | How many dollars returned per dollar spent |
| **CPA** | Spend ÷ Conversions | Cost to acquire one customer |
| **CPL** | Spend ÷ Leads | Cost to generate one lead |
| **CTR** | Clicks ÷ Impressions | Ad creative effectiveness |
| **MQL Rate** | MQLs ÷ Leads | Lead qualification efficiency |
| **Funnel Conv Rate** | Conversions ÷ Clicks | End-to-end efficiency |

---

## 9. Key Business Insights

1. **Email is the most efficient channel** — 5.95x ROAS with only $2,724 spend. Scale this first.
2. **Google Search is the highest revenue driver** — $65K revenue, 3.2x ROAS, reliable performer.
3. **Facebook Awareness has negative ROI signals** — 0.93x ROAS. Consider shifting budget to retargeting.
4. **LinkedIn has high CPA ($365) but high AOV** — viable for B2B; optimize lead gen campaigns.
5. **Organic SEO generates $9.6K with zero spend** — invest more in SEO content.
6. **March and June show seasonal revenue peaks** — plan campaign budgets around these months.
7. **Click → Lead is the biggest funnel drop** — landing page conversion rate needs improvement.

---

## 10. How to Run the Project

```bash
# Step 1: Install dependencies
pip install -r requirements.txt

# Step 2: Update MySQL password in main.py (line 22)

# Step 3: Run the full pipeline
python main.py

# Step 4: Run sql/views.sql in MySQL Workbench

# Step 5: Open Power BI and load powerbi/marketing_dashboard.xlsx
```

---

## 11. Skills Demonstrated

- **Python:** Data generation, ETL pipeline, pandas data cleaning, MySQL integration
- **SQL:** Normalized schema design, analytical views, window functions (LAG, RANK), aggregations
- **Power BI:** Data modeling, DAX measures, interactive slicers, cross-filtering, scatter plots, funnel charts
- **Marketing Analytics:** ROAS, CPA, CPL, CTR, funnel analysis, campaign optimization
- **Data Quality:** Handling mixed formats, nulls, duplicates, and audit trails
- **Business Thinking:** Translating raw data into actionable marketing insights
