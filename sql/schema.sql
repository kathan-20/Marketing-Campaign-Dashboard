-- ============================================================
-- Marketing Dashboard — Database Schema
-- Run this file once if you prefer pure SQL over the Python loader.
-- ============================================================

CREATE DATABASE IF NOT EXISTS marketing_dashboard
    CHARACTER SET utf8mb4
    COLLATE utf8mb4_unicode_ci;

USE marketing_dashboard;

-- ── campaigns ────────────────────────────────────────────────
-- One row per marketing campaign. Channel and objective drive
-- how we segment ROI and funnel analysis in the views below.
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
) ENGINE=InnoDB COMMENT='Marketing campaign master list';

-- ── daily_metrics ────────────────────────────────────────────
-- One row per (campaign × day). Stores the full funnel from
-- impressions down to conversions + revenue for that day.
-- UNIQUE on (campaign_id, date) prevents double-loads.
CREATE TABLE IF NOT EXISTS daily_metrics (
    metric_id     INT          NOT NULL AUTO_INCREMENT,
    campaign_id   INT          NOT NULL,
    date          DATE         NOT NULL,
    impressions   INT          DEFAULT 0,
    clicks        INT          DEFAULT 0,
    spend         DECIMAL(10,2) DEFAULT 0.00,   -- positive only; refunds are in audit table
    leads         INT          DEFAULT 0,        -- top-of-funnel form fills
    mqls          INT          DEFAULT 0,        -- Marketing Qualified Leads
    sqls          INT          DEFAULT 0,        -- Sales Qualified Leads
    opportunities INT          DEFAULT 0,        -- formal sales opportunities opened
    conversions   INT          DEFAULT 0,        -- closed-won deals / purchases
    revenue       DECIMAL(10,2) DEFAULT 0.00,
    PRIMARY KEY (metric_id),
    UNIQUE  KEY uq_campaign_date (campaign_id, date),
    FOREIGN KEY (campaign_id) REFERENCES campaigns(campaign_id)
        ON DELETE RESTRICT ON UPDATE CASCADE,
    INDEX idx_date        (date),
    INDEX idx_channel     (campaign_id)
) ENGINE=InnoDB COMMENT='Daily funnel metrics per campaign';
