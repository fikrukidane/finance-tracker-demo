"""
Task 5 — Insight text generator.
Loads data/analysis_results.json and builds a compact Telegram-compatible
report with traffic lights, anomaly detection, daily average, category share,
and forward projection. Saved to data/report_message.txt.
"""

import json
import sys
from datetime import date, timedelta
from pathlib import Path

DATA_DIR = Path(__file__).parent.parent / "data"
RESULTS_PATH = DATA_DIR / "analysis_results.json"
REPORT_PATH = DATA_DIR / "report_message.txt"


def _build_message(results: dict) -> str:
    window_label = results.get("window_label", results.get("start_date", "?"))
    total_spend = results.get("total_spend", 0.0)
    daily_average = results.get("daily_average", round(total_spend / 7, 2))
    by_category = results.get("by_category", {})
    top_merchants = results.get("top_merchants", [])
    wow_change = results.get("wow_change")
    window_end = results.get("window_end", "")

    # ── WoW line ──────────────────────────────────────────────
    if wow_change is None or wow_change.get("percent") is None:
        wow_line = "📈 vs last week: _no prior data yet_"
    elif wow_change["percent"] > 0:
        wow_line = (
            f"📈 vs last week: *+${wow_change['absolute']:.2f} "
            f"(+{wow_change['percent']:.0f}%)* ⬆️"
        )
    else:
        wow_line = (
            f"📉 vs last week: *-${abs(wow_change['absolute']):.2f} "
            f"(-{abs(wow_change['percent']):.0f}%)* ⬇️"
        )

    # ── Category lines (traffic lights, top 4) ────────────────
    cat_lines_list = []
    for cat, amt in list(by_category.items())[:4]:
        pct = (amt / total_spend * 100) if total_spend > 0 else 0
        if pct >= 60:
            prefix = "🔴"
        elif pct >= 35:
            prefix = "🟡"
        else:
            prefix = "✅"
        cat_lines_list.append(f"{prefix} {cat:<20} ${amt:.2f}  ({pct:.0f}%)")
    category_lines = "\n".join(cat_lines_list) if cat_lines_list else "_No spending data_"

    # ── Insight lines ─────────────────────────────────────────
    insights = []

    # CHECK 1 — Single transaction anomaly
    # Rebuild per-transaction data from top_merchants as a proxy;
    # for true per-tx check we'd need the raw CSV, but analysis_results
    # only has merchant aggregates. Use top merchant single-tx check:
    for m in top_merchants:
        if m["transaction_count"] == 1 and total_spend > 0:
            tx_pct = (m["total_amount"] / total_spend) * 100
            if tx_pct > 50:
                insights.append(
                    f"• 🚨 Large charge: {m['name']} ${m['total_amount']:.2f}"
                    f" — {tx_pct:.0f}% of your weekly spend"
                )

    # CHECK 2 — Dominant category
    if by_category and total_spend > 0:
        top_cat, top_amt = next(iter(by_category.items()))
        top_pct = (top_amt / total_spend) * 100
        if top_pct > 60:
            insights.append(
                f"• ⚠️ {top_cat} is {top_pct:.0f}% of total spend this week"
            )

    # CHECK 3 — WoW spike
    if wow_change and wow_change.get("percent") is not None:
        if wow_change["percent"] > 20:
            insights.append(
                f"• ⬆️ Spending up {wow_change['percent']:.0f}% vs last week"
            )

    # CHECK 4 — WoW saving
    if wow_change and wow_change.get("percent") is not None:
        if wow_change["percent"] < -20:
            insights.append(
                f"• 🎉 Spending down {abs(wow_change['percent']):.0f}% vs last week — great!"
            )

    # CHECK 5 — Frequent merchant
    for m in top_merchants:
        if m["transaction_count"] > 3:
            insights.append(
                f"• 🔁 Frequent: {m['name']} visited {m['transaction_count']}x this week"
            )

    # CHECK 6 — Monthly projection (always fires)
    projected = daily_average * 30
    insights.append(f"• 📅 At this rate: ~${projected:.0f} this month")

    # CHECK 7 — All clear (only if no other insights except projection)
    if len(insights) == 1:  # only the projection line
        insights.insert(0, "• No unusual activity this week ✅")

    insight_lines = "\n".join(insights)

    # ── Next report date ──────────────────────────────────────
    try:
        end = date.fromisoformat(window_end)
        next_sat = end + timedelta(days=7)
        next_label = next_sat.strftime("Sat, %b %-d")
    except (ValueError, TypeError):
        next_label = "next Saturday"

    message = (
        f"📊 *{window_label}*\n\n"
        f"💳 *${total_spend:.2f}* spent  ·  *${daily_average:.2f}/day* avg\n"
        f"{wow_line}\n\n"
        f"{category_lines}\n\n"
        f"💡 *Insights*\n"
        f"{insight_lines}\n\n"
        f"_Next report: {next_label}_"
    )

    return message


def main():
    if not RESULTS_PATH.exists():
        print(f"ERROR: {RESULTS_PATH} not found. Run analysis.py first.")
        sys.exit(1)

    with open(RESULTS_PATH) as f:
        results = json.load(f)

    message = _build_message(results)

    DATA_DIR.mkdir(parents=True, exist_ok=True)
    with open(REPORT_PATH, "w") as f:
        f.write(message)

    print(message)
    return message


if __name__ == "__main__":
    main()

