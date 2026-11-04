"""
Step 9 — Generate quarterly_summary.json

Reads transactions_history.csv, groups spending by calendar quarter, and writes
a precomputed quarterly summary for financial trend queries.

Only includes data from December 1, 2025 onward.
Excludes Transfer Out, Transfer In, and Income from spend totals.
"""

import json
from datetime import date
from pathlib import Path

import pandas as pd

DATA_DIR = Path(__file__).parent.parent / "data"

HISTORY_CSV = DATA_DIR / "transactions_history.csv"
OUTPUT_FILE = DATA_DIR / "quarterly_summary.json"

EXCLUDE_CATEGORIES = {"Transfer Out", "Transfer In", "Income"}
HISTORY_START = date(2025, 12, 1)


def _quarter_label(period: pd.Period) -> str:
    return f"{period.year}-Q{period.quarter}"


def _empty_result() -> dict:
    return {"quarters": [], "summary": {"highest_spend_quarter": None, "lowest_spend_quarter": None}}


def main() -> None:
    if not HISTORY_CSV.exists():
        print("⚠️  quarterly_summary: transactions_history.csv not found — skipping.")
        DATA_DIR.mkdir(parents=True, exist_ok=True)
        OUTPUT_FILE.write_text(json.dumps(_empty_result(), indent=2))
        return

    df = pd.read_csv(HISTORY_CSV)

    for required_col in ("date", "amount", "category", "display_name"):
        if required_col not in df.columns:
            print(f"⚠️  quarterly_summary: missing column '{required_col}' — skipping.")
            OUTPUT_FILE.write_text(json.dumps(_empty_result(), indent=2))
            return

    df["date"] = pd.to_datetime(df["date"], errors="coerce")
    df = df.dropna(subset=["date"])
    df = df[df["date"].dt.date >= HISTORY_START]
    df = df[~df["category"].isin(EXCLUDE_CATEGORIES)]
    df = df[df["amount"] > 0]

    if df.empty:
        print("⚠️  quarterly_summary: no spending data found after Dec 1, 2025.")
        OUTPUT_FILE.write_text(json.dumps(_empty_result(), indent=2))
        return

    df["quarter_period"] = df["date"].dt.to_period("Q")
    df["quarter"] = df["quarter_period"].apply(_quarter_label)

    quarters = []
    for quarter_str, group in df.groupby("quarter"):
        total_spend = round(group["amount"].sum(), 2)
        # Approximate weeks in a quarter: 13
        avg_weekly = round(total_spend / 13, 2)

        cat_totals = group.groupby("category")["amount"].sum()
        top_category = cat_totals.idxmax() if not cat_totals.empty else ""

        merchant_totals = group.groupby("display_name")["amount"].sum()
        top_merchant = merchant_totals.idxmax() if not merchant_totals.empty else ""

        quarters.append({
            "quarter": quarter_str,
            "total_spend": total_spend,
            "avg_weekly": avg_weekly,
            "top_category": top_category,
            "top_merchant": top_merchant,
        })

    quarters.sort(key=lambda q: q["quarter"])

    if quarters:
        highest = max(quarters, key=lambda q: q["total_spend"])
        lowest = min(quarters, key=lambda q: q["total_spend"])
        summary = {
            "highest_spend_quarter": {"quarter": highest["quarter"], "total_spend": highest["total_spend"]},
            "lowest_spend_quarter": {"quarter": lowest["quarter"], "total_spend": lowest["total_spend"]},
        }
    else:
        summary = {"highest_spend_quarter": None, "lowest_spend_quarter": None}

    result = {"quarters": quarters, "summary": summary}
    OUTPUT_FILE.write_text(json.dumps(result, indent=2))
    print(f"✅ Step 9 — quarterly_summary.json generated ({len(quarters)} quarters)")


if __name__ == "__main__":
    main()
