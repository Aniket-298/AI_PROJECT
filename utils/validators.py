"""Input validation utilities for the AI Study Planner Agent."""

from datetime import datetime, date
from typing import Tuple, Optional


def validate_subject_input(
    name: str,
    exam_date_str: str,
    difficulty: int,
    preparation_percentage: float,
    estimated_remaining_hours: float,
) -> Tuple[bool, Optional[str]]:
    """Validates subject form inputs. Returns (is_valid, error_message)."""
    if not name or not name.strip():
        return False, "Subject name cannot be empty."

    if len(name.strip()) > 100:
        return False, "Subject name must not exceed 100 characters."

    try:
        exam_date = datetime.strptime(exam_date_str.strip(), "%Y-%m-%d").date()
    except (ValueError, AttributeError):
        return False, "Invalid examination date format. Use YYYY-MM-DD."

    if not isinstance(difficulty, (int, float)) or difficulty < 1 or difficulty > 10:
        return False, "Difficulty must be an integer between 1 and 10."

    if not isinstance(preparation_percentage, (int, float)) or preparation_percentage < 0.0 or preparation_percentage > 100.0:
        return False, "Preparation percentage must be between 0% and 100%."

    if not isinstance(estimated_remaining_hours, (int, float)) or estimated_remaining_hours < 0.0:
        return False, "Estimated remaining hours must be a non-negative number."

    return True, None


def validate_time_window(start_time_str: str, end_time_str: str) -> Tuple[bool, Optional[str]]:
    """Validates HH:MM time window ensuring end_time is strictly after start_time."""
    try:
        t_start = datetime.strptime(start_time_str.strip(), "%H:%M").time()
        t_end = datetime.strptime(end_time_str.strip(), "%H:%M").time()
    except (ValueError, AttributeError):
        return False, "Invalid time format. Please use HH:MM (24-hour format)."

    if t_end <= t_start:
        return False, "End time must be after start time."

    return True, None
