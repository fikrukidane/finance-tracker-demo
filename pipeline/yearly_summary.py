"""
Step 10 — Generate yearly_summary.json

Reads transactions_history.csv, groups spending by calendar year, and writes
a precomputed yearly summary for high-level trend queries.

Only includes data from December 1, 2025 onward.
Excludes Transfer Out, Transfer In, and Income from spend totals.
"""

import json
from datetime import date
from pathlib import Path

import pandas as pd

DATA_DIR = Path(__file__).parent.parent / "data"

HISTORY_CSV = DATA_DIR / "transactions_history.csv"
OUTPUT_FILE = DATA_DIR / "yearly_summary.json"

EXCLUDE_CATEGORIES = {"Transfer Out", "Transfer In", "Income"}
HISTORY_START = date(2025, 12, 1)


def _empty_result() -> dict:
    return {"years": []}


def main() -> None:
    if not HISTORY_CSV.exists():
        print("⚠️  yearly_summary: transactions_history.csv not found — skipping.")
        DATA_DIR.mkdir(parents=True, exist_ok=True)
        OUTPUT_FILE.write_text(json.dumps(_empty_result(), indent=2))
        return

    df = pd.read_csv(HISTORY_CSV)

    for required_col in ("date", "amount", "category", "display_name"):
        if required_col not in df.columns:
            print(f"⚠️  yearly_summary: missing column '{required_col}' — skipping.")
            OUTPUT_FILE.write_text(json.dumps(_empty_result(), indent=2))
            return

    df["date"] = pd.to_datetime(df["date"], errors="coerce")
    df = df.dropna(subset=["date"])
    df = df[df["date"].dt.date >= HISTORY_START]
    df = df[~df["category"].isin(EXCLUDE_CATEGORIES)]
    df = df[df["amount"] > 0]

    if df.empty:
        print("⚠️  yearly_summary: no spending data found after Dec 1, 2025.")
        OUTPUT_FILE.write_text(json.dumps(_empty_result(), indent=2))
        return

    df["year"] = df["date"].dt.year.astype(str)

    years = []
    for year_str, group in df.groupby("year"):
        total_spend = round(group["amount"].sum(), 2)
        # Count distinct months present in the data for this year
        months_present = group["date"].dt.to_period("M").nunique()
        avg_monthly = round(total_spend / max(months_present, 1), 2)

        cat_totals = group.groupby("category")["amount"].sum()
        top_category = cat_totals.idxmax() if not cat_totals.empty else ""

        merchant_totals = group.groupby("display_name")["amount"].sum()
        top_merchant = merchant_totals.idxmax() if not merchant_totals.empty else ""

        years.append({
            "year": year_str,
            "total_spend": total_spend,
            "avg_monthly": avg_monthly,
            "months_of_data": months_present,
            "top_category": top_category,
            "top_merchant": top_merchant,
        })

    years.sort(key=lambda y: y["year"])

    result = {"years": years}
    OUTPUT_FILE.write_text(json.dumps(result, indent=2))
    print(f"✅ Step 10 — yearly_summary.json generated ({len(years)} years)")


if __name__ == "__main__":
    main()
