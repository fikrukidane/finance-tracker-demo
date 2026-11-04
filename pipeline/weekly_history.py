"""
Step 7 — Generate weekly_history_summary.json

Reads transactions_history.csv, groups spending by calendar week (Monday start),
and writes a precomputed weekly summary for historical finance queries.

Only includes data from December 1, 2025 onward.
Excludes Transfer Out, Transfer In, and Income from spend totals.
"""

import json
from datetime import date, datetime, timezone
from pathlib import Path

import pandas as pd

DATA_DIR = Path(__file__).parent.parent / "data"

HISTORY_CSV = DATA_DIR / "transactions_history.csv"
OUTPUT_FILE = DATA_DIR / "weekly_history_summary.json"

# Exclude these from spend totals — they are money movements, not spending
EXCLUDE_CATEGORIES = {"Transfer Out", "Transfer In", "Income"}

# Only include data from this date forward
HISTORY_START = date(2025, 12, 1)


def _empty_result() -> dict:
    return {"weeks": [], "summary": {"highest_spend_week": None, "lowest_spend_week": None}}


def main() -> None:
    if not HISTORY_CSV.exists():
        print("⚠️  weekly_history: transactions_history.csv not found — skipping.")
        DATA_DIR.mkdir(parents=True, exist_ok=True)
        OUTPUT_FILE.write_text(json.dumps(_empty_result(), indent=2))
        return

    df = pd.read_csv(HISTORY_CSV)

    # Require at minimum: date, amount, category, display_name
    for required_col in ("date", "amount", "category", "display_name"):
        if required_col not in df.columns:
            print(f"⚠️  weekly_history: missing column '{required_col}' — skipping.")
            OUTPUT_FILE.write_text(json.dumps(_empty_result(), indent=2))
            return

    df["date"] = pd.to_datetime(df["date"], errors="coerce")
    df = df.dropna(subset=["date"])

    # Filter to history window
    df = df[df["date"].dt.date >= HISTORY_START]

    # Exclude non-spending categories
    df = df[~df["category"].isin(EXCLUDE_CATEGORIES)]

    # Only positive amounts = money out
    df = df[df["amount"] > 0]

    if df.empty:
        print("⚠️  weekly_history: no spending data found after Dec 1, 2025.")
        OUTPUT_FILE.write_text(json.dumps(_empty_result(), indent=2))
        return

    # Assign week_start (Monday of that week)
    df["week_start"] = df["date"] - pd.to_timedelta(df["date"].dt.dayofweek, unit="D")
    df["week_start"] = df["week_start"].dt.date
    df["week_end"] = (pd.to_datetime(df["week_start"]) + pd.Timedelta(days=6)).dt.date

    weeks = []
    for (week_start, week_end), group in df.groupby(["week_start", "week_end"]):
        total_spend = round(group["amount"].sum(), 2)
        avg_daily = round(total_spend / 7, 2)

        # Top category by total spend
        cat_totals = group.groupby("category")["amount"].sum()
        top_category = cat_totals.idxmax() if not cat_totals.empty else ""

        # Top merchant by total spend
        merchant_totals = group.groupby("display_name")["amount"].sum()
        top_merchant = merchant_totals.idxmax() if not merchant_totals.empty else ""

        weeks.append({
            "week_start": str(week_start),
            "week_end": str(week_end),
            "total_spend": total_spend,
            "avg_daily": avg_daily,
            "top_category": top_category,
            "top_merchant": top_merchant,
        })

    # Sort chronologically
    weeks.sort(key=lambda w: w["week_start"])

    # Summary: highest and lowest spend weeks
    if weeks:
        highest = max(weeks, key=lambda w: w["total_spend"])
        lowest = min(weeks, key=lambda w: w["total_spend"])
        summary = {
            "highest_spend_week": {
                "week_start": highest["week_start"],
                "week_end": highest["week_end"],
                "total_spend": highest["total_spend"],
            },
            "lowest_spend_week": {
                "week_start": lowest["week_start"],
                "week_end": lowest["week_end"],
                "total_spend": lowest["total_spend"],
            },
        }
    else:
        summary = {"highest_spend_week": None, "lowest_spend_week": None}

    result = {"weeks": weeks, "summary": summary}
    OUTPUT_FILE.write_text(json.dumps(result, indent=2))
    print(f"✅ Step 7 — weekly_history_summary.json generated ({len(weeks)} weeks)")


if __name__ == "__main__":
    main()
