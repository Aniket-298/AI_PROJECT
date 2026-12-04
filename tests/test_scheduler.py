"""Unit tests for the Greedy Scheduling Module."""

import pytest
from datetime import date, datetime
from agent.scheduler import GreedyScheduler
from agent.decision_engine import SubjectDecision


@pytest.fixture
def sample_availability():
    # 7 days, 4 hours each day from 09:00 to 13:00
    days = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
    return [
        {
            "day_of_week": i,
            "day_name": days[i],
            "start_time": "09:00",
            "end_time": "13:00",
            "available_hours": 4.0,
            "is_enabled": 1,
        }
        for i in range(7)
    ]


def test_greedy_scheduler_allocations(sample_availability):
    scheduler = GreedyScheduler(
        session_duration_minutes=50,
        break_duration_minutes=10,
        revision_duration_minutes=30,
    )
    ref_date = date(2026, 12, 1)  # Tuesday

    # High priority subject with exam on Dec 4 (3 days away)
    d1 = SubjectDecision(
        subject_id=1,
        subject_name="AI BTAM531",
        priority_score=90.0,
        priority_category="Critical",
        urgency_score=91.0,
        weakness_score=80.0,
        difficulty_score=80.0,
        recommended_hours=6.0,
        days_until_exam=3,
        estimated_remaining_hours=6.0,
        is_eligible_for_scheduling=True,
    )
    # Low priority subject with exam on Dec 20 (19 days away)
    d2 = SubjectDecision(
        subject_id=2,
        subject_name="Computer Networks",
        priority_score=40.0,
        priority_category="Medium",
        urgency_score=43.0,
        weakness_score=30.0,
        difficulty_score=50.0,
        recommended_hours=2.0,
        days_until_exam=19,
        estimated_remaining_hours=2.0,
        is_eligible_for_scheduling=True,
    )

    result = scheduler.schedule(
        ranked_decisions=[d1, d2],
        weekly_availability=sample_availability,
        days_ahead=5,
        reference_date=ref_date,
    )

    assert len(result.sessions) > 0
    # Higher priority subject should have more sessions allocated
    assert result.subject_hours_allocated["AI BTAM531"] >= result.subject_hours_allocated["Computer Networks"]

    # Verify no overlapping sessions
    sessions_by_date = {}
    for s in result.sessions:
        if s.session_date not in sessions_by_date:
            sessions_by_date[s.session_date] = []
        sessions_by_date[s.session_date].append(s)

    for s_date, day_sessions in sessions_by_date.items():
        for i in range(len(day_sessions) - 1):
            s1 = day_sessions[i]
            s2 = day_sessions[i + 1]
            t1_end = datetime.strptime(s1.end_time, "%H:%M")
            t2_start = datetime.strptime(s2.start_time, "%H:%M")
            # s2 must start after or equal to s1 end (including breaks)
            assert t2_start >= t1_end


def test_scheduler_does_not_schedule_after_exam_date(sample_availability):
    scheduler = GreedyScheduler()
    ref_date = date(2026, 12, 1)

    # Subject whose exam is on Dec 2 (1 day after ref_date)
    d_soon = SubjectDecision(
        subject_id=1,
        subject_name="Tomorrow Exam",
        priority_score=95.0,
        priority_category="Critical",
        urgency_score=97.0,
        weakness_score=50.0,
        difficulty_score=60.0,
        recommended_hours=8.0,
        days_until_exam=1,
        estimated_remaining_hours=8.0,
        is_eligible_for_scheduling=True,
    )

    result = scheduler.schedule(
        ranked_decisions=[d_soon],
        weekly_availability=sample_availability,
        days_ahead=5,
        reference_date=ref_date,
    )

    # Sessions can only be scheduled on Dec 1 (before exam date Dec 2)
    for s in result.sessions:
        session_d = datetime.strptime(s.session_date, "%Y-%m-%d").date()
        assert session_d < date(2026, 12, 2)
