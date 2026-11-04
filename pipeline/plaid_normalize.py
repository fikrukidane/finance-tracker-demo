"""
Task 2 — Normalize and clean raw transaction data.
Loads data/transactions_raw.json and saves data/transactions_clean.csv.
"""

import json
import sys
from pathlib import Path

import pandas as pd

DATA_DIR = Path(__file__).parent.parent / "data"
RAW_PATH = DATA_DIR / "transactions_raw.json"
CLEAN_PATH = DATA_DIR / "transactions_clean.csv"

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

# Categories that fall through to "Other" when no merchant match
_GENERIC_CATEGORIES = {"General Services", "General Merchandise"}
# Known retailers: keep Plaid category, do NOT remap to "Other"
KNOWN_RETAILERS = [
    "walmart", "target", "costco", "sams club",
    "kroger", "whole foods", "cvs", "walgreens",
    "home depot", "lowes", "best buy", "dollar",
    "aldi", "publix", "safeway", "trader joe",
    "7-eleven", "circle k",
]



def apply_merchant_overrides(display_name: str, category: str) -> str:
    """
    Check display_name (case-insensitive) against MERCHANT_CATEGORY_OVERRIDES.
    If matched, return the override category.
    If not matched and category is a generic catch-all, return "Other".
    Otherwise return the original category.
    """
    name_lower = (display_name or "").lower()
    for pattern, override_cat in MERCHANT_CATEGORY_OVERRIDES.items():
        if pattern in name_lower:
            return override_cat
    if category in _GENERIC_CATEGORIES:
        if not any(r in name_lower for r in KNOWN_RETAILERS):
            return "Other"
    return category


def main():
    if not RAW_PATH.exists():
        print(f"ERROR: {RAW_PATH} not found. Run plaid_fetch.py first.")
        sys.exit(1)

    with open(RAW_PATH) as f:
        raw = json.load(f)

    transactions = raw.get("latest_transactions", raw.get("transactions", []))

    if not transactions:
        print("ERROR: No transactions found in raw data.")
        sys.exit(1)

    df = pd.DataFrame(transactions)

    # --- Clean ---
    # Drop pending transactions
    if "pending" in df.columns:
        df = df[df["pending"] != True]

    # Keep only spending (positive amounts)
    if "amount" in df.columns:
        df = df[df["amount"] > 0]

    # Fill missing merchant_name with name
    if "merchant_name" not in df.columns:
        df["merchant_name"] = None
    df["merchant_name"] = df["merchant_name"].fillna(df.get("name", ""))

    # Fill missing/empty category with "Uncategorized"
    # Prefer personal_finance_category.primary (new Plaid API), then
    # fall back to the legacy category list, then "Uncategorized".
    def extract_category(row):
        pfc = row.get("personal_finance_category") if isinstance(row, dict) else None
        if pfc and isinstance(pfc, dict) and pfc.get("primary"):
            return pfc["primary"].replace("_", " ").title()
        cat = row.get("category") if isinstance(row, dict) else row
        if isinstance(cat, list) and len(cat) > 0:
            return cat[0]
        if isinstance(cat, str) and cat.strip():
            return cat.strip()
        return "Uncategorized"

    # When the DataFrame was built from a list-of-dicts each row is a scalar;
    # re-apply against the original transaction dicts if available.
    if "personal_finance_category" in df.columns:
        df["category"] = df.apply(
            lambda row: extract_category(row.to_dict()), axis=1
        )
    elif "category" in df.columns:
        df["category"] = df["category"].apply(
            lambda c: extract_category({"category": c})
        )
    else:
        df["category"] = "Uncategorized"

    # --- Add derived columns ---
    df["date"] = pd.to_datetime(df["date"])
    df["week_start"] = df["date"].dt.to_period("W").dt.start_time

    # display_name: merchant_name if non-empty, else name
    name_col = df["name"] if "name" in df.columns else df["merchant_name"]
    df["display_name"] = df.apply(
        lambda row: row["merchant_name"]
        if isinstance(row["merchant_name"], str) and row["merchant_name"].strip()
        else row.get("name", row["merchant_name"]),
        axis=1,
    )

    # --- Apply merchant category overrides ---
    df["category"] = df.apply(
        lambda row: apply_merchant_overrides(
            str(row.get("display_name", "") or ""),
            str(row.get("category", "") or ""),
        ),
        axis=1,
    )

    # Save
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    df.to_csv(CLEAN_PATH, index=False)

    dates = df["date"]
    print(f"Cleaned transactions: {len(df)} rows")
    print(f"Date range: {dates.min().date()} → {dates.max().date()}")
    print(f"Categories found: {sorted(df['category'].unique().tolist())}")

    return df


if __name__ == "__main__":
    main()
