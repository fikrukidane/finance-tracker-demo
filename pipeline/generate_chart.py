"""
Task 4 — Chart generation.
Loads data/analysis_results.json and generates two PNG charts in data/.
Window label comes from pipeline.config.
"""

import json
import sys
from pathlib import Path

import matplotlib.pyplot as plt
import matplotlib.ticker as mticker

from pipeline.config import get_window_label

DATA_DIR = Path(__file__).parent.parent / "data"
RESULTS_PATH = DATA_DIR / "analysis_results.json"
CHART_CATEGORIES = DATA_DIR / "chart_categories.png"
CHART_DAILY = DATA_DIR / "chart_daily.png"

_STYLE_PRIMARY = "seaborn-v0_8-whitegrid"
_STYLE_FALLBACK = "ggplot"
_COLOR = "#4C72B0"


def _apply_style():
    try:
        plt.style.use(_STYLE_PRIMARY)
    except OSError:
        plt.style.use(_STYLE_FALLBACK)


def _chart_categories(by_category: dict, label: str):
    """Horizontal bar chart of spending by category with $ and % labels."""
    _apply_style()

    cats = list(by_category.keys())
    amounts = list(by_category.values())
    total = sum(amounts) if amounts else 1

    # Reverse so highest is at the top of the chart
    cats_rev = cats[::-1]
    amounts_rev = amounts[::-1]

    fig, ax = plt.subplots(figsize=(8, 5), dpi=150)
    bars = ax.barh(cats_rev, amounts_rev, color=_COLOR)

    # Label each bar with "$X.XX  (Y%)"
    for bar, val in zip(bars, amounts_rev):
        pct = (val / total * 100) if total > 0 else 0
        ax.text(
            bar.get_width() + 0.5,
            bar.get_y() + bar.get_height() / 2,
            f"${val:.2f}  ({pct:.0f}%)",
            va="center",
            ha="left",
            fontsize=9,
        )

    ax.set_title("Spending by Category", fontsize=13, fontweight="bold", pad=10)
    fig.suptitle(label, fontsize=10, color="gray", y=0.98)

    # Remove top and right spines
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)

    ax.xaxis.set_major_formatter(mticker.FuncFormatter(lambda x, _: f"${x:,.0f}"))

    plt.tight_layout()
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    fig.savefig(CHART_CATEGORIES)
    plt.close(fig)


def _chart_daily(daily_breakdown: dict, label: str):
    """Line chart of daily spending with peak annotation."""
    from datetime import datetime

    _apply_style()

    sorted_items = sorted(daily_breakdown.items())
    raw_dates = [item[0] for item in sorted_items]
    daily_amounts = [item[1] for item in sorted_items]

    # Format x-axis labels: "Mon Jan 6"
    formatted_dates = [
        datetime.strptime(d, "%Y-%m-%d").strftime("%a %b %-d") for d in raw_dates
    ]

    fig, ax = plt.subplots(figsize=(8, 4), dpi=150)

    ax.plot(formatted_dates, daily_amounts, marker="o", color=_COLOR, linewidth=2)
    ax.fill_between(formatted_dates, daily_amounts, alpha=0.15, color=_COLOR)

    # Annotate the peak day
    if daily_amounts:
        peak_idx = daily_amounts.index(max(daily_amounts))
        peak_val = daily_amounts[peak_idx]
        y_offset = peak_val + (max(daily_amounts) * 0.08)
        ax.annotate(
            f"${peak_val:.0f}",
            xy=(peak_idx, peak_val),
            xytext=(peak_idx, y_offset),
            ha="center",
            fontsize=9,
            arrowprops=dict(arrowstyle="->", color="gray", lw=0.8),
        )

    ax.set_title("Daily Spending", fontsize=13, fontweight="bold", pad=10)
    fig.suptitle(label, fontsize=10, color="gray", y=0.98)
    ax.yaxis.set_major_formatter(mticker.FuncFormatter(lambda x, _: f"${x:,.0f}"))
    plt.xticks(rotation=20, ha="right", fontsize=8)

    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)

    plt.tight_layout()
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    fig.savefig(CHART_DAILY)
    plt.close(fig)


def main():
    if not RESULTS_PATH.exists():
        print(f"ERROR: {RESULTS_PATH} not found. Run analysis.py first.")
        sys.exit(1)

    with open(RESULTS_PATH) as f:
        results = json.load(f)

    label = results.get("window_label") or get_window_label()

    _chart_categories(results["by_category"], label)
    _chart_daily(results["daily_breakdown"], label)

    print(
        f"Charts saved → {CHART_CATEGORIES.relative_to(CHART_CATEGORIES.parent.parent)}, "
        f"{CHART_DAILY.relative_to(CHART_DAILY.parent.parent)}"
    )


if __name__ == "__main__":
    main()
