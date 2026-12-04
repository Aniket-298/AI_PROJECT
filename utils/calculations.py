"""Mathematical calculations, normalization, and scoring formulas for AI Study Planner."""

from typing import Tuple, Dict, Any, List


def calculate_urgency_score(days_until_exam: int) -> float:
    """Calculates examination urgency score on a 0-100 scale.
    
    Formula:
    - Overdue (days < 0): 0.0 (examination has already passed)
    - Exam Day (days == 0): 100.0 (maximum urgency)
    - Approaching (1 <= days <= 30): 100 - (days * 3.0), capped at minimum 10.0
    - Distant (days > 30): 5.0 (low urgency baseline)
    """
    if days_until_exam < 0:
        return 0.0
    elif days_until_exam == 0:
        return 100.0
    elif days_until_exam <= 30:
        score = 100.0 - (days_until_exam * 3.0)
        return float(max(10.0, min(100.0, score)))
    else:
        return 5.0


def calculate_weakness_score(preparation_percentage: float) -> float:
    """Calculates preparation weakness score on a 0-100 scale.
    Weakness = 100 - preparation_percentage.
    """
    bounded_prep = max(0.0, min(100.0, float(preparation_percentage)))
    return round(100.0 - bounded_prep, 2)


def calculate_difficulty_score(difficulty: int) -> float:
    """Normalizes difficulty (1 to 10 scale) to a 0-100 scale."""
    bounded_diff = max(1, min(10, int(difficulty)))
    return round((bounded_diff / 10.0) * 100.0, 2)


def calculate_priority_score(
    urgency: float,
    weakness: float,
    difficulty: float,
    w_urgency: float = 0.40,
    w_weakness: float = 0.35,
    w_difficulty: float = 0.25,
) -> float:
    """Calculates the weighted priority score:
    Priority Score = (0.40 * Urgency) + (0.35 * Preparation Weakness) + (0.25 * Difficulty)
    Returns score rounded to 2 decimal places, clamped to [0, 100].
    """
    score = (w_urgency * urgency) + (w_weakness * weakness) + (w_difficulty * difficulty)
    return round(max(0.0, min(100.0, score)), 2)


def determine_priority_category(priority_score: float, days_until_exam: int, prep_percentage: float) -> str:
    """Classifies priority score into actionable categories:
    - Critical (score >= 75 or exam within 24 hours with prep < 80%)
    - High (55 <= score < 75)
    - Medium (35 <= score < 55)
    - Low (score < 35)
    """
    if days_until_exam == 0 or (days_until_exam == 1 and prep_percentage < 80.0):
        return "Critical"
    if priority_score >= 75.0:
        return "Critical"
    elif priority_score >= 55.0:
        return "High"
    elif priority_score >= 35.0:
        return "Medium"
    else:
        return "Low"
