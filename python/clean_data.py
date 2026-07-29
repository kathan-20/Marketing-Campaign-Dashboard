"""
ETL — clean raw marketing data and save to data/processed/.

Steps performed:
  1. Standardise mixed date formats → YYYY-MM-DD
  2. Drop exact duplicate rows
  3. Quarantine negative-spend rows to an audit CSV (not deleted — kept for finance reconciliation)
  4. Fill missing impressions with 0; fill missing revenue using campaign-level avg revenue-per-conversion
  5. Enforce funnel monotonicity (each stage count <= previous stage)
  6. Back-fill two known missing channel names by campaign_id lookup
"""

import logging
import os
from datetime import datetime

import numpy as np
import pandas as pd

logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
log = logging.getLogger(__name__)

RAW_DIR  = os.path.join(os.path.dirname(__file__), "..", "data", "raw")
PROC_DIR = os.path.join(os.path.dirname(__file__), "..", "data", "processed")
os.makedirs(PROC_DIR, exist_ok=True)

# Known channel name for campaigns that had nulls in raw file
CHANNEL_BACKFILL = {
    8:  "Instagram",    # Instagram - Stories
    13: "Email",        # Email - Drip Campaign
}


# ── Date parsing ────────────────────────────────────────────────────────────

def parse_date(val) -> datetime | None:
    """Accept YYYY-MM-DD, MM/DD/YYYY, or 'Month DD YYYY'."""
    if pd.isna(val):
        return None
    for fmt in ("%Y-%m-%d", "%m/%d/%Y", "%B %d %Y"):
        try:
            return datetime.strptime(str(val).strip(), fmt)
        except ValueError:
            pass
    log.warning("Unparseable date skipped: '%s'", val)
    return None


# ── Campaigns ───────────────────────────────────────────────────────────────

def clean_campaigns() -> pd.DataFrame:
    src = os.path.join(RAW_DIR,  "campaigns_raw.csv")
    dst = os.path.join(PROC_DIR, "campaigns.csv")

    df = pd.read_csv(src)
    missing_before = df["channel"].isna().sum()

    df["channel"] = df.apply(
        lambda r: CHANNEL_BACKFILL.get(int(r["campaign_id"]), r["channel"])
                  if pd.isna(r["channel"]) else r["channel"],
        axis=1,
    )

    df["start_date"] = pd.to_datetime(df["start_date"]).dt.date
    df["end_date"]   = pd.to_datetime(df["end_date"]).dt.date

    df.to_csv(dst, index=False)
    log.info("campaigns  — %d rows | fixed %d missing channels", len(df), missing_before)
    return df


# ── Daily metrics ───────────────────────────────────────────────────────────

def clean_daily_metrics() -> pd.DataFrame:
    src       = os.path.join(RAW_DIR,  "daily_metrics_raw.csv")
    dst       = os.path.join(PROC_DIR, "daily_metrics.csv")
    audit_dst = os.path.join(PROC_DIR, "audit_negative_spend.csv")

    df = pd.read_csv(src)
    log.info("daily_metrics raw — %d rows", len(df))

    # 1. Parse dates
    df["date"] = df["date"].apply(parse_date)
    bad_dates  = df["date"].isna().sum()
    df = df.dropna(subset=["date"])
    if bad_dates:
        log.warning("Dropped %d rows with unparseable dates", bad_dates)

    # 2. Remove exact duplicates
    before = len(df)
    df = df.drop_duplicates()
    log.info("Removed %d duplicate rows", before - len(df))

    # 3. Quarantine negative spend (billing refunds — do NOT delete; finance needs them)
    neg_mask = df["spend"] < 0
    df[neg_mask].assign(audit_reason="negative_spend").to_csv(audit_dst, index=False)
    log.info("Quarantined %d negative-spend rows → audit_negative_spend.csv", neg_mask.sum())
    df = df[~neg_mask].copy()

    # 4. Fill missing numerics
    df["impressions"] = df["impressions"].fillna(0).astype(int)
    for col in ["clicks", "leads", "mqls", "sqls", "opportunities", "conversions"]:
        df[col] = df[col].fillna(0).astype(int)

    # Revenue: estimate from campaign-level avg revenue-per-conversion
    avg_rpc = (
        df.dropna(subset=["revenue"])
          .groupby("campaign_id")[["revenue", "conversions"]]
          .apply(lambda g: g["revenue"].sum() / max(g["conversions"].sum(), 1), include_groups=False)
    )
    def fill_revenue(row):
        if pd.isna(row["revenue"]):
            return round(row["conversions"] * avg_rpc.get(row["campaign_id"], 0), 2)
        return row["revenue"]

    df["revenue"] = df.apply(fill_revenue, axis=1)

    # 5. Sanity: clicks cannot exceed impressions
    df["clicks"] = df.apply(lambda r: min(r["clicks"], r["impressions"]), axis=1)

    # 6. Funnel monotonicity — each stage cannot exceed the one above it
    df["mqls"]          = df.apply(lambda r: min(r["mqls"],         r["leads"]),        axis=1)
    df["sqls"]          = df.apply(lambda r: min(r["sqls"],         r["mqls"]),         axis=1)
    df["opportunities"] = df.apply(lambda r: min(r["opportunities"], r["sqls"]),        axis=1)
    df["conversions"]   = df.apply(lambda r: min(r["conversions"],  r["opportunities"]),axis=1)

    df["date"] = pd.to_datetime(df["date"])
    df = df.sort_values(["campaign_id", "date"]).reset_index(drop=True)

    df.to_csv(dst, index=False)
    log.info("daily_metrics clean — %d rows saved", len(df))
    return df


# ── Main ────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    print("Cleaning data...\n")
    clean_campaigns()
    clean_daily_metrics()
    print("\nDone. Next step: python load_to_mysql.py")
