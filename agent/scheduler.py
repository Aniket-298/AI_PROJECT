"""Greedy Scheduling Module for AI Study Planner Agent.
Constructs optimized daily and weekly study timetables using a greedy heuristic,
respecting student time windows, breaks, examination deadlines, and priority rankings.
"""

from dataclasses import dataclass, field
from datetime import date, datetime, timedelta, time
from typing import List, Dict, Any, Optional, Tuple

from agent.decision_engine import SubjectDecision
from models.subject import StudySession


@dataclass
class TimeSlot:
    session_date: date
    start_time: str  # HH:MM
    end_time: str  # HH:MM
    duration_minutes: int
    is_break: bool = False


@dataclass
class ScheduleResult:
    sessions: List[StudySession]
    total_study_minutes: int
    total_break_minutes: int
    days_scheduled: int
    subject_hours_allocated: Dict[str, float]
    explanations: List[str]
    unmet_demands: List[str]


class GreedyScheduler:
    """Greedy priority-based scheduler."""

    def __init__(
        self,
        session_duration_minutes: int = 50,
        break_duration_minutes: int = 10,
        revision_duration_minutes: int = 30,
    ):
        self.session_duration_minutes = session_duration_minutes
        self.break_duration_minutes = break_duration_minutes
        self.revision_duration_minutes = revision_duration_minutes

    def _generate_day_slots(
        self,
        day_date: date,
        start_time_str: str,
        end_time_str: str,
        available_hours: float,
    ) -> List[TimeSlot]:
        """Divides a day's time window into study and break slots."""
        slots: List[TimeSlot] = []
        try:
            cur_time = datetime.strptime(start_time_str, "%H:%M")
            end_time = datetime.strptime(end_time_str, "%H:%M")
        except ValueError:
            return slots

        max_minutes = int(available_hours * 60)
        accumulated_study_mins = 0

        while True:
            # Check if there is enough time for at least a standard session or revision session
            remaining_window_mins = (end_time - cur_time).total_seconds() / 60
            if remaining_window_mins < self.revision_duration_minutes:
                break
            if accumulated_study_mins >= max_minutes:
                break

            study_duration = self.session_duration_minutes
            if remaining_window_mins < self.session_duration_minutes:
                study_duration = self.revision_duration_minutes

            if accumulated_study_mins + study_duration > max_minutes:
                study_duration = max_minutes - accumulated_study_mins
                if study_duration < 20:  # Skip tiny fragments
                    break

            slot_start_str = cur_time.strftime("%H:%M")
            cur_time += timedelta(minutes=study_duration)
            slot_end_str = cur_time.strftime("%H:%M")

            slots.append(
                TimeSlot(
                    session_date=day_date,
                    start_time=slot_start_str,
                    end_time=slot_end_str,
                    duration_minutes=study_duration,
                    is_break=False,
                )
            )
            accumulated_study_mins += study_duration

            # Add break slot if there is room before the end window
            if (end_time - cur_time).total_seconds() / 60 >= self.break_duration_minutes:
                break_start_str = cur_time.strftime("%H:%M")
                cur_time += timedelta(minutes=self.break_duration_minutes)
                break_end_str = cur_time.strftime("%H:%M")
                slots.append(
                    TimeSlot(
                        session_date=day_date,
                        start_time=break_start_str,
                        end_time=break_end_str,
                        duration_minutes=self.break_duration_minutes,
                        is_break=True,
                    )
                )

        return slots

    def schedule(
        self,
        ranked_decisions: List[SubjectDecision],
        weekly_availability: List[Dict[str, Any]],
        days_ahead: int = 7,
        reference_date: Optional[date] = None,
        existing_sessions: Optional[List[Dict[str, Any]]] = None,
    ) -> ScheduleResult:
        """Executes greedy schedule generation over the planning horizon."""
        if reference_date is None:
            reference_date = date.today()

        existing_non_pending = [
            s for s in (existing_sessions or [])
            if s.get("status") in ("completed", "missed", "partially_completed")
        ]

        # Map day of week (0=Mon..6=Sun) to availability record
        avail_map = {a["day_of_week"]: a for a in weekly_availability}

        # Track remaining required minutes per subject
        remaining_minutes: Dict[int, float] = {}
        for d in ranked_decisions:
            if d.is_eligible_for_scheduling and d.priority_score > 0:
                # Use recommended hours if allocated, else remaining hours
                hrs = d.recommended_hours if d.recommended_hours > 0 else d.estimated_remaining_hours
                remaining_minutes[d.subject_id] = hrs * 60.0

        scheduled_sessions: List[StudySession] = []
        subject_hours_allocated: Dict[str, float] = {d.subject_name: 0.0 for d in ranked_decisions}
        explanations: List[str] = []
        unmet_demands: List[str] = []

        total_study_minutes = 0
        total_break_minutes = 0
        last_allocated_subject_id: Optional[int] = None

        for day_offset in range(days_ahead):
            current_day = reference_date + timedelta(days=day_offset)
            dow = current_day.weekday()
            avail = avail_map.get(dow)

            if not avail or not avail.get("is_enabled", 1) or float(avail.get("available_hours", 0)) <= 0:
                continue

            day_slots = self._generate_day_slots(
                day_date=current_day,
                start_time_str=avail.get("start_time", "09:00"),
                end_time_str=avail.get("end_time", "13:00"),
                available_hours=float(avail.get("available_hours", 4.0)),
            )

            current_day_str = current_day.strftime("%Y-%m-%d")

            for slot in day_slots:
                if slot.is_break:
                    total_break_minutes += slot.duration_minutes
                    continue

                # Check if this slot conflicts with an already recorded non-pending session
                is_slot_occupied = False
                for ex in existing_non_pending:
                    if ex["session_date"] == current_day_str:
                        if slot.start_time < ex["end_time"] and ex["start_time"] < slot.end_time:
                            is_slot_occupied = True
                            break
                if is_slot_occupied:
                    continue

                # Filter subjects eligible for this specific day:
                # Rule: Do not schedule for a subject if the exam is already on or before this day.
                # If exam is tomorrow relative to current_day, it's final revision.
                candidate_subjects: List[SubjectDecision] = []
                for d in ranked_decisions:
                    if not d.is_eligible_for_scheduling or d.priority_score <= 0:
                        continue
                    if remaining_minutes.get(d.subject_id, 0) <= 0:
                        continue

                    # Calculate days from current_day to exam
                    exam_d = datetime.strptime(
                        # We stored days_until_exam from reference_date, let's calculate exact delta
                        datetime.fromordinal(reference_date.toordinal() + d.days_until_exam).strftime("%Y-%m-%d"),
                        "%Y-%m-%d",
                    ).date()
                    delta_days = (exam_d - current_day).days

                    # Exam must be in the future (strictly > 0 days away from study session date)
                    if delta_days > 0:
                        candidate_subjects.append(d)

                if not candidate_subjects:
                    # No active candidate subjects with remaining work for this day
                    continue

                # Greedy choice: Pick the highest priority candidate subject
                # If top candidate is the same as last slot and there is another candidate with high/medium priority,
                # interleave to avoid cognitive fatigue (interleaving heuristic)
                chosen_d = candidate_subjects[0]
                if (
                    last_allocated_subject_id == chosen_d.subject_id
                    and len(candidate_subjects) > 1
                    and candidate_subjects[1].priority_score >= 40.0
                ):
                    chosen_d = candidate_subjects[1]

                session_type = "revision" if chosen_d.days_until_exam <= 2 else "standard"

                scheduled_sessions.append(
                    StudySession(
                        id=None,
                        subject_id=chosen_d.subject_id,
                        session_date=current_day.strftime("%Y-%m-%d"),
                        start_time=slot.start_time,
                        end_time=slot.end_time,
                        planned_duration_minutes=slot.duration_minutes,
                        actual_duration_minutes=0,
                        session_type=session_type,
                        status="pending",
                        notes=f"Greedy allocation: Priority {chosen_d.priority_score:.1f} ({chosen_d.priority_category}).",
                        subject_name=chosen_d.subject_name,
                    )
                )

                remaining_minutes[chosen_d.subject_id] -= slot.duration_minutes
                subject_hours_allocated[chosen_d.subject_name] += round(slot.duration_minutes / 60.0, 2)
                total_study_minutes += slot.duration_minutes
                last_allocated_subject_id = chosen_d.subject_id

        # Analyze unmet demands
        for d in ranked_decisions:
            if d.is_eligible_for_scheduling and d.priority_score > 0:
                rem = remaining_minutes.get(d.subject_id, 0)
                if rem > 30:  # More than 30 minutes unfulfilled
                    unmet_demands.append(
                        f"Subject '{d.subject_name}' has {round(rem / 60.0, 1)}h of unallocated study demand due to student availability constraints."
                    )
                explanations.append(
                    f"Allocated {subject_hours_allocated.get(d.subject_name, 0.0):.1f}h to '{d.subject_name}' (Priority {d.priority_score:.1f}, {d.priority_category})."
                )

        return ScheduleResult(
            sessions=scheduled_sessions,
            total_study_minutes=total_study_minutes,
            total_break_minutes=total_break_minutes,
            days_scheduled=days_ahead,
            subject_hours_allocated=subject_hours_allocated,
            explanations=explanations,
            unmet_demands=unmet_demands,
        )
