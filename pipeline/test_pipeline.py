"""
Task 10 — Pipeline validation script.
Tests the Python pipeline output files ONLY.
No knowledge of Telegram or messaging — those belong to OpenClaw.
Exits 0 if all checks pass, 1 if any fail.
"""

import csv
import json
import sys
from pathlib import Path

import requests

PROJECT_ROOT = Path(__file__).parent.parent
DATA_DIR = PROJECT_ROOT / "data"

passed = 0
failed = 0


def check(label: str, result: bool, detail: str = "") -> None:
    global passed, failed
    if result:
        passed += 1
        print(f"  ✅ {label}")
    else:
        failed += 1
        msg = f"  ❌ {label}"
        if detail:
            msg += f" — {detail}"
        print(msg)


def main():
    print("=== Pipeline Check Suite ===\n")

    # CHECK 1: Flask backend reachable
    try:
        resp = requests.get("http://localhost:8000/api/transactions", timeout=5)
        ok = resp.status_code == 200
        if ok:
            txns = resp.json().get("latest_transactions", resp.json().get("transactions", []))
            check(f"CHECK 1: Flask backend reachable (status 200, {len(txns)} transactions)", ok)
        else:
            check("CHECK 1: Flask backend reachable", False, f"Got status {resp.status_code}")
    except Exception as exc:
        check("CHECK 1: Flask backend reachable", False, str(exc))

    # CHECK 2: Raw data file valid
    raw_path = DATA_DIR / "transactions_raw.json"
    if raw_path.exists():
        with open(raw_path) as f:
            raw = json.load(f)
        txns = raw.get("latest_transactions", raw.get("transactions", []))
        check("CHECK 2: transactions_raw.json has > 0 transactions", len(txns) > 0,
              f"Found {len(txns)}")
    else:
        check("CHECK 2: transactions_raw.json exists", False, "File not found")

    # CHECK 3: Cleaned CSV valid — no pending, no amount <= 0
    clean_path = DATA_DIR / "transactions_clean.csv"
    if clean_path.exists():
        with open(clean_path) as f:
            rows = list(csv.DictReader(f))
        bad_pending = [r for r in rows if str(r.get("pending", "")).lower() == "true"]
        bad_amount = [r for r in rows if float(r.get("amount", 0)) <= 0]
        ok = len(rows) > 0 and not bad_pending and not bad_amount
        detail = ""
        if bad_pending:
            detail += f"{len(bad_pending)} pending rows; "
        if bad_amount:
            detail += f"{len(bad_amount)} rows with amount<=0"
        check(
            f"CHECK 3: transactions_clean.csv valid ({len(rows)} rows, no pending, no credits)",
            ok, detail.strip()
        )
    else:
        check("CHECK 3: transactions_clean.csv exists", False, "File not found")

    # CHECK 4: Analysis results complete
    results_path = DATA_DIR / "analysis_results.json"
    required_keys = {"total_spend", "by_category", "top_merchants", "daily_breakdown"}
    if results_path.exists():
        with open(results_path) as f:
            results = json.load(f)
        missing = required_keys - set(results.keys())
        check("CHECK 4: analysis_results.json has required keys", not missing,
              f"Missing: {missing}" if missing else "")
    else:
        check("CHECK 4: analysis_results.json exists", False, "File not found")

    # CHECK 5: Charts generated (> 10 KB each)
    for chart_name in ["chart_categories.png", "chart_daily.png"]:
        p = DATA_DIR / chart_name
        size_ok = p.exists() and p.stat().st_size > 10_000
        check(
            f"CHECK 5: {chart_name} exists and > 10KB",
            size_ok,
            f"size={p.stat().st_size}" if p.exists() else "File not found",
        )

    # CHECK 6: Report message valid
    msg_path = DATA_DIR / "report_message.txt"
    if msg_path.exists():
        content = msg_path.read_text()
        has_markers = "Total spent" in content
        long_enough = len(content) > 100
        check(
            "CHECK 6: report_message.txt has expected content and length",
            has_markers and long_enough,
            f"length={len(content)}, has 'Total spent'={has_markers}",
        )
    else:
        check("CHECK 6: report_message.txt exists", False, "File not found")

    # CHECK 7: openclaw_job.json valid and path placeholder replaced
    job_path = PROJECT_ROOT / "openclaw_job.json"
    if job_path.exists():
        with open(job_path) as f:
            job_text = f.read()
            job = json.loads(job_text)
        has_name = job.get("job_name") == "weekly_finance_report"
        path_replaced = "ABSOLUTE" not in job_text
        check(
            "CHECK 7: openclaw_job.json has correct job_name and path is set",
            has_name and path_replaced,
            "Still contains 'ABSOLUTE' — update working_directory" if not path_replaced else "",
        )
    else:
        check("CHECK 7: openclaw_job.json exists", False, "File not found")

    total = passed + failed
    print(f"\n{passed}/{total} checks passed")
    sys.exit(0 if failed == 0 else 1)


if __name__ == "__main__":
    main()

import json
import os
import sys
from pathlib import Path

import requests
from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).parent.parent
DATA_DIR = PROJECT_ROOT / "data"
load_dotenv(PROJECT_ROOT / ".env")

passed = 0
failed = 0


def check(label: str, result: bool, detail: str = "") -> None:
    global passed, failed
    if result:
        passed += 1
        print(f"  ✅ {label}")
    else:
        failed += 1
        msg = f"  ❌ {label}"
        if detail:
            msg += f" — {detail}"
        print(msg)
