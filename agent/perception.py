"""Perception Module for AI Study Planner Agent.
Collects and structures environmental information regarding student settings,
subject readiness, upcoming deadlines, and study session history.
"""

from dataclasses import dataclass, field
from datetime import date, datetime
from typing import List, Dict, Any, Optional

from database.db import Database, get_db
from models.subject import Subject


@dataclass
class PerceptionState:
    reference_date: date
    student_settings: Dict[str, Any]
    all_subjects: List[Subject]
    active_subjects: List[Subject]
    completed_subjects: List[Subject]
    overdue_subjects: List[Subject]
    weekly_availability: List[Dict[str, Any]]
    available_hours_by_day: Dict[int, float]  # 0=Mon..6=Sun
    total_weekly_available_hours: float
    total_remaining_study_hours: float
    sessions_summary: Dict[str, int]
    today_sessions: List[Dict[str, Any]]
    pending_sessions: List[Dict[str, Any]]


class PerceptionModule:
    """Perceives the agent's environment from the SQLite database."""

    def __init__(self, db: Optional[Database] = None):
        self.db = db or get_db()

    def perceive(self, reference_date: Optional[date] = None) -> PerceptionState:
        """Collects environmental data and builds a structured PerceptionState."""
        if reference_date is None:
            reference_date = date.today()

        student_settings = self.db.get_student_settings()
        raw_subjects = self.db.get_all_subjects(include_inactive=True)

        subjects: List[Subject] = []
        active_subjects: List[Subject] = []
        completed_subjects: List[Subject] = []
        overdue_subjects: List[Subject] = []

        total_remaining_hours = 0.0

        for s in raw_subjects:
            exam_d = datetime.strptime(s["exam_date"], "%Y-%m-%d").date()
            days_left = (exam_d - reference_date).days

            subj = Subject(
                id=s["id"],
                name=s["name"],
                exam_date=s["exam_date"],
                difficulty=s["difficulty"],
                preparation_percentage=float(s["preparation_percentage"]),
                estimated_remaining_hours=float(s["estimated_remaining_hours"]),
                is_active=bool(s["is_active"]),
                is_completed=bool(s["is_completed"]),
                created_at=s.get("created_at"),
                updated_at=s.get("updated_at"),
            )
            subjects.append(subj)

            if subj.is_completed:
                completed_subjects.append(subj)
            elif days_left < 0:
                overdue_subjects.append(subj)
            elif subj.is_active:
                active_subjects.append(subj)
                total_remaining_hours += subj.estimated_remaining_hours

        # Availability
        raw_avail = self.db.get_all_availability()
        available_hours_by_day: Dict[int, float] = {}
        total_weekly_avail = 0.0

        for a in raw_avail:
            day_idx = a["day_of_week"]
            hrs = float(a["available_hours"]) if a.get("is_enabled", 1) else 0.0
            available_hours_by_day[day_idx] = hrs
            total_weekly_avail += hrs

        # Sessions
        ref_date_str = reference_date.strftime("%Y-%m-%d")
        all_sessions = self.db.get_sessions()
        today_sessions = [s for s in all_sessions if s["session_date"] == ref_date_str]
        pending_sessions = [s for s in all_sessions if s["status"] == "pending"]

        sessions_summary = {
            "total": len(all_sessions),
            "completed": sum(1 for s in all_sessions if s["status"] == "completed"),
            "missed": sum(1 for s in all_sessions if s["status"] == "missed"),
            "partially_completed": sum(1 for s in all_sessions if s["status"] == "partially_completed"),
            "pending": len(pending_sessions),
        }

        return PerceptionState(
            reference_date=reference_date,
            student_settings=student_settings,
            all_subjects=subjects,
            active_subjects=active_subjects,
            completed_subjects=completed_subjects,
            overdue_subjects=overdue_subjects,
            weekly_availability=raw_avail,
            available_hours_by_day=available_hours_by_day,
            total_weekly_available_hours=total_weekly_avail,
            total_remaining_study_hours=round(total_remaining_hours, 2),
            sessions_summary=sessions_summary,
            today_sessions=today_sessions,
            pending_sessions=pending_sessions,
        )
