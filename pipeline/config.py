"""
Single source of truth for the report date window.
All pipeline scripts import from here — no local date math elsewhere.
"""

from datetime import date, timedelta


def get_report_window() -> tuple[date, date]:
    """
    Returns (start_date, end_date) for the report window.

    Window: Last Saturday → This Saturday (inclusive)
    Logic:
      - 'today' is the date the script runs (Saturday at 6 PM)
      - end_date   = most recent Saturday (today if today is Sat)
      - start_date = end_date - 7 days (previous Saturday)

    Example: runs Saturday 2026-03-15
      end_date   = 2026-03-15 (Saturday)
      start_date = 2026-03-08 (previous Saturday)
      window     = 8 days inclusive (Sat to Sat)
    """
    today = date.today()
    # weekday(): Monday=0 ... Saturday=5 ... Sunday=6
    days_since_saturday = (today.weekday() - 5) % 7
    end_date = today - timedelta(days=days_since_saturday)
    start_date = end_date - timedelta(days=7)
    return start_date, end_date


def get_window_label() -> str:
    """
    Returns a human-readable label for the report window.
    Example: "Mar 8 – Mar 15, 2026"
    """
    start, end = get_report_window()
    if start.year == end.year:
        return f"{start.strftime('%b %-d')} – {end.strftime('%b %-d, %Y')}"
    return f"{start.strftime('%b %-d, %Y')} – {end.strftime('%b %-d, %Y')}"


def get_window_iso() -> tuple[str, str]:
    """
    Returns (start_date, end_date) as ISO strings: "YYYY-MM-DD"
    Use these when calling the Plaid API or writing to JSON.
    """
    start, end = get_report_window()
    return start.isoformat(), end.isoformat()


if __name__ == "__main__":
    start, end = get_report_window()
    print(f"Report window: {start} → {end}")
    print(f"Label: {get_window_label()}")
