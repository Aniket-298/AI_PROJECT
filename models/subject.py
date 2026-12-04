"""Domain models for AI Study Planner Agent."""

from dataclasses import dataclass, field
from datetime import date, datetime
from typing import Optional, List


@dataclass
class Subject:
    id: Optional[int]
    name: str
    exam_date: str  # YYYY-MM-DD
    difficulty: int  # 1 to 10
    preparation_percentage: float  # 0.0 to 100.0
    estimated_remaining_hours: float
    is_active: bool = True
    is_completed: bool = False
    created_at: Optional[str] = None
    updated_at: Optional[str] = None

    @property
    def normalized_difficulty(self) -> float:
        """Normalized difficulty on a 0-100 scale."""
        return max(0.0, min(100.0, (self.difficulty / 10.0) * 100.0))

    @property
    def preparation_weakness(self) -> float:
        """Preparation weakness on a 0-100 scale (100 - prep%)."""
        return max(0.0, min(100.0, 100.0 - self.preparation_percentage))

    @property
    def days_until_exam(self) -> int:
        """Days remaining until the examination date relative to today."""
        target_date = datetime.strptime(self.exam_date, "%Y-%m-%d").date()
        today = date.today()
        return (target_date - today).days

    @property
    def is_overdue(self) -> bool:
        return self.days_until_exam < 0

    @property
    def is_today(self) -> bool:
        return self.days_until_exam == 0

    @property
    def is_tomorrow(self) -> bool:
        return self.days_until_exam == 1

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "name": self.name,
            "exam_date": self.exam_date,
            "difficulty": self.difficulty,
            "preparation_percentage": self.preparation_percentage,
            "estimated_remaining_hours": self.estimated_remaining_hours,
            "is_active": self.is_active,
            "is_completed": self.is_completed,
            "days_until_exam": self.days_until_exam,
            "is_overdue": self.is_overdue,
        }


@dataclass
class StudySession:
    id: Optional[int]
    subject_id: int
    session_date: str  # YYYY-MM-DD
    start_time: str  # HH:MM
    end_time: str  # HH:MM
    planned_duration_minutes: int
    actual_duration_minutes: int = 0
    session_type: str = "standard"  # 'standard', 'revision', 'break'
    status: str = "pending"  # 'pending', 'completed', 'missed', 'partially_completed'
    notes: Optional[str] = ""
    subject_name: Optional[str] = None


@dataclass
class AgentDecision:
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


@dataclass
class StudentProfile:
    id: int
    name: str
    target_daily_hours: float
    session_duration_minutes: int
    break_duration_minutes: int
