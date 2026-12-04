"""Unit tests for the Decision-Making Engine."""

import pytest
from datetime import date, timedelta
from agent.decision_engine import DecisionEngine
from models.subject import Subject
from utils.calculations import (
    calculate_urgency_score,
    calculate_weakness_score,
    calculate_difficulty_score,
    calculate_priority_score,
)


def test_urgency_score_calculations():
    # Same-day examination
    assert calculate_urgency_score(0) == 100.0

    # Overdue examination
    assert calculate_urgency_score(-1) == 0.0
    assert calculate_urgency_score(-10) == 0.0

    # Approaching examinations
    assert calculate_urgency_score(1) == 97.0
    assert calculate_urgency_score(10) == 70.0
    assert calculate_urgency_score(25) == 25.0

    # Distant examinations
    assert calculate_urgency_score(31) == 5.0
    assert calculate_urgency_score(60) == 5.0


def test_weakness_and_difficulty_calculations():
    # Weakness
    assert calculate_weakness_score(0.0) == 100.0
    assert calculate_weakness_score(45.0) == 55.0
    assert calculate_weakness_score(100.0) == 0.0
    # Clamping
    assert calculate_weakness_score(-10.0) == 100.0
    assert calculate_weakness_score(150.0) == 0.0

    # Difficulty
    assert calculate_difficulty_score(1) == 10.0
    assert calculate_difficulty_score(5) == 50.0
    assert calculate_difficulty_score(10) == 100.0
    # Clamping
    assert calculate_difficulty_score(0) == 10.0
    assert calculate_difficulty_score(15) == 100.0


def test_priority_score_formula():
    # Formula: 0.40 * 100 + 0.35 * 100 + 0.25 * 100 = 100.0
    assert calculate_priority_score(100.0, 100.0, 100.0) == 100.0

    # Formula: 0.40 * 0 + 0.35 * 0 + 0.25 * 0 = 0.0
    assert calculate_priority_score(0.0, 0.0, 0.0) == 0.0

    # Realistic case: Urgency=80, Weakness=60, Difficulty=70
    # 0.40 * 80 (32) + 0.35 * 60 (21) + 0.25 * 70 (17.5) = 70.5
    assert calculate_priority_score(80.0, 60.0, 70.0) == 70.5


def test_decision_engine_rules():
    engine = DecisionEngine()
    ref_date = date(2026, 12, 1)

    # 1. Subject with exam TODAY
    s_today = Subject(
        id=1,
        name="AI BTAM531",
        exam_date="2026-12-01",
        difficulty=8,
        preparation_percentage=20.0,
        estimated_remaining_hours=10.0,
    )
    dec_today = engine.evaluate_subject(s_today, reference_date=ref_date)
    assert dec_today.urgency_score == 100.0
    assert dec_today.priority_category == "Critical"
    assert dec_today.priority_score >= 95.0
    assert any("TODAY" in r for r in dec_today.reasons)

    # 2. Weak preparation rule (<30%)
    assert any("weak preparation" in r.lower() for r in dec_today.reasons)

    # 3. Overdue exam rule
    s_overdue = Subject(
        id=2,
        name="Maths",
        exam_date="2026-11-25",
        difficulty=6,
        preparation_percentage=50.0,
        estimated_remaining_hours=5.0,
    )
    dec_overdue = engine.evaluate_subject(s_overdue, reference_date=ref_date)
    assert dec_overdue.is_eligible_for_scheduling is False
    assert dec_overdue.priority_score == 0.0
    assert any("overdue" in r.lower() for r in dec_overdue.reasons)

    # 4. Completed exam rule
    s_completed = Subject(
        id=3,
        name="Physics",
        exam_date="2026-12-10",
        difficulty=5,
        preparation_percentage=100.0,
        estimated_remaining_hours=0.0,
        is_completed=True,
    )
    dec_completed = engine.evaluate_subject(s_completed, reference_date=ref_date)
    assert dec_completed.is_eligible_for_scheduling is False
    assert dec_completed.priority_score == 0.0


def test_subject_ranking_and_proportional_allocation():
    engine = DecisionEngine()
    ref_date = date(2026, 12, 1)

    s1 = Subject(
        id=1,
        name="Urgent Subject",
        exam_date="2026-12-03",  # 2 days left
        difficulty=8,
        preparation_percentage=20.0,
        estimated_remaining_hours=12.0,
    )
    s2 = Subject(
        id=2,
        name="Distant Subject",
        exam_date="2026-12-25",  # 24 days left
        difficulty=4,
        preparation_percentage=70.0,
        estimated_remaining_hours=6.0,
    )

    ranked = engine.evaluate_and_rank_all([s1, s2], total_available_hours=10.0, reference_date=ref_date)
    assert len(ranked) == 2
    # s1 must rank higher than s2
    assert ranked[0].subject_id == 1
    assert ranked[1].subject_id == 2
    assert ranked[0].priority_score > ranked[1].priority_score
    # Urgent subject should receive significantly more recommended hours
    assert ranked[0].recommended_hours > ranked[1].recommended_hours
