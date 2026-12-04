"""Date utilities for AI Study Planner Agent."""

from datetime import datetime, date, timedelta
from typing import List, Tuple


def get_current_date() -> date:
    """Returns today's date."""
    return date.today()


def parse_date_str(date_str: str) -> date:
    """Parses YYYY-MM-DD string into a date object."""
    return datetime.strptime(date_str, "%Y-%m-%d").date()


def format_date(d: date) -> str:
    """Formats date to YYYY-MM-DD."""
    return d.strftime("%Y-%m-%d")


def calculate_days_difference(target_date_str: str, from_date: date = None) -> int:
    """Calculates difference in days: target_date - from_date (defaults to today)."""
    if from_date is None:
        from_date = get_current_date()
    target = parse_date_str(target_date_str)
    return (target - from_date).days


def get_upcoming_dates(num_days: int = 7, start_from: date = None) -> List[date]:
    """Returns a list of consecutive dates starting from start_from (or today)."""
    if start_from is None:
        start_from = get_current_date()
    return [start_from + timedelta(days=i) for i in range(num_days)]


def format_countdown(days: int) -> str:
    """Generates human-readable countdown string."""
    if days < 0:
        return f"Overdue by {abs(days)} days"
    elif days == 0:
        return "TODAY (Urgent)"
    elif days == 1:
        return "Tomorrow (1 day left)"
    else:
        return f"{days} days remaining"


def minutes_to_hours_str(minutes: int) -> str:
    """Converts minutes into 'Xh Ym' string."""
    hours = minutes // 60
    mins = minutes % 60
    if hours > 0 and mins > 0:
        return f"{hours}h {mins}m"
    elif hours > 0:
        return f"{hours}h"
    else:
        return f"{mins}m"
