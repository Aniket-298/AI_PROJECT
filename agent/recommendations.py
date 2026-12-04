"""Recommendation Module for AI Study Planner Agent.
Generates dynamic, rule-based recommendations, study advice, and risk alerts
based on student state, deadlines, preparation levels, and recent feedback.
"""

from typing import List, Dict, Any
from agent.perception import PerceptionState
from agent.decision_engine import SubjectDecision


class RecommendationEngine:
    """Generates context-aware, rule-based recommendations without LLMs."""

    def generate_recommendations(
        self,
        perception: PerceptionState,
        decisions: List[SubjectDecision],
    ) -> List[Dict[str, str]]:
        """Generates dynamic recommendations and risk notices based on agent perception."""
        recommendations: List[Dict[str, str]] = []

        # 1. Immediate Exam Alerts (0-1 days)
        for d in decisions:
            if d.days_until_exam == 0:
                recommendations.append({
                    "type": "danger",
                    "title": f"🚨 Examination Today: {d.subject_name}",
                    "message": f"Your {d.subject_name} examination is TODAY. Focus on high-yield revision and formulas instead of starting complex new topics.",
                })
            elif d.days_until_exam == 1:
                recommendations.append({
                    "type": "warning",
                    "title": f"⚠️ Examination Tomorrow: {d.subject_name}",
                    "message": f"Your {d.subject_name} examination is tomorrow. Dedicate today to summary notes, past questions, and light memory consolidation.",
                })

        # 2. Critical Preparation Deficits (< 35% with exam within 7 days)
        for d in decisions:
            if d.days_until_exam > 1 and d.days_until_exam <= 7 and d.preparation_percentage < 35.0:
                recommendations.append({
                    "type": "danger",
                    "title": f"⚠️ Critical Deficit: {d.subject_name}",
                    "message": f"Your {d.subject_name} preparation is only {d.preparation_percentage:.0f}% with just {d.days_until_exam} days remaining. The agent has granted this subject top priority.",
                })

        # 3. Missed Sessions Alert
        missed_count = perception.sessions_summary.get("missed", 0)
        if missed_count > 0:
            recommendations.append({
                "type": "warning",
                "title": f"🔄 Replanning Notice: {missed_count} Missed Session(s)",
                "message": f"You have missed {missed_count} scheduled session(s). The agent has automatically preserved unfinished workloads and shifted them into upcoming available study slots.",
            })

        # 4. Well-Prepared Subjects (> 80%)
        strong_subjects = [d for d in decisions if d.preparation_percentage >= 80.0 and d.days_until_exam > 2]
        if strong_subjects:
            names = ", ".join(s.subject_name for s in strong_subjects)
            recommendations.append({
                "type": "success",
                "title": "✅ Strong Progress",
                "message": f"Your preparation for {names} is in good shape (>=80%). The agent is allocating lighter revision blocks to maintain mastery while freeing up time for weaker subjects.",
            })

        # 5. Overdue Subjects Notice
        if perception.overdue_subjects:
            overdue_names = ", ".join(s.name for s in perception.overdue_subjects)
            recommendations.append({
                "type": "info",
                "title": "ℹ️ Past Examination Date",
                "message": f"Examination dates for {overdue_names} have passed. Please update their examination dates or mark them as completed in Subject Management.",
            })

        # 6. Study Load and Ergonomics
        total_sched_hrs = perception.total_weekly_available_hours
        if total_sched_hrs > 25:
            recommendations.append({
                "type": "info",
                "title": "💡 High Workload Advisory",
                "message": f"You have planned {total_sched_hrs:.1f} hours of study this week. Remember to take mandatory 10-minute breaks between sessions to maintain focus.",
            })
        elif total_sched_hrs < 10 and perception.total_remaining_study_hours > 20:
            recommendations.append({
                "type": "warning",
                "title": "⏳ Time Deficit Alert",
                "message": f"Your available study time ({total_sched_hrs:.1f}h/week) is lower than total remaining syllabus requirements ({perception.total_remaining_study_hours:.1f}h). Consider adding extra study hours.",
            })

        # Default encouraging recommendation if list is small
        if len(recommendations) < 2:
            recommendations.append({
                "type": "info",
                "title": "🎯 Study Planner Active",
                "message": "The AI Study Planner is actively monitoring your preparation metrics. Stick to your daily slots and log session completion to keep schedules accurate.",
            })

        return recommendations
