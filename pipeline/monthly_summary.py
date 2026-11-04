"""
Step 8 — Generate monthly_summary.json

Reads transactions_history.csv, groups spending by calendar month, and writes
a precomputed monthly summary for historical finance queries.

Only includes data from December 1, 2025 onward.
Excludes Transfer Out, Transfer In, and Income from spend totals.
"""

import calendar
import json
from datetime import date
from pathlib import Path

import pandas as pd

DATA_DIR = Path(__file__).parent.parent / "data"

HISTORY_CSV = DATA_DIR / "transactions_history.csv"
OUTPUT_FILE = DATA_DIR / "monthly_summary.json"

EXCLUDE_CATEGORIES = {"Transfer Out", "Transfer In", "Income"}
HISTORY_START = date(2025, 12, 1)


def _empty_result() -> dict:
    return {"months": [], "summary": {"highest_spend_month": None, "lowest_spend_month": None}}


def main() -> None:
    if not HISTORY_CSV.exists():
        print("⚠️  monthly_summary: transactions_history.csv not found — skipping.")
        DATA_DIR.mkdir(parents=True, exist_ok=True)
        OUTPUT_FILE.write_text(json.dumps(_empty_result(), indent=2))
        return

    df = pd.read_csv(HISTORY_CSV)

    for required_col in ("date", "amount", "category", "display_name"):
        if required_col not in df.columns:
            print(f"⚠️  monthly_summary: missing column '{required_col}' — skipping.")
            OUTPUT_FILE.write_text(json.dumps(_empty_result(), indent=2))
            return

    df["date"] = pd.to_datetime(df["date"], errors="coerce")
    df = df.dropna(subset=["date"])
    df = df[df["date"].dt.date >= HISTORY_START]
    df = df[~df["category"].isin(EXCLUDE_CATEGORIES)]
    df = df[df["amount"] > 0]

    if df.empty:
        print("⚠️  monthly_summary: no spending data found after Dec 1, 2025.")
        OUTPUT_FILE.write_text(json.dumps(_empty_result(), indent=2))
        return

    df["month"] = df["date"].dt.to_period("M").astype(str)

    months = []
    for month_str, group in df.groupby("month"):
        year, mon = int(month_str[:4]), int(month_str[5:7])
        days_in_month = calendar.monthrange(year, mon)[1]

        total_spend = round(group["amount"].sum(), 2)
        avg_daily = round(total_spend / days_in_month, 2)

        cat_totals = group.groupby("category")["amount"].sum()
        top_category = cat_totals.idxmax() if not cat_totals.empty else ""

        merchant_totals = group.groupby("display_name")["amount"].sum()
        top_merchant = merchant_totals.idxmax() if not merchant_totals.empty else ""

        months.append({
            "month": month_str,
            "total_spend": total_spend,
            "avg_daily": avg_daily,
            "top_category": top_category,
            "top_merchant": top_merchant,
        })

    months.sort(key=lambda m: m["month"])

    if months:
        highest = max(months, key=lambda m: m["total_spend"])
        lowest = min(months, key=lambda m: m["total_spend"])
        summary = {
            "highest_spend_month": {"month": highest["month"], "total_spend": highest["total_spend"]},
            "lowest_spend_month": {"month": lowest["month"], "total_spend": lowest["total_spend"]},
        }
    else:
        summary = {"highest_spend_month": None, "lowest_spend_month": None}

    result = {"months": months, "summary": summary}
    OUTPUT_FILE.write_text(json.dumps(result, indent=2))
    print(f"✅ Step 8 — monthly_summary.json generated ({len(months)} months)")


if __name__ == "__main__":
    main()
