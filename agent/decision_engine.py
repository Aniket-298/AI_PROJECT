"""Decision-Making Engine for AI Study Planner Agent.
Implements rule-based reasoning and weighted priority scoring to evaluate subjects,
identify academic risks, and determine optimal time allocations.
"""

from dataclasses import dataclass, field
from datetime import date, datetime
from typing import List, Dict, Any, Optional

from models.subject import Subject
from utils.calculations import (
    calculate_urgency_score,
    calculate_weakness_score,
    calculate_difficulty_score,
    calculate_priority_score,
    determine_priority_category,
)


@dataclass
class SubjectDecision:
    subject_id: int
    subject_name: str
    priority_score: float
    priority_category: str  # 'Critical', 'High', 'Medium', 'Low'
    urgency_score: float
    weakness_score: float
    difficulty_score: float
    recommended_hours: float
    reasons: List[str] = field(default_factory=list)
    academic_risks: List[str] = field(default_factory=list)
    days_until_exam: int = 0
    preparation_percentage: float = 0.0
    difficulty_raw: int = 1
    estimated_remaining_hours: float = 0.0
    is_eligible_for_scheduling: bool = True

    def to_dict(self) -> Dict[str, Any]:
        return {
            "subject_id": self.subject_id,
            "subject_name": self.subject_name,
            "priority_score": self.priority_score,
            "priority_category": self.priority_category,
            "urgency_score": self.urgency_score,
            "weakness_score": self.weakness_score,
            "difficulty_score": self.difficulty_score,
            "recommended_hours": round(self.recommended_hours, 2),
            "reasons": "; ".join(self.reasons),
            "academic_risks": "; ".join(self.academic_risks),
            "days_until_exam": self.days_until_exam,
            "preparation_percentage": self.preparation_percentage,
            "difficulty_raw": self.difficulty_raw,
            "estimated_remaining_hours": self.estimated_remaining_hours,
            "is_eligible_for_scheduling": self.is_eligible_for_scheduling,
        }


class DecisionEngine:
    """Intelligent rule-based and multi-criteria decision engine."""

    def __init__(self, w_urgency: float = 0.40, w_weakness: float = 0.35, w_difficulty: float = 0.25):
        self.w_urgency = w_urgency
        self.w_weakness = w_weakness
        self.w_difficulty = w_difficulty

    def evaluate_subject(self, subject: Subject, reference_date: Optional[date] = None) -> SubjectDecision:
        """Evaluates an individual subject using rule-based reasoning and priority formula."""
        if reference_date is None:
            reference_date = date.today()

        exam_date = datetime.strptime(subject.exam_date, "%Y-%m-%d").date()
        days_until_exam = (exam_date - reference_date).days

        urgency = calculate_urgency_score(days_until_exam)
        weakness = calculate_weakness_score(subject.preparation_percentage)
        difficulty_score = calculate_difficulty_score(subject.difficulty)

        reasons: List[str] = []
        risks: List[str] = []
        is_eligible = True

        # Rule 1: Completed examinations
        if subject.is_completed:
            reasons.append("Subject examination is marked as completed; no future study required.")
            return SubjectDecision(
                subject_id=subject.id or 0,
                subject_name=subject.name,
                priority_score=0.0,
                priority_category="Low",
                urgency_score=0.0,
                weakness_score=weakness,
                difficulty_score=difficulty_score,
                recommended_hours=0.0,
                reasons=reasons,
                academic_risks=["Examination already completed."],
                days_until_exam=days_until_exam,
                preparation_percentage=subject.preparation_percentage,
                difficulty_raw=subject.difficulty,
                estimated_remaining_hours=0.0,
                is_eligible_for_scheduling=False,
            )

        # Rule 2: Overdue examinations
        if days_until_exam < 0:
            reasons.append(f"Examination date was {abs(days_until_exam)} days ago (overdue).")
            risks.append(f"CRITICAL: Examination deadline ({subject.exam_date}) has passed.")
            return SubjectDecision(
                subject_id=subject.id or 0,
                subject_name=subject.name,
                priority_score=0.0,
                priority_category="Low",
                urgency_score=0.0,
                weakness_score=weakness,
                difficulty_score=difficulty_score,
                recommended_hours=0.0,
                reasons=reasons,
                academic_risks=risks,
                days_until_exam=days_until_exam,
                preparation_percentage=subject.preparation_percentage,
                difficulty_raw=subject.difficulty,
                estimated_remaining_hours=subject.estimated_remaining_hours,
                is_eligible_for_scheduling=False,
            )

        # Base Priority Score calculation
        base_priority = calculate_priority_score(
            urgency, weakness, difficulty_score, self.w_urgency, self.w_weakness, self.w_difficulty
        )

        # Rule 3: Examination within 24 hours (today or tomorrow)
        if days_until_exam == 0:
            urgency = 100.0
            reasons.append("URGENT: Examination is scheduled for TODAY! Maximum urgency applied.")
            risks.append("Immediate examination today; critical need for final revision.")
            # Boost score to reflect extreme deadline pressure
            base_priority = max(base_priority, 95.0)
        elif days_until_exam == 1:
            reasons.append("HIGH ALERT: Examination is tomorrow (<24-48 hours away).")
            if subject.preparation_percentage < 60.0:
                risks.append("Imminent examination tomorrow with incomplete preparation.")
            base_priority = max(base_priority, 85.0)

        # Rule 4: Weak preparation threshold (<30%)
        if subject.preparation_percentage < 30.0:
            risks.append(f"Severe preparation deficit: Only {subject.preparation_percentage:.0f}% completed.")
            reasons.append("Flagged for weak preparation (<30%). Needs foundational study.")

        # Rule 5: High difficulty warning
        if subject.difficulty >= 8:
            risks.append(f"Challenging subject difficulty level ({subject.difficulty}/10).")
            reasons.append(f"High conceptual difficulty ({subject.difficulty}/10) requires focused blocks.")

        # Rule 6: High preparation tapering (>85%)
        # Avoid allocating excessive time if prep is already high, unless exam is within 2 days
        if subject.preparation_percentage >= 85.0:
            if days_until_exam > 2:
                reasons.append("Preparation is already well advanced (>=85%); prioritizing revision/maintenance.")
                # Dampen priority slightly to prevent monopolizing hours from struggling subjects
                base_priority = min(base_priority, 65.0)
            else:
                reasons.append("Preparation is strong; final pre-exam brush-up recommended.")

        category = determine_priority_category(base_priority, days_until_exam, subject.preparation_percentage)

        # Document component contributions
        reasons.append(
            f"Formula breakdown: 40% Urgency ({urgency:.1f}) + 35% Weakness ({weakness:.1f}) + 25% Difficulty ({difficulty_score:.1f}) = {base_priority:.1f}"
        )

        return SubjectDecision(
            subject_id=subject.id or 0,
            subject_name=subject.name,
            priority_score=round(base_priority, 2),
            priority_category=category,
            urgency_score=round(urgency, 2),
            weakness_score=round(weakness, 2),
            difficulty_score=round(difficulty_score, 2),
            recommended_hours=0.0,  # Will be allocated in allocate_study_hours
            reasons=reasons,
            academic_risks=risks,
            days_until_exam=days_until_exam,
            preparation_percentage=subject.preparation_percentage,
            difficulty_raw=subject.difficulty,
            estimated_remaining_hours=subject.estimated_remaining_hours,
            is_eligible_for_scheduling=is_eligible,
        )

    def evaluate_and_rank_all(
        self,
        subjects: List[Subject],
        total_available_hours: float,
        reference_date: Optional[date] = None,
    ) -> List[SubjectDecision]:
        """Evaluates all subjects, ranks them in descending order of priority,
        and calculates recommended study hours based on normalized priority weights.
        """
        if reference_date is None:
            reference_date = date.today()

        decisions = [self.evaluate_subject(s, reference_date) for s in subjects]

        # Filter eligible subjects for time allocation
        eligible = [d for d in decisions if d.is_eligible_for_scheduling and d.priority_score > 0]
        ineligible = [d for d in decisions if not d.is_eligible_for_scheduling or d.priority_score == 0]

        # Rank eligible subjects strictly by priority_score descending, then urgency, then weakness
        eligible.sort(
            key=lambda d: (d.priority_score, d.urgency_score, d.weakness_score),
            reverse=True,
        )

        # Allocate recommended hours proportionally
        total_priority_weight = sum(d.priority_score for d in eligible)

        if total_priority_weight > 0 and total_available_hours > 0:
            for d in eligible:
                # Proportional share of available hours based on priority
                weight_ratio = d.priority_score / total_priority_weight
                allocated = weight_ratio * total_available_hours

                # Cannot recommend more hours than the subject's remaining estimated hours (unless 0 remaining, min 0.5h revision)
                capped_hours = min(allocated, max(0.5, d.estimated_remaining_hours))
                d.recommended_hours = round(capped_hours, 2)
        else:
            for d in eligible:
                d.recommended_hours = 0.0

        return eligible + ineligible
