"""
Generate synthetic marketing campaign data with intentional data-quality issues.

Issues introduced (cleaned by clean_data.py):
  - Mixed date formats: YYYY-MM-DD, MM/DD/YYYY, Month DD YYYY
  - Negative spend rows (ad-platform refunds / billing adjustments)
  - ~12% missing revenue values
  - ~5% missing impression values
  - 20 exact duplicate rows
  - 2 campaigns with missing channel names
"""

import os
import random
import numpy as np
import pandas as pd
from datetime import date, timedelta

random.seed(42)
np.random.seed(42)

RAW_DIR = os.path.join(os.path.dirname(__file__), "..", "data", "raw")
os.makedirs(RAW_DIR, exist_ok=True)

START_DATE = date(2024, 1, 1)
END_DATE   = date(2024, 6, 30)

# ── Campaign master list ────────────────────────────────────────────────────
CAMPAIGNS = [
    # id, name,                              channel,         objective,       budget
    ( 1, "Google - Brand Keywords",          "Google Search", "Conversion",    8000),
    ( 2, "Google - Competitor Keywords",     "Google Search", "Conversion",    6000),
    ( 3, "Google - Product Keywords",        "Google Search", "Consideration", 5000),
    ( 4, "Google Display - Remarketing",     "Google Display","Conversion",    3000),
    ( 5, "Google Display - Prospecting",     "Google Display","Awareness",     4000),
    ( 6, "Facebook - Awareness",             "Facebook",      "Awareness",     5500),
    ( 7, "Facebook - Retargeting",           "Facebook",      "Conversion",    4000),
    ( 8, "Instagram - Stories",              "Instagram",     "Awareness",     3500),
    ( 9, "Instagram - Feed",                 "Instagram",     "Consideration", 3000),
    (10, "LinkedIn - B2B Sponsored",         "LinkedIn",      "Consideration", 7000),
    (11, "LinkedIn - Lead Gen Forms",        "LinkedIn",      "Conversion",    5000),
    (12, "Email - Newsletter",               "Email",         "Consideration", 1000),
    (13, "Email - Drip Campaign",            "Email",         "Conversion",     800),
    (14, "Email - Re-engagement",            "Email",         "Conversion",     600),
    (15, "SEO - Organic Traffic",            "Organic SEO",   "Awareness",        0),
]

# ── Per-campaign ROAS targets ───────────────────────────────────────────────
# Ranges reflect realistic channel performance:
#   Performance/retargeting campaigns: ROAS > 2x
#   Awareness/prospecting campaigns:   ROAS < 1.5x (brand investment)
#   Email: highest efficiency due to low cost + warm audience
CAMPAIGN_ROAS = {
    1:  (2.8, 4.5),   # Brand keywords — high intent, best search ROAS
    2:  (2.2, 3.5),   # Competitor keywords — good but more expensive
    3:  (1.8, 3.0),   # Product keywords — mid-funnel consideration
    4:  (1.5, 2.5),   # Display remarketing — warm audience, decent ROAS
    5:  (0.5, 1.3),   # Display prospecting — awareness play, low direct ROAS
    6:  (0.6, 1.4),   # Facebook awareness — brand building, not direct response
    7:  (2.0, 3.2),   # Facebook retargeting — works well on warm audiences
    8:  (0.4, 1.2),   # Instagram Stories — awareness / top-of-funnel
    9:  (1.2, 2.2),   # Instagram Feed — some direct response
    10: (0.7, 1.5),   # LinkedIn sponsored — thought leadership, lower direct ROI
    11: (1.8, 3.0),   # LinkedIn lead gen — B2B performance; high AOV saves it
    12: (5.0, 8.0),   # Email newsletter — very cost-efficient channel
    13: (6.0, 10.0),  # Email drip — highest ROAS; targeted, already-interested leads
    14: (4.0, 7.0),   # Email re-engagement — slightly lower than drip
}

# ── Per-channel impression / click / funnel parameters ────────────────────
# Used for top-of-funnel metrics (impressions, clicks) and funnel back-fill rates.
CHANNEL_PARAMS = {
    "Google Search":  dict(cpm=(18,25), ctr=(0.040,0.080),
                           mql=(0.35,0.55), sql=(0.40,0.60), opp=(0.50,0.70),
                           conv=(0.30,0.50), lead_back=(3,8),   aov=(280,420)),
    "Google Display": dict(cpm=( 5,10), ctr=(0.003,0.008),
                           mql=(0.20,0.35), sql=(0.30,0.50), opp=(0.40,0.60),
                           conv=(0.20,0.35), lead_back=(4,10),  aov=(220,350)),
    "Facebook":       dict(cpm=(12,18), ctr=(0.010,0.025),
                           mql=(0.25,0.40), sql=(0.30,0.50), opp=(0.40,0.65),
                           conv=(0.20,0.35), lead_back=(4,10),  aov=(200,320)),
    "Instagram":      dict(cpm=(14,20), ctr=(0.008,0.020),
                           mql=(0.20,0.35), sql=(0.25,0.45), opp=(0.35,0.55),
                           conv=(0.18,0.30), lead_back=(5,12),  aov=(180,280)),
    "LinkedIn":       dict(cpm=(35,55), ctr=(0.004,0.010),
                           mql=(0.45,0.65), sql=(0.50,0.70), opp=(0.55,0.75),
                           conv=(0.25,0.45), lead_back=(2,5),   aov=(500,900)),
    "Email":          dict(cpm=( 2, 5), ctr=(0.150,0.250),
                           mql=(0.50,0.70), sql=(0.55,0.75), opp=(0.60,0.80),
                           conv=(0.35,0.55), lead_back=(2,4),   aov=(260,380)),
    "Organic SEO":    dict(cpm=( 0, 0), ctr=(0.020,0.050),
                           mql=(0.30,0.50), sql=(0.35,0.55), opp=(0.45,0.65),
                           conv=(0.25,0.40), lead_back=(3,7),   aov=(250,380)),
}

DATE_FORMATS = ["%Y-%m-%d", "%m/%d/%Y", "%B %d %Y"]


def seasonal_multiplier(d: date) -> float:
    return {1: 0.88, 2: 0.92, 3: 1.15, 4: 1.02, 5: 1.05, 6: 1.22}.get(d.month, 1.0)


def date_range(start: date, end: date):
    d = start
    while d <= end:
        yield d
        d += timedelta(days=1)


def generate_campaigns_csv() -> pd.DataFrame:
    rows = [
        {
            "campaign_id":   cid,
            "campaign_name": name,
            "channel":       channel,
            "objective":     obj,
            "start_date":    START_DATE.strftime("%Y-%m-%d"),
            "end_date":      END_DATE.strftime("%Y-%m-%d"),
            "total_budget":  budget,
            "status":        "Ended",
        }
        for cid, name, channel, obj, budget in CAMPAIGNS
    ]
    df = pd.DataFrame(rows)

    # Inject: two campaigns with missing channel (data quality issue)
    df.loc[df["campaign_id"] == 8,  "channel"] = np.nan
    df.loc[df["campaign_id"] == 13, "channel"] = np.nan

    path = os.path.join(RAW_DIR, "campaigns_raw.csv")
    df.to_csv(path, index=False)
    print(f"  campaigns_raw.csv        — {len(df):>4} rows")
    return df


def generate_daily_metrics_csv() -> pd.DataFrame:
    rows = []

    for cid, name, channel, obj, budget in CAMPAIGNS:
        p = CHANNEL_PARAMS[channel]
        perf_mod = np.random.uniform(0.85, 1.20)
        daily_budget_base = (budget / 6) / 30

        for d in date_range(START_DATE, END_DATE):
            sm = seasonal_multiplier(d)
            weekend_mod = 0.35 if (channel == "LinkedIn" and d.weekday() >= 5) else 1.0

            # ── Spend & Impressions ────────────────────────────────────────────
            if channel == "Organic SEO":
                spend = 0.0
                impressions = max(0, int(np.random.normal(2000 * sm, 300)))
            else:
                spend_mean = daily_budget_base * sm * weekend_mod * perf_mod
                spend = max(0.0, np.random.normal(spend_mean, spend_mean * 0.15))
                cpm = np.random.uniform(*p["cpm"])
                impressions = max(0, int(spend / cpm * 1000)) if cpm else 0

            # ── Clicks (independent of conversions — exposure metric) ──────────
            ctr = np.random.uniform(*p["ctr"])
            clicks = int(np.random.binomial(impressions, min(1.0, ctr))) if impressions > 0 else 0

            # ── Revenue from per-campaign ROAS target ──────────────────────────
            aov = np.random.uniform(*p["aov"])

            if channel == "Organic SEO":
                # Organic has no spend; simulate direct organic revenue
                daily_organic_rev = np.random.uniform(25, 90) * sm * perf_mod
                revenue = round(daily_organic_rev * np.random.uniform(0.7, 1.3), 2)
            elif spend > 0.50:
                roas_range = CAMPAIGN_ROAS[cid]
                daily_roas = (
                    np.random.uniform(*roas_range)
                    * np.random.uniform(0.65, 1.35)   # day-to-day variance
                    * sm
                    * perf_mod
                )
                revenue = round(max(0.0, spend * daily_roas), 2)
            else:
                revenue = 0.0

            # ── Conversions from revenue (Poisson so we get integer counts) ────
            expected_conv = revenue / aov if aov > 0 else 0
            conversions = int(np.random.poisson(max(0, expected_conv)))
            # Snap revenue to actual integer conversions
            revenue = round(conversions * aov * np.random.uniform(0.92, 1.08), 2)

            # ── Back-fill funnel from conversions (ensures monotonicity) ────────
            if conversions > 0:
                conv_r = np.random.uniform(*p["conv"])
                opp_r  = np.random.uniform(*p["opp"])
                sql_r  = np.random.uniform(*p["sql"])
                mql_r  = np.random.uniform(*p["mql"])
                noise  = lambda: np.random.uniform(1.00, 1.15)

                opps  = max(conversions, int(conversions / conv_r * noise()))
                sqls  = max(opps,  int(opps  / opp_r  * noise()))
                mqls  = max(sqls,  int(sqls  / sql_r  * noise()))
                leads = max(mqls,  int(mqls  / mql_r  * noise()))

                # A lead cannot exceed clicks
                leads = min(leads, max(clicks, conversions * int(np.random.uniform(*p["lead_back"]))))
                mqls  = min(mqls,  leads)
                sqls  = min(sqls,  mqls)
                opps  = min(opps,  sqls)
                conversions = min(conversions, opps)
            else:
                # No conversions today — still record top-of-funnel activity
                lead_r = np.random.uniform(0.01, 0.06)
                leads  = int(np.random.binomial(clicks, min(1.0, lead_r))) if clicks > 0 else 0
                mql_r  = np.random.uniform(*p["mql"])
                mqls   = int(np.random.binomial(leads, mql_r)) if leads > 0 else 0
                sql_r  = np.random.uniform(*p["sql"])
                sqls   = int(np.random.binomial(mqls, sql_r)) if mqls > 0 else 0
                opps   = 0
                revenue = 0.0

            # ── Mixed date format (30% of rows — data quality issue) ───────────
            fmt      = random.choice(DATE_FORMATS) if random.random() < 0.30 else "%Y-%m-%d"
            date_str = d.strftime(fmt)

            rows.append({
                "date":          date_str,
                "campaign_id":   cid,
                "impressions":   impressions,
                "clicks":        clicks,
                "spend":         round(spend, 2),
                "leads":         leads,
                "mqls":          mqls,
                "sqls":          sqls,
                "opportunities": opps,
                "conversions":   conversions,
                "revenue":       revenue,
            })

    df = pd.DataFrame(rows)

    # ── Inject data-quality issues ─────────────────────────────────────────────
    neg_idx = random.sample(range(len(df)), 8)
    for i in neg_idx:
        df.loc[i, "spend"] = -round(abs(df.loc[i, "spend"]) * random.uniform(0.1, 0.5), 2)

    df.loc[df.sample(frac=0.12, random_state=1).index, "revenue"]     = np.nan
    df.loc[df.sample(frac=0.05, random_state=2).index, "impressions"] = np.nan
    df = pd.concat([df, df.sample(20, random_state=42)], ignore_index=True)

    path = os.path.join(RAW_DIR, "daily_metrics_raw.csv")
    df.to_csv(path, index=False)
    print(f"  daily_metrics_raw.csv    — {len(df):>4} rows  "
          f"(includes 8 negative-spend, {df['revenue'].isna().sum()} null-revenue, "
          f"20 duplicates)")
    return df


if __name__ == "__main__":
    print("Generating raw data...")
    generate_campaigns_csv()
    generate_daily_metrics_csv()
    print("\nDone. Next step: python clean_data.py")
