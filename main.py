"""
Run the full pipeline in one command:
  python main.py

Steps:
  1. Generate synthetic raw data
  2. Clean and validate the data
  3. Load into MySQL

Update DB_CONFIG below with your MySQL credentials before running.
"""

import sys
import os

# Add python/ to path so we can import the modules directly
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "python"))

# ── MySQL credentials — set via environment variables before running ───────
DB_CONFIG = {
    "host":     os.environ.get("DB_HOST", "localhost"),
    "port":     int(os.environ.get("DB_PORT", 3306)),
    "user":     os.environ.get("DB_USER", "root"),
    "password": os.environ.get("DB_PASSWORD", ""),
}

# ── Step 1: Generate raw data ───────────────────────────────────────────────
print("=" * 50)
print("STEP 1 — Generating synthetic raw data")
print("=" * 50)
import generate_synthetic_data
generate_synthetic_data.generate_campaigns_csv()
generate_synthetic_data.generate_daily_metrics_csv()

# ── Step 2: Clean data ──────────────────────────────────────────────────────
print("\n" + "=" * 50)
print("STEP 2 — Cleaning data")
print("=" * 50)
import clean_data
clean_data.clean_campaigns()
clean_data.clean_daily_metrics()

# ── Step 3: Load to MySQL ───────────────────────────────────────────────────
print("\n" + "=" * 50)
print("STEP 3 — Loading into MySQL")
print("=" * 50)

import load_to_mysql

load_to_mysql.main(config=DB_CONFIG)

print("\n" + "=" * 50)
print("Pipeline complete!")
print("Next: open sql/views.sql in MySQL Workbench and execute it.")
print("Then follow powerbi/dashboard_guide.md to build the dashboard.")
print("=" * 50)

