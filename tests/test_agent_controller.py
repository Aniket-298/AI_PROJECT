"""Unit and End-to-End Integration tests for StudyPlannerAgentController."""

import pytest
import os
import tempfile
from datetime import date, timedelta

from database.db import Database
from agent.agent_controller import StudyPlannerAgentController
from utils.validators import validate_subject_input, validate_time_window


@pytest.fixture
def temp_db():
    temp_file = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
    temp_file.close()
    db = Database(temp_file.name)
    yield db
    if os.path.exists(temp_file.name):
        try:
            os.remove(temp_file.name)
        except PermissionError:
            pass


def test_empty_subjects_handling(temp_db):
    controller = StudyPlannerAgentController(temp_db)
    state = controller.get_agent_state()
    assert len(state["perception"].all_subjects) == 0
    assert len(state["decisions"]) == 0
    assert len(state["recommendations"]) > 0

    # Generating plan with 0 subjects should execute cleanly without error
    plan = controller.generate_intelligent_plan(days_ahead=3)
    assert len(plan.sessions) == 0


def test_end_to_end_agent_workflow(temp_db):
    controller = StudyPlannerAgentController(temp_db)
    ref_date = date.today()

    # Step 1: Add four subjects with diverse parameters
    s1_id = temp_db.add_subject(
        name="AI & Expert Systems",
        exam_date=(ref_date + timedelta(days=2)).strftime("%Y-%m-%d"),
        difficulty=8,
        preparation_percentage=20.0,
        estimated_remaining_hours=12.0,
    )
    s2_id = temp_db.add_subject(
        name="Computer Architecture",
        exam_date=(ref_date + timedelta(days=6)).strftime("%Y-%m-%d"),
        difficulty=6,
        preparation_percentage=50.0,
        estimated_remaining_hours=8.0,
    )
    s3_id = temp_db.add_subject(
        name="Theory of Computation",
        exam_date=(ref_date + timedelta(days=12)).strftime("%Y-%m-%d"),
        difficulty=9,
        preparation_percentage=30.0,
        estimated_remaining_hours=16.0,
    )
    s4_id = temp_db.add_subject(
        name="Software Engineering",
        exam_date=(ref_date + timedelta(days=20)).strftime("%Y-%m-%d"),
        difficulty=4,
        preparation_percentage=85.0,
        estimated_remaining_hours=4.0,
    )

    # Step 2: Perceive and verify rankings
    state = controller.get_agent_state()
    decisions = state["decisions"]
    assert len(decisions) == 4
    # AI & Expert Systems (exam in 2 days, prep 20%) must be ranked #1
    assert decisions[0].subject_id == s1_id
    assert decisions[0].priority_category == "Critical"

    # Step 3: Generate intelligent plan
    plan = controller.generate_intelligent_plan(days_ahead=7)
    assert len(plan.sessions) > 0

    # Step 4: Verify persistence in SQLite
    sessions_in_db = temp_db.get_sessions()
    assert len(sessions_in_db) == len(plan.sessions)

    # Step 5: Mark first session as completed
    first_session = sessions_in_db[0]
    result_comp = controller.handle_session_feedback(
        session_id=first_session["id"],
        status="completed",
        actual_duration_minutes=50,
        notes="Understood heuristic search.",
        auto_replan=True,
    )
    assert result_comp.status == "completed"

    # Verify subject preparation increased
    updated_s1 = temp_db.get_subject_by_id(first_session["subject_id"])
    assert updated_s1["preparation_percentage"] > 20.0

    # Step 6: Mark second session as missed
    sessions_in_db = temp_db.get_sessions()
    pending_sessions = [s for s in sessions_in_db if s["status"] == "pending"]
    assert len(pending_sessions) > 0

    second_session = pending_sessions[0]
    result_miss = controller.handle_session_feedback(
        session_id=second_session["id"],
        status="missed",
        actual_duration_minutes=0,
        notes="Unavoidable delay.",
        auto_replan=True,
    )
    assert result_miss.status == "missed"
    assert result_miss.requires_replanning is True


def test_input_validation():
    # Valid
    is_valid, err = validate_subject_input(
        name="Valid Subject",
        exam_date_str="2026-12-31",
        difficulty=7,
        preparation_percentage=50.0,
        estimated_remaining_hours=10.0,
    )
    assert is_valid is True
    assert err is None

    # Empty name
    is_valid, err = validate_subject_input("", "2026-12-31", 5, 50, 10)
    assert is_valid is False

    # Invalid date
    is_valid, err = validate_subject_input("Test", "not-a-date", 5, 50, 10)
    assert is_valid is False

    # Out of range difficulty
    is_valid, err = validate_subject_input("Test", "2026-12-31", 15, 50, 10)
    assert is_valid is False

    # Invalid preparation percentage
    is_valid, err = validate_subject_input("Test", "2026-12-31", 5, 120, 10)
    assert is_valid is False

    # Negative hours
    is_valid, err = validate_subject_input("Test", "2026-12-31", 5, 50, -5)
    assert is_valid is False

    # Time window validation
    assert validate_time_window("09:00", "13:00")[0] is True
    assert validate_time_window("13:00", "09:00")[0] is False
    assert validate_time_window("invalid", "13:00")[0] is False
