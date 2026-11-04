"""
Task 1 — Fetch transactions from the local Flask backend.
Calls GET http://localhost:8000/api/transactions and saves raw JSON to data/.
Date window comes from pipeline.config — never computed here.
"""

import json
import sys
from pathlib import Path

import requests

from pipeline.config import get_window_iso

BACKEND_URL = "http://localhost:8000"
DATA_DIR = Path(__file__).parent.parent / "data"


def main():
    DATA_DIR.mkdir(parents=True, exist_ok=True)

    start_date_str, end_date_str = get_window_iso()

    url = f"{BACKEND_URL}/api/transactions"
    params = {"start_date": start_date_str, "end_date": end_date_str}

    try:
        resp = requests.get(url, params=params, timeout=15)
    except requests.exceptions.ConnectionError:
        print("ERROR: Flask backend is not running on port 8000. Start it first.")
        sys.exit(1)

    if resp.status_code != 200:
        print(f"ERROR: Backend returned status {resp.status_code}")
        print(resp.text)
        sys.exit(1)

    raw = resp.json()

    # Save the full raw response
    raw_path = DATA_DIR / "transactions_raw.json"
    with open(raw_path, "w") as f:
        json.dump(raw, f, indent=2)

    # Locate the transactions list
    transactions = raw.get("latest_transactions", raw.get("transactions", []))

    if not transactions:
        print(f"WARNING: No transactions found in window {start_date_str} → {end_date_str}")
        return []

    print(f"Fetched {len(transactions)} transactions: {start_date_str} → {end_date_str}")
    return transactions


if __name__ == "__main__":
    main()
