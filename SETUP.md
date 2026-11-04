# Plaid System V2.0.0 — Setup Guide

## What this repo does

Fetches Plaid transaction data, runs analysis, and produces output files in `data/`.
That is the full scope of this repo.

## What this repo does NOT do

Send messages, notifications, or charts to Telegram.
Messaging is handled entirely by OpenClaw, which reads the output files from `data/`
after the pipeline completes.

## Prerequisites

- Flask backend running: `cd python && python server.py`
- React frontend (optional for pipeline): `cd frontend && npm start`
- Plaid Sandbox linked (access token already stored in Flask session)

## New dependencies to install

```bash
pip install pandas matplotlib requests python-dotenv
```

## .env variables required (this repo only)

```
PLAID_CLIENT_ID      ← already set
PLAID_SECRET         ← already set
PLAID_ENV            ← already set (sandbox)
PLAID_PRODUCTS       ← already set
PLAID_COUNTRY_CODES  ← already set
PLAID_REDIRECT_URI   ← already set
```

**DO NOT** add `TELEGRAM_BOT_TOKEN` or `TELEGRAM_CHAT_ID` here.
Those are OpenClaw's concern, not this repo's.

## Run manually

```bash
cd python
python pipeline/run_report.py
```

## Run tests

```bash
cd python
python pipeline/test_pipeline.py
```

## Register with OpenClaw

1. Edit `openclaw_job.json` — confirm `working_directory` path is correct
2. Ensure Flask backend starts before the cron fires
3. Register the job in OpenClaw using `openclaw_job.json`

## Output files produced (OpenClaw reads these)

| File | Description |
|---|---|
| `data/report_message.txt` | Text report (Markdown) — OpenClaw sends this |
| `data/chart_categories.png` | Category breakdown chart — OpenClaw sends this |
| `data/chart_daily.png` | Daily spending chart — OpenClaw sends this |
| `data/analysis_results.json` | Raw numbers (optional use) |
| `data/transactions_clean.csv` | Cleaned transaction data |
| `data/transactions_prev_week.csv` | Archived for WoW comparison |
| `data/run_log.txt` | Successful run timestamps |
| `data/error_log.txt` | Failure details |

## Pipeline script overview

| Script | Purpose |
|---|---|
| `pipeline/plaid_fetch.py` | Fetch raw transactions from Flask backend |
| `pipeline/plaid_normalize.py` | Clean and normalize transaction data |
| `pipeline/analysis.py` | Compute spend metrics and WoW comparison |
| `pipeline/generate_chart.py` | Generate category + daily PNG charts |
| `pipeline/generate_insights.py` | Build Telegram-ready report message |
| `pipeline/send_telegram.py` | Send message and charts to Telegram |
| `pipeline/run_report.py` | Orchestrate all steps end-to-end |
| `pipeline/test_pipeline.py` | 9-check test suite |
