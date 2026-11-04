"""
Standalone historical fetch — NOT part of the weekly pipeline.

Fetches ALL transactions from 2025-12-01 to today using the Plaid SDK
directly (bypassing Flask). Handles full pagination.

Outputs:
  data/transactions_history.csv   — full cleaned transaction history
  data/history_summary.json       — totals by category, month, top merchants
"""

import json
import sys
import time
from collections import defaultdict
from datetime import date, datetime
from pathlib import Path

import pandas as pd
import plaid
from dotenv import load_dotenv
import os
from plaid.api import plaid_api
from plaid.model.country_code import CountryCode
from plaid.model.products import Products
from plaid.model.transactions_get_request import TransactionsGetRequest
from plaid.model.transactions_get_request_options import TransactionsGetRequestOptions

load_dotenv()

DATA_DIR = Path(__file__).parent.parent / "data"
STATE_FILE = DATA_DIR / "state.json"
HISTORY_CSV = DATA_DIR / "transactions_history.csv"
SUMMARY_JSON = DATA_DIR / "history_summary.json"

HISTORY_START = date(2025, 12, 1)

MERCHANT_CATEGORY_OVERRIDES = {
    # AI / Tech subscriptions
    "openai":          "Subscriptions",
    "chatgpt":         "Subscriptions",
    "github":          "Subscriptions",
    "copilot":         "Subscriptions",
    "microsoft":       "Subscriptions",
    "adobe":           "Subscriptions",
    "dropbox":         "Subscriptions",
    "google":          "Subscriptions",
    # Entertainment subscriptions
    "netflix":         "Subscriptions",
    "spotify":         "Subscriptions",
    # Apple services (NOT Apple Card - stays as Loan Payments)
    "apple.com/bill":  "Subscriptions",
    "apple music":     "Subscriptions",
    "apple tv":        "Subscriptions",
    "apple arcade":    "Subscriptions",
    "apple one":       "Subscriptions",
    "amazon prime":    "Subscriptions",
    "hulu":            "Subscriptions",
    "disney":          "Subscriptions",
    "youtube":         "Subscriptions",
    "paramount":       "Subscriptions",
    "peacock":         "Subscriptions",
    "icloud":          "Subscriptions",
    # Hosting / Dev tools
    "hostinger":       "Subscriptions",
    # Personal care
    "car wash":        "Personal Care",
    "carwash":         "Personal Care",
}

_GENERIC_CATEGORIES = {"General Services", "General Merchandise"}
# Known retailers: keep Plaid category, do NOT remap to "Other"
KNOWN_RETAILERS = [
    "walmart", "target", "costco", "sams club",
    "kroger", "whole foods", "cvs", "walgreens",
    "home depot", "lowes", "best buy", "dollar",
    "aldi", "publix", "safeway", "trader joe",
    "7-eleven", "circle k",
]



def _plaid_client() -> plaid_api.PlaidApi:
    hosts = {
        "sandbox":    plaid.Environment.Sandbox,
        "production": plaid.Environment.Production,
    }
    cfg = plaid.Configuration(
        host=hosts.get(os.getenv("PLAID_ENV", "sandbox"), plaid.Environment.Sandbox),
        api_key={
            "clientId": os.getenv("PLAID_CLIENT_ID", ""),
            "secret":   os.getenv("PLAID_SECRET", ""),
        },
    )
    return plaid_api.PlaidApi(plaid.ApiClient(cfg))


def _load_access_token() -> str:
    if not STATE_FILE.exists():
        print("ERROR: data/state.json not found. Complete Plaid Link first.")
        sys.exit(1)
    state = json.loads(STATE_FILE.read_text())
    token = state.get("access_token", "")
    if not token:
        print("ERROR: access_token missing from data/state.json.")
        sys.exit(1)
    return token


def _extract_category(txn: dict) -> str:
    pfc = txn.get("personal_finance_category")
    if pfc and isinstance(pfc, dict) and pfc.get("primary"):
        return pfc["primary"].replace("_", " ").title()
    cat = txn.get("category")
    if isinstance(cat, list) and cat:
        return cat[0]
    if isinstance(cat, str) and cat.strip():
        return cat.strip()
    return "Uncategorized"


def _apply_merchant_overrides(display_name: str, category: str) -> str:
    name_lower = (display_name or "").lower()
    for pattern, override_cat in MERCHANT_CATEGORY_OVERRIDES.items():
        if pattern in name_lower:
            return override_cat
    if category in _GENERIC_CATEGORIES:
        if not any(r in name_lower for r in KNOWN_RETAILERS):
            return "Other"
    return category


def fetch_all_transactions(access_token: str, start: date, end: date) -> list[dict]:
    """Fetch all transactions with full pagination."""
    client = _plaid_client()
    all_txns = []
    offset = 0
    total = None

    while total is None or offset < total:
        opts = TransactionsGetRequestOptions(count=500, offset=offset)
        req = TransactionsGetRequest(
            access_token=access_token,
            start_date=start,
            end_date=end,
            options=opts,
        )
        try:
            resp = client.transactions_get(req)
        except plaid.ApiException as exc:
            body = json.loads(exc.body)
            print(f"ERROR from Plaid API: {body}")
            sys.exit(1)

        batch = resp["transactions"]
        all_txns.extend([t.to_dict() for t in batch])
        total = resp["total_transactions"]
        offset += len(batch)
        print(f"  Fetched {len(all_txns)}/{total} transactions…")

        if not batch:
            break  # safety: avoid infinite loop on empty page
        if offset < total:
            time.sleep(0.25)  # stay well under rate limits

    return all_txns


def normalize(txns: list[dict]) -> pd.DataFrame:
    df = pd.DataFrame(txns)
    if df.empty:
        return df

    # Drop pending
    if "pending" in df.columns:
        df = df[df["pending"] != True]

    # Keep only spending (positive = money leaving account)
    if "amount" in df.columns:
        df = df[df["amount"] > 0]

    if df.empty:
        return df

    # merchant_name fallback
    if "merchant_name" not in df.columns:
        df["merchant_name"] = None
    df["merchant_name"] = df["merchant_name"].fillna(df.get("name", ""))

    # Category
    df["category"] = df.apply(lambda row: _extract_category(row.to_dict()), axis=1)

    # display_name
    df["display_name"] = df.apply(
        lambda row: row["merchant_name"]
        if isinstance(row["merchant_name"], str) and row["merchant_name"].strip()
        else row.get("name", row["merchant_name"]),
        axis=1,
    )

    # Apply overrides
    df["category"] = df.apply(
        lambda row: _apply_merchant_overrides(
            str(row.get("display_name", "") or ""),
            str(row.get("category", "") or ""),
        ),
        axis=1,
    )

    df["date"] = pd.to_datetime(df["date"])
    df["month"] = df["date"].dt.to_period("M").astype(str)

    return df


def build_summary(df: pd.DataFrame) -> dict:
    total_spend = round(float(df["amount"].sum()), 2)

    by_category: dict[str, float] = {
        cat: round(float(amt), 2)
        for cat, amt in df.groupby("category")["amount"].sum().items()
    }

    by_month: dict[str, float] = {
        m: round(float(amt), 2)
        for m, amt in df.groupby("month")["amount"].sum().sort_index().items()
    }

    top_merchants: list[dict] = (
        df.groupby("display_name")["amount"]
        .sum()
        .sort_values(ascending=False)
        .head(10)
        .reset_index()
        .rename(columns={"display_name": "merchant", "amount": "total"})
        .assign(total=lambda x: x["total"].round(2))
        .to_dict(orient="records")
    )

    return {
        "total_transactions": len(df),
        "total_spend": total_spend,
        "start_date": HISTORY_START.isoformat(),
        "end_date": date.today().isoformat(),
        "by_category": by_category,
        "by_month": by_month,
        "top_merchants": top_merchants,
    }


def main():
    DATA_DIR.mkdir(parents=True, exist_ok=True)

    access_token = _load_access_token()
    end = date.today()

    print(f"Fetching transactions: {HISTORY_START} → {end}")
    txns = fetch_all_transactions(access_token, HISTORY_START, end)
    print(f"Total fetched (raw): {len(txns)}")

    df = normalize(txns)
    if df.empty:
        print("WARNING: No non-pending, non-zero transactions found.")
        return

    df.to_csv(HISTORY_CSV, index=False)
    print(f"✅ Saved {len(df)} transactions to {HISTORY_CSV}")

    summary = build_summary(df)
    SUMMARY_JSON.write_text(json.dumps(summary, indent=2))
    print(f"✅ Saved summary to {SUMMARY_JSON}")

    print(f"\nTotal spend: ${summary['total_spend']:.2f}")
    print("By category:")
    for cat, amt in sorted(summary["by_category"].items(), key=lambda x: -x[1]):
        print(f"  {cat}: ${amt:.2f}")
    print("By month:")
    for month, amt in summary["by_month"].items():
        print(f"  {month}: ${amt:.2f}")


if __name__ == "__main__":
    main()
