"""
Step 11 — Generate alerts_summary.json

Detects unusual spending patterns and writes a structured alerts file
for the finance agent to surface proactively.

Alert types:
  spike             — current week > 1.5× average of last 4 weeks
  category_spike    — a category increased > 50% vs previous week
  large_transaction — any transaction > 2× typical merchant average
  subscription_growth — subscriptions increased month-over-month
"""

import json
from datetime import date
from pathlib import Path

import pandas as pd

DATA_DIR = Path(__file__).parent.parent / "data"

HISTORY_CSV = DATA_DIR / "transactions_history.csv"
ANALYSIS_JSON = DATA_DIR / "analysis_results.json"
WEEKLY_JSON = DATA_DIR / "weekly_history_summary.json"
OUTPUT_FILE = DATA_DIR / "alerts_summary.json"

EXCLUDE_CATEGORIES = {"Transfer Out", "Transfer In", "Income"}
HISTORY_START = date(2025, 12, 1)


def _empty_result() -> dict:
    return {"alerts": [], "generated_at": str(date.today())}


def _load_df() -> pd.DataFrame | None:
    if not HISTORY_CSV.exists():
        return None
    df = pd.read_csv(HISTORY_CSV)
    for col in ("date", "amount", "category", "display_name"):
        if col not in df.columns:
            return None
    df["date"] = pd.to_datetime(df["date"], errors="coerce")
    df = df.dropna(subset=["date"])
    df = df[df["date"].dt.date >= HISTORY_START]
    df = df[~df["category"].isin(EXCLUDE_CATEGORIES)]
    df = df[df["amount"] > 0]
    return df if not df.empty else None


def _check_weekly_spike(alerts: list) -> None:
    """Alert if current week total > 1.5× average of prior 4 weeks."""
    if not WEEKLY_JSON.exists():
        return
    with open(WEEKLY_JSON) as f:
        weekly = json.load(f)
    weeks = weekly.get("weeks", [])
    if len(weeks) < 2:
        return

    current = weeks[-1]
    prior = weeks[-5:-1] if len(weeks) >= 5 else weeks[:-1]
    if not prior:
        return

    prior_avg = sum(w["total_spend"] for w in prior) / len(prior)
    if prior_avg > 0 and current["total_spend"] > 1.5 * prior_avg:
        pct = round((current["total_spend"] / prior_avg - 1) * 100)
        alerts.append({
            "type": "spike",
            "description": (
                f"Spending this week (${current['total_spend']:.2f}) is "
                f"{pct}% above your {len(prior)}-week average (${prior_avg:.2f})."
            ),
            "value": current["total_spend"],
            "week_start": current["week_start"],
            "week_end": current["week_end"],
        })


def _check_category_spike(alerts: list) -> None:
    """Alert if any category increased > 50% vs previous week."""
    if not ANALYSIS_JSON.exists():
        return
    with open(ANALYSIS_JSON) as f:
        analysis = json.load(f)

    by_category = analysis.get("by_category", {})
    wow_by_category = analysis.get("wow_change", {}).get("by_category", {})

    for category, current_total in by_category.items():
        if category in EXCLUDE_CATEGORIES:
            continue
        prev_change = wow_by_category.get(category)
        if prev_change is None:
            continue
        # wow_change is a percentage change — check if it's > 50%
        try:
            change_pct = float(prev_change)
        except (TypeError, ValueError):
            continue
        if change_pct > 50:
            alerts.append({
                "type": "category_spike",
                "description": (
                    f"{category} is up {change_pct:.0f}% vs last week "
                    f"(currently ${current_total:.2f})."
                ),
                "value": current_total,
                "category": category,
                "change_pct": round(change_pct, 1),
            })


def _check_large_transactions(alerts: list, df: pd.DataFrame) -> None:
    """Alert if any transaction > 2× that merchant's typical average."""
    merchant_avg = (
        df.groupby("display_name")["amount"]
        .mean()
        .rename("avg_amount")
        .reset_index()
    )
    merged = df.merge(merchant_avg, on="display_name")
    anomalies = merged[merged["amount"] > 2 * merged["avg_amount"]]

    for _, row in anomalies.iterrows():
        alerts.append({
            "type": "large_transaction",
            "description": (
                f"${row['amount']:.2f} at {row['display_name']} on "
                f"{str(row['date'])[:10]} is more than 2× their typical "
                f"charge (avg ${row['avg_amount']:.2f})."
            ),
            "value": round(row["amount"], 2),
            "merchant": row["display_name"],
            "date": str(row["date"])[:10],
        })


def _check_subscription_growth(alerts: list, df: pd.DataFrame) -> None:
    """Alert if subscription spending increased month-over-month."""
    subs = df[df["category"] == "Subscriptions"].copy()
    if subs.empty:
        return

    subs["month"] = subs["date"].dt.to_period("M").astype(str)
    monthly = subs.groupby("month")["amount"].sum().sort_index()

    if len(monthly) < 2:
        return

    months = list(monthly.index)
    current_month, prev_month = months[-1], months[-2]
    current_total = monthly[current_month]
    prev_total = monthly[prev_month]

    if prev_total > 0 and current_total > prev_total:
        pct = round((current_total / prev_total - 1) * 100, 1)
        alerts.append({
            "type": "subscription_growth",
            "description": (
                f"Subscriptions rose {pct}% from {prev_month} "
                f"(${prev_total:.2f}) to {current_month} (${current_total:.2f})."
            ),
            "value": round(current_total, 2),
            "prev_month": prev_month,
            "current_month": current_month,
            "change_pct": pct,
        })


def main() -> None:
    result = _empty_result()
    alerts: list = []

    df = _load_df()

    _check_weekly_spike(alerts)
    _check_category_spike(alerts)

    if df is not None:
        _check_large_transactions(alerts, df)
        _check_subscription_growth(alerts, df)

    result["alerts"] = alerts
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    OUTPUT_FILE.write_text(json.dumps(result, indent=2))
    print(f"✅ Step 11 — alerts_summary.json generated ({len(alerts)} alert(s))")


if __name__ == "__main__":
    main()
