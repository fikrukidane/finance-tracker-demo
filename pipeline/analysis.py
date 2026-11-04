"""
Task 3 — Analysis engine.
Loads data/transactions_clean.csv and computes spend metrics, then saves
data/analysis_results.json.
Date window comes from pipeline.config — never computed here.
"""

import json
import sys
from datetime import date, datetime
from pathlib import Path

import pandas as pd

from pipeline.config import get_window_iso, get_window_label

DATA_DIR = Path(__file__).parent.parent / "data"
CLEAN_PATH = DATA_DIR / "transactions_clean.csv"
PREV_WEEK_PATH = DATA_DIR / "transactions_prev_week.csv"
RESULTS_PATH = DATA_DIR / "analysis_results.json"


def main():
    if not CLEAN_PATH.exists():
        print(f"ERROR: {CLEAN_PATH} not found. Run plaid_normalize.py first.")
        sys.exit(1)

    start_str, end_str = get_window_iso()
    label = get_window_label()

    df = pd.read_csv(CLEAN_PATH, parse_dates=["date", "week_start"])

    # Strict date filter to config window
    df["date"] = pd.to_datetime(df["date"]).dt.date
    df = df[
        (df["date"] >= date.fromisoformat(start_str))
        & (df["date"] <= date.fromisoformat(end_str))
    ]

    if df.empty:
        print(f"⚠️  No transactions found in window {start_str} → {end_str}")
        empty = {
            "window_start": start_str,
            "window_end": end_str,
            "window_label": label,
            "total_spend": 0,
            "by_category": {},
            "top_merchants": [],
            "daily_breakdown": {},
            "wow_change": None,
            "days_in_window": 7,
            "daily_average": 0.0,
            "transaction_count": 0,
            "generated_at": datetime.utcnow().isoformat(),
        }
        DATA_DIR.mkdir(parents=True, exist_ok=True)
        with open(RESULTS_PATH, "w") as f:
            json.dump(empty, f, indent=2)
        return empty

    # --- 1. Total spend ---
    total_spend = round(float(df["amount"].sum()), 2)

    # --- 2. Spending by category ---
    by_category = (
        df.groupby("category")["amount"]
        .sum()
        .round(2)
        .sort_values(ascending=False)
        .to_dict()
    )
    # Ensure values are plain Python floats
    by_category = {k: float(v) for k, v in by_category.items()}

    # --- 3. Top 5 merchants ---
    merchant_group = df.groupby("display_name")["amount"].agg(["sum", "count"])
    merchant_group.columns = ["total_amount", "transaction_count"]
    merchant_group = merchant_group.sort_values("total_amount", ascending=False).head(5)
    top_merchants = [
        {
            "name": name,
            "total_amount": round(float(row["total_amount"]), 2),
            "transaction_count": int(row["transaction_count"]),
        }
        for name, row in merchant_group.iterrows()
    ]

    # --- 4. Daily breakdown ---
    daily = (
        df.groupby(df["date"])["amount"]
        .sum()
        .round(2)
        .sort_index()
    )
    daily_breakdown = {str(k): float(v) for k, v in daily.items()}

    # --- 5. WoW change ---
    wow_change = None
    if PREV_WEEK_PATH.exists():
        prev_df = pd.read_csv(PREV_WEEK_PATH, parse_dates=["date", "week_start"])
        prev_total = float(prev_df["amount"].sum())

        prev_by_cat = (
            prev_df.groupby("category")["amount"].sum().round(2).to_dict()
        )
        categories_up = []
        for cat, cur_amt in by_category.items():
            prev_amt = prev_by_cat.get(cat, 0)
            if prev_amt > 0 and ((cur_amt - prev_amt) / prev_amt) * 100 > 20:
                categories_up.append(cat)
            elif prev_amt == 0 and cur_amt > 0:
                categories_up.append(cat)

        wow_change = {
            "absolute": round(total_spend - prev_total, 2),
            "percent": round(((total_spend - prev_total) / prev_total) * 100, 2)
            if prev_total != 0
            else None,
            "categories_up": categories_up,
        }

    daily_average = round(total_spend / 7, 2)

    results = {
        "window_start": start_str,
        "window_end": end_str,
        "window_label": label,
        "days_in_window": 7,
        "total_spend": total_spend,
        "daily_average": daily_average,
        "by_category": by_category,
        "top_merchants": top_merchants,
        "daily_breakdown": daily_breakdown,
        "wow_change": wow_change,
        "transaction_count": len(df),
        "generated_at": datetime.utcnow().isoformat(),
    }

    DATA_DIR.mkdir(parents=True, exist_ok=True)
    with open(RESULTS_PATH, "w") as f:
        json.dump(results, f, indent=2)

    top_cat = next(iter(by_category), "N/A")
    top_cat_amt = by_category.get(top_cat, 0)
    wow_str = "First run — no prior week data"
    if wow_change and wow_change.get("percent") is not None:
        sign = "+" if wow_change["percent"] >= 0 else ""
        wow_str = f"{sign}{wow_change['percent']:.1f}%"

    print(f"Total: ${total_spend:,.2f}")
    print(f"Top category: {top_cat} (${top_cat_amt:,.2f})")
    print(f"WoW: {wow_str}")

    return results


if __name__ == "__main__":
    main()
