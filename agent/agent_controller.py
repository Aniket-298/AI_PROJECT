"""Agent Controller Module for AI Study Planner.
Serves as the central coordinator of the Goal-Based Intelligent Agent:
Perceives environment -> Decides priorities -> Schedules greedily -> Adapts via feedback.
"""

from datetime import date, datetime
from typing import Dict, Any, List, Optional

from database.db import Database, get_db
from agent.perception import PerceptionModule, PerceptionState
from agent.decision_engine import DecisionEngine, SubjectDecision
from agent.scheduler import GreedyScheduler, ScheduleResult
from agent.feedback import FeedbackModule, FeedbackResult
from agent.recommendations import RecommendationEngine


class StudyPlannerAgentController:
    """Central intelligent agent controller."""

    def __init__(self, db: Optional[Database] = None):
        self.db = db or get_db()
        self.perception_module = PerceptionModule(self.db)
        self.decision_engine = DecisionEngine()
        self.scheduler = GreedyScheduler()
        self.feedback_module = FeedbackModule(self.db)
        self.recommendation_engine = RecommendationEngine()

    def get_agent_state(self, reference_date: Optional[date] = None) -> Dict[str, Any]:
        """Runs perception and decision evaluation, returning current state without mutating timetable."""
        if reference_date is None:
            reference_date = date.today()

        perception = self.perception_module.perceive(reference_date)
        total_avail = perception.total_weekly_available_hours
        decisions = self.decision_engine.evaluate_and_rank_all(
            subjects=perception.all_subjects,
            total_available_hours=total_avail,
            reference_date=reference_date,
        )
        recommendations = self.recommendation_engine.generate_recommendations(perception, decisions)

        return {
            "perception": perception,
            "decisions": decisions,
            "recommendations": recommendations,
        }

    def generate_intelligent_plan(
        self,
        days_ahead: int = 7,
        reference_date: Optional[date] = None,
    ) -> ScheduleResult:
        """Full plan generation:
        1. Perceive environment
        2. Compute priority scores and rank subjects
        3. Persist decisions to database
        4. Run greedy scheduling
        5. Persist timetable sessions to database
        """
        if reference_date is None:
            reference_date = date.today()

        perception = self.perception_module.perceive(reference_date)

        # Update scheduler parameters from student settings if available
        settings = perception.student_settings
        if settings:
            self.scheduler.session_duration_minutes = settings.get("session_duration_minutes", 50)
            self.scheduler.break_duration_minutes = settings.get("break_duration_minutes", 10)

        # 2. Decision making
        decisions = self.decision_engine.evaluate_and_rank_all(
            subjects=perception.all_subjects,
            total_available_hours=perception.total_weekly_available_hours,
            reference_date=reference_date,
        )

        # 3. Persist decisions
        db_decisions = [d.to_dict() for d in decisions]
        self.db.save_agent_decisions(db_decisions)

        # 4. Schedule greedily, avoiding already completed/missed session time windows
        all_existing_sessions = self.db.get_sessions()
        schedule_result = self.scheduler.schedule(
            ranked_decisions=decisions,
            weekly_availability=perception.weekly_availability,
            days_ahead=days_ahead,
            reference_date=reference_date,
            existing_sessions=all_existing_sessions,
        )

        # 5. Clear only FUTURE pending sessions and write new sessions
        ref_date_str = reference_date.strftime("%Y-%m-%d")
        self.db.clear_pending_sessions_from(ref_date_str)

        for s in schedule_result.sessions:
            self.db.create_study_session(
                subject_id=s.subject_id,
                session_date=s.session_date,
                start_time=s.start_time,
                end_time=s.end_time,
                planned_duration_minutes=s.planned_duration_minutes,
                session_type=s.session_type,
                notes=s.notes or "",
            )

        return schedule_result

    def handle_session_feedback(
        self,
        session_id: int,
        status: str,
        actual_duration_minutes: int,
        notes: str = "",
        auto_replan: bool = True,
    ) -> FeedbackResult:
        """Processes session completion/missed/partial feedback and replans if needed."""
        result = self.feedback_module.process_feedback(
            session_id=session_id,
            status=status,
            actual_duration_minutes=actual_duration_minutes,
            notes=notes,
        )

        if result.requires_replanning and auto_replan:
            # Trigger automatic replanning from today onward
            self.generate_intelligent_plan(days_ahead=7, reference_date=date.today())

        return result
