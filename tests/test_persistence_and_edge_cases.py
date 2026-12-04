"""Edge cases, database persistence across restarts, and cascade tests."""

import pytest
import os
import tempfile
from datetime import date, timedelta

from database.db import Database
from agent.agent_controller import StudyPlannerAgentController
from agent.scheduler import GreedyScheduler
from agent.decision_engine import DecisionEngine
from models.subject import Subject


@pytest.fixture
def temp_db():
    temp_file = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
    temp_file.close()
    db = Database(temp_file.name)
    yield db, temp_file.name
    if os.path.exists(temp_file.name):
        try:
            os.remove(temp_file.name)
        except PermissionError:
            pass


def test_database_persistence_across_connection_restarts(temp_db):
    db, db_path = temp_db

    # Add student profile change and subject
    db.update_student_settings("Kamlesh", 5.5, 45, 15)
    s_id = db.add_subject(
        name="Distributed Systems",
        exam_date="2026-12-20",
        difficulty=8,
        preparation_percentage=35.0,
        estimated_remaining_hours=14.0,
    )
    sess_id = db.create_study_session(s_id, "2026-12-05", "10:00", "10:45", 45, "standard")

    # Simulate application restart by creating a new Database connection to the exact same file
    new_db = Database(db_path)
    settings = new_db.get_student_settings()
    assert settings["name"] == "Kamlesh"
    assert settings["target_daily_hours"] == 5.5
    assert settings["session_duration_minutes"] == 45

    subj = new_db.get_subject_by_id(s_id)
    assert subj is not None
    assert subj["name"] == "Distributed Systems"
    assert subj["difficulty"] == 8

    sessions = new_db.get_sessions()
    assert len(sessions) == 1
    assert sessions[0]["id"] == sess_id


def test_foreign_key_cascade_deletion(temp_db):
    db, _ = temp_db

    s_id = db.add_subject("Cloud Computing", "2026-12-18", 7, 50.0, 10.0)
    db.create_study_session(s_id, "2026-12-04", "09:00", "09:50", 50)
    db.save_agent_decisions([{
        "subject_id": s_id,
        "priority_score": 75.0,
        "priority_category": "High",
        "urgency_score": 80.0,
        "weakness_score": 50.0,
        "difficulty_score": 70.0,
        "recommended_hours": 4.0,
        "reasons": "Test reason",
        "academic_risks": "None",
    }])
    db.record_progress(s_id, "2026-12-04", 1.0, 55.0, 5.0)

    # Deleting subject should cascade delete its sessions, decisions, and progress
    db.delete_subject(s_id)

    assert db.get_subject_by_id(s_id) is None
    assert len(db.get_sessions()) == 0
    assert len(db.get_latest_agent_decisions()) == 0
    assert len(db.get_progress_history(s_id)) == 0


def test_insufficient_study_time_warning():
    scheduler = GreedyScheduler(session_duration_minutes=50, break_duration_minutes=10)
    ref_date = date(2026, 12, 1)

    # Availability: Only 1 hour per day
    tiny_availability = [
        {
            "day_of_week": i,
            "day_name": "Day",
            "start_time": "09:00",
            "end_time": "10:00",
            "available_hours": 1.0,
            "is_enabled": 1,
        }
        for i in range(7)
    ]

    # Demanding subject needing 20 hours
    from agent.decision_engine import SubjectDecision
    d_huge = SubjectDecision(
        subject_id=1,
        subject_name="Huge Syllabus Subject",
        priority_score=85.0,
        priority_category="Critical",
        urgency_score=85.0,
        weakness_score=90.0,
        difficulty_score=80.0,
        recommended_hours=20.0,
        days_until_exam=5,
        estimated_remaining_hours=20.0,
        is_eligible_for_scheduling=True,
    )

    result = scheduler.schedule(
        ranked_decisions=[d_huge],
        weekly_availability=tiny_availability,
        days_ahead=5,
        reference_date=ref_date,
    )

    # Should report unmet demand
    assert len(result.unmet_demands) > 0
    assert any("unallocated study demand" in u for u in result.unmet_demands)
