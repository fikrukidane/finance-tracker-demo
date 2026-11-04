# FYK Finance Tracker
> AI-powered local personal finance intelligence system —
> Plaid + Python + Telegram + Ollama

Your bank data never leaves your machine.

---

## What it does

Connects to real bank accounts via Plaid, runs a weekly
Python analysis pipeline, and delivers an automated
report to a dedicated Telegram bot — with AI-powered
Q&A about your spending.

- Weekly spending summary with charts
- Category breakdown and merchant analysis
- Week-over-week and month-over-month trends
- Anomaly detection and smart alerts
- Natural language Q&A via local Ollama model
- 100% local — zero financial data in the cloud

---

## Architecture

### Routing
![Routing Architecture](docs/arch_toplevel.png)

### Pipeline
![Pipeline Architecture](docs/arch_pipeline.png)

---

## Tech stack

| Component | Technology |
|-----------|-----------|
| Bank data | Plaid API |
| Pipeline | Python 3.9+ · pandas · matplotlib |
| Scheduling | Windows Task Scheduler / cron |
| Delivery | Telegram Bot API |
| AI Q&A | Ollama (local LLM) |
| Orchestration | OpenClaw |
| Container | Docker + WSL2 |

---

## Pipeline scripts

| Script | Purpose |
|--------|---------|
| `config.py` | Date window — Sat to Sat |
| `plaid_fetch.py` | Fetch transactions from Plaid |
| `plaid_normalize.py` | Clean, categorize, remap merchants |
| `analysis.py` | Weekly totals, categories, WoW |
| `generate_chart.py` | Bar chart and daily line chart |
| `generate_insights.py` | Telegram report with insights |
| `run_report.py` | Orchestrates all pipeline steps |
| `fetch_history.py` | Historical fetch |
| `weekly_history.py` | Weekly history summary |
| `monthly_summary.py` | Monthly spending summary |
| `quarterly_summary.py` | Quarterly summary |
| `yearly_summary.py` | Year-over-year summary |
| `alerts_summary.py` | Anomaly and alert detection |

---

## What you receive every Saturday at 6 PM

Text report delivered to Telegram:
```
Mar 14 - Mar 21, 2026

$387.42 spent · $55.35/day avg
vs last week: -$43.18 (-10%) ⬇️

Dining & Restaurants   $142.80 (37%)
Credit Card Payment    $98.50  (25%)
Subscriptions          $67.20  (17%)
General Merchandise    $48.93  (13%)
Food & Drink           $30.00   (8%)

Insights
- Dining spend up 22% vs last week
- Largest transaction: Best Buy $89.99
- At this rate: ~$1,550/month

Next report: Sat, Mar 28
```

Plus two charts delivered automatically.

---

## Natural language Q&A

Ask your bot anything about your spending:
```
You: "How was my spending this week?"
Bot: "You spent $387.42 this week — $55.35/day
      average. Your biggest category was Dining
      & Restaurants at $142.80 (37% of total
      spend). That's up 22% from last week."

You: "What was my biggest single expense?"
Bot: "Your largest transaction was $89.99 at
      Best Buy on Tuesday — filed under
      Electronics & Software."

You: "Am I spending more than usual on food?"
Bot: "Yes — your food spend this week is $142.80
      vs your 4-week average of $98.50. You're
      running about 45% above your usual pace
      on dining this week."
```

The bot reads from precomputed pipeline outputs —
not raw CSV on every question. Fast and accurate.

---

## Setup

### Prerequisites

- Docker Desktop with WSL2
- Python 3.9+
- Plaid account (Pay As You Go ~$1.50/month)
- Telegram bot token (from @BotFather)
- Ollama running locally

### Environment variables

Copy `.env.example` to `.env` and fill in your values:
```bash
cp .env.example .env
```

Required variables:
```
PLAID_CLIENT_ID=your_client_id
PLAID_SECRET=your_production_secret
PLAID_ENV=production
PLAID_PRODUCTS=transactions
PLAID_COUNTRY_CODES=US
PLAID_REDIRECT_URI=http://localhost:3000/
```

### Run the pipeline
```bash
python pipeline/run_report.py
```

---

## Privacy

- All transaction data stored locally as JSON and CSV
- Plaid access token never leaves your environment
- AI model runs on local hardware via Ollama
- No cloud storage, no third-party data sharing

---

## Cost

| Item | Monthly cost |
|------|-------------|
| Plaid (2 accounts, weekly runs) | ~$1.08 |
| Telegram | Free |
| Ollama (local) | Free |
| **Total** | **~$1.08/month** |

---

## License

Private project — all rights reserved.

*Built in Dallas, TX — 2026*
