"""
Load cleaned marketing data into MySQL.

Prerequisites:
  pip install mysql-connector-python pandas
  Update DB_CONFIG with your MySQL credentials.

Run order:
  1. python generate_synthetic_data.py
  2. python clean_data.py
  3. python load_to_mysql.py        ← this script
  4. Execute sql/views.sql in MySQL Workbench
"""

import logging
import os

import mysql.connector
from mysql.connector import Error
import pandas as pd

logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
log = logging.getLogger(__name__)

# ── Set via environment variables before running ────────────────────────────
DB_CONFIG = {
    "host":     os.environ.get("DB_HOST", "localhost"),
    "port":     int(os.environ.get("DB_PORT", 3306)),
    "user":     os.environ.get("DB_USER", "root"),
    "password": os.environ.get("DB_PASSWORD", ""),
}
DB_NAME  = "marketing_dashboard"
PROC_DIR = os.path.join(os.path.dirname(__file__), "..", "data", "processed")


# ── Helpers ─────────────────────────────────────────────────────────────────

def get_conn(config: dict, include_db: bool = True) -> mysql.connector.MySQLConnection:
    cfg = dict(config)
    cfg["use_pure"] = True   # required for MySQL 9.x caching_sha2_password auth
    if include_db:
        cfg["database"] = DB_NAME
    return mysql.connector.connect(**cfg)


def exec_ddl(cursor, sql: str):
    for stmt in sql.strip().split(";"):
        stmt = stmt.strip()
        if stmt:
            cursor.execute(stmt)


# ── Schema ───────────────────────────────────────────────────────────────────

DDL = f"""
CREATE DATABASE IF NOT EXISTS `{DB_NAME}`
    CHARACTER SET utf8mb4
    COLLATE utf8mb4_unicode_ci;

USE `{DB_NAME}`;

CREATE TABLE IF NOT EXISTS campaigns (
    campaign_id   INT          NOT NULL,
    campaign_name VARCHAR(100) NOT NULL,
    channel       VARCHAR(50)  NOT NULL,
    objective     ENUM('Awareness','Consideration','Conversion') NOT NULL,
    start_date    DATE         NOT NULL,
    end_date      DATE,
    total_budget  DECIMAL(10,2) DEFAULT 0.00,
    status        ENUM('Active','Paused','Ended') DEFAULT 'Active',
    PRIMARY KEY (campaign_id)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS daily_metrics (
    metric_id     INT          NOT NULL AUTO_INCREMENT,
    campaign_id   INT          NOT NULL,
    date          DATE         NOT NULL,
    impressions   INT          DEFAULT 0,
    clicks        INT          DEFAULT 0,
    spend         DECIMAL(10,2) DEFAULT 0.00,
    leads         INT          DEFAULT 0,
    mqls          INT          DEFAULT 0,
    sqls          INT          DEFAULT 0,
    opportunities INT          DEFAULT 0,
    conversions   INT          DEFAULT 0,
    revenue       DECIMAL(10,2) DEFAULT 0.00,
    PRIMARY KEY (metric_id),
    UNIQUE  KEY uq_campaign_date (campaign_id, date),
    FOREIGN KEY (campaign_id) REFERENCES campaigns(campaign_id)
) ENGINE=InnoDB;
"""


# ── Loaders ──────────────────────────────────────────────────────────────────

def load_campaigns(cursor, conn):
    df = pd.read_csv(os.path.join(PROC_DIR, "campaigns.csv"))
    sql = """
        INSERT INTO campaigns (campaign_id, campaign_name, channel, objective,
                               start_date, end_date, total_budget, status)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
        ON DUPLICATE KEY UPDATE
            campaign_name = VALUES(campaign_name),
            channel       = VALUES(channel)
    """
    cols = ["campaign_id","campaign_name","channel","objective",
            "start_date","end_date","total_budget","status"]
    data = [tuple(row) for row in df[cols].itertuples(index=False)]
    cursor.executemany(sql, data)
    conn.commit()
    log.info("campaigns      — %d rows inserted/updated", len(data))


def load_daily_metrics(cursor, conn):
    df = pd.read_csv(os.path.join(PROC_DIR, "daily_metrics.csv"))
    df["date"] = pd.to_datetime(df["date"]).dt.strftime("%Y-%m-%d")

    sql = """
        INSERT INTO daily_metrics
            (campaign_id, date, impressions, clicks, spend,
             leads, mqls, sqls, opportunities, conversions, revenue)
        VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
        ON DUPLICATE KEY UPDATE
            impressions   = VALUES(impressions),
            clicks        = VALUES(clicks),
            spend         = VALUES(spend),
            leads         = VALUES(leads),
            mqls          = VALUES(mqls),
            sqls          = VALUES(sqls),
            opportunities = VALUES(opportunities),
            conversions   = VALUES(conversions),
            revenue       = VALUES(revenue)
    """
    cols = ["campaign_id","date","impressions","clicks","spend",
            "leads","mqls","sqls","opportunities","conversions","revenue"]
    data = [tuple(row) for row in df[cols].itertuples(index=False)]

    # Batch insert for performance
    batch = 500
    for i in range(0, len(data), batch):
        cursor.executemany(sql, data[i:i+batch])
        conn.commit()

    log.info("daily_metrics  — %d rows inserted/updated", len(data))


# ── Main ─────────────────────────────────────────────────────────────────────

def main(config: dict = None):
    cfg = config if config is not None else DB_CONFIG
    try:
        # Step 1: Create DB and tables (no database selected yet)
        conn = get_conn(cfg, include_db=False)
        cursor = conn.cursor()
        exec_ddl(cursor, DDL)
        conn.commit()
        log.info("Database and tables ready")
        cursor.close()
        conn.close()

        # Step 2: Load data
        conn = get_conn(cfg, include_db=True)
        cursor = conn.cursor()
        load_campaigns(cursor, conn)
        load_daily_metrics(cursor, conn)

        # Quick row-count verification
        for table in ("campaigns", "daily_metrics"):
            cursor.execute(f"SELECT COUNT(*) FROM {table}")
            count = cursor.fetchone()[0]
            log.info("%-18s — %d rows in MySQL", table, count)

        cursor.close()
        conn.close()
        print("\nAll data loaded. Open sql/views.sql in MySQL Workbench and execute it.")

    except Error as exc:
        log.error("MySQL error: %s", exc)
        raise


if __name__ == "__main__":
    main()
