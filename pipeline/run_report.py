"""
Task 7 — Master orchestration script.
Runs all pipeline steps in order, writes files to data/, and archives data.
This script has zero knowledge of Telegram or messaging.
OpenClaw handles delivery after this script exits.
"""

import json
import shutil
from datetime import datetime, timezone
from pathlib import Path

DATA_DIR = Path(__file__).parent.parent / "data"
ERROR_LOG = DATA_DIR / "error_log.txt"
RUN_LOG = DATA_DIR / "run_log.txt"


def _log_error(step_num: int, script_name: str, error: Exception) -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    ts = datetime.now(timezone.utc).isoformat()
    with open(ERROR_LOG, "a") as f:
        f.write(f"{ts} FAILED at step {step_num} ({script_name}): {error}\n")


def _log_success(total_spend: float, transaction_count: int) -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    ts = datetime.now(timezone.utc).isoformat()
    with open(RUN_LOG, "a") as f:
        f.write(
            f"{ts} | success | total=${total_spend:.2f} | transactions={transaction_count}\n"
        )


def archive_data() -> None:
    """Archive current week's cleaned CSV as prev_week for next run's WoW comparison."""
    clean_path = DATA_DIR / "transactions_clean.csv"
    prev_path = DATA_DIR / "transactions_prev_week.csv"
    if clean_path.exists():
        shutil.copy(clean_path, prev_path)
        print("✅ Step 6/6 — archive_data complete")
    else:
        print("⚠️  archive_data: transactions_clean.csv not found, skipping.")


STEPS = [
    ("plaid_fetch", "plaid_fetch.py"),
    ("plaid_normalize", "plaid_normalize.py"),
    ("analysis", "analysis.py"),
    ("generate_chart", "generate_chart.py"),
    ("generate_insights", "generate_insights.py"),
]


def main():
    # Lazy imports so errors in individual modules surface cleanly
    import pipeline.plaid_fetch as plaid_fetch
    import pipeline.plaid_normalize as plaid_normalize
    import pipeline.analysis as analysis
    import pipeline.generate_chart as generate_chart
    import pipeline.generate_insights as generate_insights

    modules = [
        plaid_fetch,
        plaid_normalize,
        analysis,
        generate_chart,
        generate_insights,
    ]

    for step_num, (mod, (name, script)) in enumerate(
        zip(modules, STEPS), start=1
    ):
        try:
            mod.main()
            print(f"✅ Step {step_num}/5 — {script} complete")
        except Exception as exc:
            print(f"❌ Step {step_num}/5 — {script} FAILED: {exc}")
            _log_error(step_num, script, exc)
            return  # Stop on first failure

    # Step 6 — archive data for next week's WoW comparison
    archive_data()

    # Step 7 — generate weekly history summary for historical finance queries
    try:
        import pipeline.weekly_history as weekly_history
        weekly_history.main()
    except Exception as exc:
        print(f"⚠️  Step 7 — weekly_history FAILED (non-fatal): {exc}")

    # Step 8 — monthly summary
    try:
        import pipeline.monthly_summary as monthly_summary
        monthly_summary.main()
    except Exception as exc:
        print(f"⚠️  Step 8 — monthly_summary FAILED (non-fatal): {exc}")

    # Step 9 — quarterly summary
    try:
        import pipeline.quarterly_summary as quarterly_summary
        quarterly_summary.main()
    except Exception as exc:
        print(f"⚠️  Step 9 — quarterly_summary FAILED (non-fatal): {exc}")

    # Step 10 — yearly summary
    try:
        import pipeline.yearly_summary as yearly_summary
        yearly_summary.main()
    except Exception as exc:
        print(f"⚠️  Step 10 — yearly_summary FAILED (non-fatal): {exc}")

    # Step 11 — smart alerts
    try:
        import pipeline.alerts_summary as alerts_summary
        alerts_summary.main()
    except Exception as exc:
        print(f"⚠️  Step 11 — alerts_summary FAILED (non-fatal): {exc}")

    # Read results for the run log
    results_path = DATA_DIR / "analysis_results.json"
    total_spend = 0.0
    transaction_count = 0
    if results_path.exists():
        with open(results_path) as f:
            results = json.load(f)
        total_spend = results.get("total_spend", 0.0)
        transaction_count = results.get("transaction_count", 0)

    _log_success(total_spend, transaction_count)
    print("🎉 Pipeline complete — files ready in data/")


if __name__ == "__main__":
    main()
