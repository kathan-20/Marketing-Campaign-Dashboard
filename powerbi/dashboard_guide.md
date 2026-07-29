# Power BI Dashboard Setup Guide
## Marketing Campaign & Funnel Performance Dashboard

---

## Step 1 — Connect to MySQL

1. **Get Data → MySQL database**
2. Server: `localhost` | Database: `marketing_dashboard`
3. Import these four views (do **not** import the raw tables — views have the joins built in):
   - `v_channel_performance`
   - `v_funnel_dropoff`
   - `v_campaign_kpis`
   - `v_monthly_trends`
4. Also import `campaigns` (for slicers)
5. Click **Load**

---

## Step 2 — Data Model

Power BI should auto-detect the relationship. Verify in **Model view**:

```
campaigns (campaign_id PK)
    ↓  1 : *
daily_metrics (campaign_id FK)
```

The four views are flat tables — no additional relationships needed for them.

---

## Step 3 — DAX Measures

Create these in a dedicated **"_Measures"** table (right-click → New Table → `_Measures = {}`).

```dax
-- Core financials
Total Spend    = SUM(daily_metrics[spend])
Total Revenue  = SUM(daily_metrics[revenue])
Total Leads    = SUM(daily_metrics[leads])
Total Conv     = SUM(daily_metrics[conversions])

-- Marketing KPIs
ROAS = DIVIDE([Total Revenue], [Total Spend], 0)

CTR =
DIVIDE(
    SUM(daily_metrics[clicks]),
    SUM(daily_metrics[impressions]),
    0
)

CPA =
DIVIDE([Total Spend], [Total Conv], 0)

CAC = [CPA]   -- same formula; rename for audience (B2B = CAC, B2C = CPA)

CPL =
DIVIDE([Total Spend], [Total Leads], 0)

Lead-to-Conv Rate =
DIVIDE([Total Conv], [Total Leads], 0)

Gross Profit = [Total Revenue] - [Total Spend]

-- Formatted display versions
ROAS Label    = FORMAT([ROAS], "0.00") & "x"
CTR Label     = FORMAT([CTR], "0.00%")
CPA Label     = "$" & FORMAT([CPA], "#,0.00")
```

---

## Page 1 — Executive Overview

**Canvas size:** 1280 × 720 (16:9)

### Layout (top → bottom)

```
┌─────────────────────────────────────────────────────────────┐
│  [Slicer: Channel]  [Slicer: Month]  [Slicer: Objective]    │  ← Row 1 — filters
├───────────┬───────────┬───────────┬───────────────────────  │
│Total Spend│Tot Revenue│   ROAS    │  Total Conversions       │  ← Row 2 — KPI cards
├───────────┴───────────┴───────────┴───────────────────────  │
│                                                              │
│        Line Chart — Monthly Spend vs Revenue                 │  ← Row 3 (60% width)
│                                                              │
├────────────────────────────┬────────────────────────────────┤
│  Bar — ROAS by Channel     │  Donut — Spend by Channel      │  ← Row 4
└────────────────────────────┴────────────────────────────────┘
```

### Visual configs

**KPI Cards (4 cards, Row 2)**
- Card 1: Value = `[Total Spend]`, format = `$#,0`
- Card 2: Value = `[Total Revenue]`, format = `$#,0`
- Card 3: Value = `[ROAS]`, format = `0.00"x"` — conditional color: green ≥ 3, amber 2–3, red < 2
- Card 4: Value = `[Total Conv]`, format = `#,0`

**Line Chart — Monthly Spend vs Revenue (source: v_monthly_trends)**
- X-axis: `month`
- Y-axis Line 1: `SUM(v_monthly_trends[spend])` — label "Spend", color orange
- Y-axis Line 2: `SUM(v_monthly_trends[revenue])` — label "Revenue", color blue
- Enable Data Labels on both lines
- Title: "Monthly Spend vs Revenue (Jan–Jun 2024)"

**Clustered Bar — ROAS by Channel (source: v_channel_performance)**
- Y-axis: `channel`
- X-axis: `roas`
- Sort descending by ROAS
- Add data labels
- Conditional formatting on bars: green > 3x, amber 2–3x, red < 2x
- Title: "Return on Ad Spend by Channel"

**Donut — Spend Share (source: v_channel_performance)**
- Values: `total_spend`
- Legend: `channel`
- Center label: `[Total Spend]` with `$#,0` format
- Title: "Spend Distribution by Channel"

---

## Page 2 — Funnel Analysis

This page is your differentiator. Most portfolios don't have a funnel chart.

### Layout

```
┌──────────────────────────────────────────────────────────┐
│  [Slicer: Channel]          [Slicer: Month]              │
├───────────────────────────────────┬──────────────────────┤
│                                   │  Stage Drop-off Table│
│      Funnel Chart                 │  (with % conversion) │
│   (Impressions → Conversions)     │                      │
│                                   │                      │
├───────────────────────────────────┴──────────────────────┤
│         Stacked Bar — Leads by Channel per Month         │
└──────────────────────────────────────────────────────────┘
```

### Funnel Chart setup (source: v_funnel_dropoff)

Power BI has a built-in **Funnel** visual (find in Visualizations pane).

You need to **unpivot** v_funnel_dropoff to get a "stage" column.  
Do this in **Power Query → Transform → Unpivot Columns**:

1. Select columns: `impressions`, `clicks`, `leads`, `mqls`, `sqls`, `opportunities`, `conversions`
2. Unpivot → rename result columns to `Stage` and `Count`
3. Add a custom **Sort Order** column:
   ```
   Stage Order:
   impressions   = 1
   clicks        = 2
   leads         = 3
   mqls          = 4
   sqls          = 5
   opportunities = 6
   conversions   = 7
   ```
4. Sort `Stage` by `Stage Order`

**Funnel Visual:**
- Group: `Stage`
- Values: `SUM(Count)`
- Enable "% of first" to show drop-off rates automatically
- Color each stage differently (Format → Data colors)
- Title: "Full Marketing Funnel — Impressions to Conversions"

**Stage Conversion Table**  
Use a **Matrix** or **Table** visual (source: v_funnel_dropoff, filtered by selected channel slicer):

| Stage | Count | Drop-off % |
|-------|-------|-----------|
| Impressions | … | — |
| Clicks | … | imp_to_click_pct |
| Leads | … | click_to_lead_pct |
| MQLs | … | lead_to_mql_pct |
| SQLs | … | mql_to_sql_pct |
| Opportunities | … | sql_to_opp_pct |
| Conversions | … | opp_to_conv_pct |

Add conditional formatting on the `Drop-off %` column: red = < 20%, amber = 20–40%, green = > 40%.

**Stacked Bar — Leads by Channel per Month (source: v_monthly_trends)**
- X-axis: `month`
- Y-axis: `SUM(leads)`
- Legend: `channel`
- Title: "Monthly Lead Volume by Channel"

---

## Page 3 — Campaign Deep Dive

### Layout

```
┌──────────────────────────────────────────────────────────┐
│  [Slicer: Channel]  [Slicer: Objective]                  │
├────────────────────────────┬─────────────────────────────┤
│                            │                             │
│  Scatter Plot              │  Bar — CPA by Campaign      │
│  Spend vs Revenue          │  (sorted ascending)         │
│  (bubble = conversions)    │                             │
│                            │                             │
├────────────────────────────┴─────────────────────────────┤
│  Table — Campaign KPIs with conditional formatting       │
└──────────────────────────────────────────────────────────┘
```

### Scatter Plot — Spend vs Revenue (source: v_campaign_kpis)

This is the interview showpiece — it immediately reveals over/underperformers.

- X-axis: `actual_spend` | title "Ad Spend ($)"
- Y-axis: `total_revenue` | title "Revenue ($)"
- Size (bubble): `conversions`
- Legend: `channel`
- Details: `campaign_name` (hover tooltip)
- Add a **constant line** at Y = 3× X (ROAS = 3 target line):
  - Analytics pane → Constant Line → Y = 3x (you'll need to set this as a visual reference line)
- Title: "Spend vs Revenue by Campaign (bubble = conversions)"
- Annotation idea: label top 3 performers and bottom 2 to guide the eye

**Bar Chart — CPA by Campaign (source: v_campaign_kpis)**
- Y-axis: `campaign_name`
- X-axis: `cpa`
- Sort ascending (lower CPA = better)
- Conditional format: green < $50, amber $50–$120, red > $120
- Title: "Cost Per Acquisition by Campaign"

**Campaign KPI Table (source: v_campaign_kpis)**

Columns to show:
| Column | Format | Conditional Formatting |
|--------|--------|----------------------|
| campaign_name | text | — |
| channel | text | — |
| actual_spend | $#,0 | — |
| total_revenue | $#,0 | — |
| roas | 0.00 | Data bars (green) |
| ctr_pct | 0.00% | — |
| cpa | $#,0.00 | Red if > $100 |
| lead_conv_rate_pct | 0.00% | Data bars (blue) |
| budget_used_pct | 0% | Red if > 105% (overspent) |

Enable **Sort** on all numeric columns. Enable **Row highlighting** on hover.

---

## Step 4 — Slicers (add to every page via Sync Slicers)

1. **Channel** — Dropdown, multi-select, source: `campaigns[channel]`
2. **Month** — Between-style date slicer, source: `daily_metrics[date]`
3. **Objective** — Dropdown, source: `campaigns[objective]`

Use **View → Sync Slicers** so selecting a channel on Page 1 also filters Pages 2 and 3.

---

## Step 5 — Theme & Formatting

- Download a professional free theme: search "Power BI financial theme JSON"
- Or set manually: Home → Themes → Customize → Primary color `#0F4C81` (dark blue)
- Font: Segoe UI throughout
- All chart backgrounds: white with subtle shadow
- Page background: light grey `#F5F5F5`

---

## Key Interview Talking Points

**"How does ROAS differ from ROI?"**  
ROAS = Revenue / Ad Spend (gross, ignores COGS). ROI = (Revenue − Total Cost) / Total Cost. ROAS is the standard paid-media metric because it's calculable in real time.

**"What does the funnel tell you?"**  
The biggest drop-off (e.g., Click → Lead at 3%) means the landing page isn't converting. That's where to invest — not more ad spend.

**"Why is LinkedIn's CPA so high?"**  
LinkedIn CPMs are 2–3× higher than Facebook because it targets by job title/seniority. The tradeoff is higher average order value from B2B buyers.

**"What would you do with a ROAS < 1?"**  
Pause immediately. Then investigate: is it a new brand awareness campaign (where ROAS is the wrong metric), or a performance campaign that's genuinely underwater?
