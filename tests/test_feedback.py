"""Unit tests for the Feedback Module."""

import pytest
import os
import tempfile
from database.db import Database
from agent.feedback import FeedbackModule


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


def test_completed_session_feedback(temp_db):
    feedback_mod = FeedbackModule(temp_db)

    subj_id = temp_db.add_subject(
        name="Discrete Mathematics",
        exam_date="2026-12-15",
        difficulty=7,
        preparation_percentage=30.0,
        estimated_remaining_hours=10.0,
    )
    sess_id = temp_db.create_study_session(
        subject_id=subj_id,
        session_date="2026-12-01",
        start_time="09:00",
        end_time="09:50",
        planned_duration_minutes=50,
        session_type="standard",
    )

    result = feedback_mod.process_feedback(
        session_id=sess_id,
        status="completed",
        actual_duration_minutes=50,
        notes="Solved recurrence relations.",
    )

    assert result.status == "completed"
    assert result.prep_delta > 0
    # Check subject updated in DB
    subj = temp_db.get_subject_by_id(subj_id)
    assert subj["preparation_percentage"] > 30.0
    assert subj["estimated_remaining_hours"] < 10.0

    # Check progress recorded
    history = temp_db.get_progress_history(subj_id)
    assert len(history) == 1
    assert history[0]["completed_hours"] > 0


def test_missed_session_feedback(temp_db):
    feedback_mod = FeedbackModule(temp_db)

    subj_id = temp_db.add_subject(
        name="Compiler Design",
        exam_date="2026-12-12",
        difficulty=8,
        preparation_percentage=20.0,
        estimated_remaining_hours=15.0,
    )
    sess_id = temp_db.create_study_session(
        subject_id=subj_id,
        session_date="2026-12-01",
        start_time="10:00",
        end_time="10:50",
        planned_duration_minutes=50,
    )

    result = feedback_mod.process_feedback(
        session_id=sess_id,
        status="missed",
        actual_duration_minutes=0,
        notes="Was unwell.",
    )

    assert result.status == "missed"
    assert result.requires_replanning is True
    # Workload must not have been deducted!
    subj = temp_db.get_subject_by_id(subj_id)
    assert subj["estimated_remaining_hours"] == 15.0
    assert subj["preparation_percentage"] == 20.0


def test_partially_completed_session_feedback(temp_db):
    feedback_mod = FeedbackModule(temp_db)

    subj_id = temp_db.add_subject(
        name="Operating Systems",
        exam_date="2026-12-08",
        difficulty=7,
        preparation_percentage=40.0,
        estimated_remaining_hours=8.0,
    )
    sess_id = temp_db.create_study_session(
        subject_id=subj_id,
        session_date="2026-12-01",
        start_time="11:00",
        end_time="11:50",
        planned_duration_minutes=50,
    )

    result = feedback_mod.process_feedback(
        session_id=sess_id,
        status="partially_completed",
        actual_duration_minutes=25,
        notes="Interrupted after 25 mins.",
    )

    assert result.status == "partially_completed"
    assert result.requires_replanning is True
    assert result.actual_duration_minutes == 25
    subj = temp_db.get_subject_by_id(subj_id)
    assert subj["preparation_percentage"] > 40.0
    assert subj["estimated_remaining_hours"] < 8.0
