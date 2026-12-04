"""Feedback Module for AI Study Planner Agent.
Handles student session execution feedback (completed, missed, partially completed),
updates subject preparation progress, and manages replanning requirements.
"""

from dataclasses import dataclass
from datetime import date
from typing import Dict, Any, Optional

from database.db import Database, get_db


@dataclass
class FeedbackResult:
    session_id: int
    status: str
    actual_duration_minutes: int
    subject_id: int
    subject_name: str
    prep_delta: float
    hours_studied: float
    requires_replanning: bool
    message: str


class FeedbackModule:
    """Processes session feedback and triggers agent adaptation."""

    def __init__(self, db: Optional[Database] = None):
        self.db = db or get_db()

    def process_feedback(
        self,
        session_id: int,
        status: str,
        actual_duration_minutes: int,
        notes: str = "",
    ) -> FeedbackResult:
        """Processes user feedback for a study session.
        
        Args:
            session_id: ID of the study session.
            status: 'completed', 'missed', or 'partially_completed'.
            actual_duration_minutes: Duration student actually studied.
            notes: Optional reflection notes from student.
        """
        session = self.db.get_session_by_id(session_id)
        if not session:
            raise ValueError(f"Study session with ID {session_id} not found.")

        subject_id = session["subject_id"]
        subject = self.db.get_subject_by_id(subject_id)
        if not subject:
            raise ValueError(f"Subject with ID {subject_id} not found.")

        planned_mins = session["planned_duration_minutes"]
        subject_name = subject["name"]
        current_prep = float(subject["preparation_percentage"])
        current_est_hours = float(subject["estimated_remaining_hours"])

        prep_delta = 0.0
        hours_studied = 0.0
        requires_replanning = False
        message = ""

        if status == "completed":
            # If actual duration was 0, default to planned duration
            duration = actual_duration_minutes if actual_duration_minutes > 0 else planned_mins
            hours_studied = round(duration / 60.0, 2)

            # Advance preparation percentage: each hour of study contributes towards remaining weakness
            # Realistic formula: delta = min(15.0, (hours_studied / max(2.0, current_est_hours)) * (100 - current_prep))
            # or a steady +3% to +5% per hour studied
            remaining_weakness = 100.0 - current_prep
            if remaining_weakness > 0:
                prep_delta = round(min(12.0, max(2.0, (hours_studied / max(1.0, current_est_hours)) * 25.0)), 1)
            else:
                prep_delta = 0.0

            new_prep = min(100.0, round(current_prep + prep_delta, 1))
            new_est_hours = max(0.0, round(current_est_hours - hours_studied, 2))

            # Update DB session & subject
            self.db.update_session_status(session_id, "completed", duration, notes)
            self.db.update_subject(
                subject_id=subject_id,
                name=subject["name"],
                exam_date=subject["exam_date"],
                difficulty=subject["difficulty"],
                preparation_percentage=new_prep,
                estimated_remaining_hours=new_est_hours,
                is_completed=1 if new_prep >= 100.0 else subject["is_completed"],
            )

            # Record progress log
            self.db.record_progress(
                subject_id=subject_id,
                log_date=session["session_date"],
                completed_hours=hours_studied,
                preparation_percentage=new_prep,
                delta_prep=prep_delta,
            )

            message = (
                f"Great job! Completed {duration} mins for '{subject_name}'. "
                f"Preparation increased by +{prep_delta}% (now {new_prep}%)."
            )
            # Replan if subject preparation reached 100% or estimated hours finished
            if new_est_hours == 0 or new_prep >= 100.0:
                requires_replanning = True

        elif status == "missed":
            # Session was missed: study work was NOT completed!
            self.db.update_session_status(session_id, "missed", 0, notes or "Session missed by student.")
            # Unfinished work remains in estimated_remaining_hours
            requires_replanning = True
            message = (
                f"Session for '{subject_name}' marked as missed. "
                "The agent will automatically recalculate priorities and reallocate the pending workload."
            )

        elif status == "partially_completed":
            duration = max(5, actual_duration_minutes)
            hours_studied = round(duration / 60.0, 2)
            uncompleted_mins = max(0, planned_mins - duration)

            # Advance partial prep
            remaining_weakness = 100.0 - current_prep
            if remaining_weakness > 0:
                prep_delta = round(min(8.0, max(1.0, (hours_studied / max(1.0, current_est_hours)) * 18.0)), 1)
            new_prep = min(100.0, round(current_prep + prep_delta, 1))
            new_est_hours = max(0.0, round(current_est_hours - hours_studied, 2))

            self.db.update_session_status(session_id, "partially_completed", duration, notes)
            self.db.update_subject(
                subject_id=subject_id,
                name=subject["name"],
                exam_date=subject["exam_date"],
                difficulty=subject["difficulty"],
                preparation_percentage=new_prep,
                estimated_remaining_hours=new_est_hours,
                is_completed=subject["is_completed"],
            )

            self.db.record_progress(
                subject_id=subject_id,
                log_date=session["session_date"],
                completed_hours=hours_studied,
                preparation_percentage=new_prep,
                delta_prep=prep_delta,
            )

            requires_replanning = True
            message = (
                f"Recorded partial completion ({duration}/{planned_mins} mins) for '{subject_name}'. "
                f"Preparation +{prep_delta}%. The remaining {uncompleted_mins} mins will be replanned into upcoming slots."
            )

        return FeedbackResult(
            session_id=session_id,
            status=status,
            actual_duration_minutes=actual_duration_minutes,
            subject_id=subject_id,
            subject_name=subject_name,
            prep_delta=prep_delta,
            hours_studied=hours_studied,
            requires_replanning=requires_replanning,
            message=message,
        )
