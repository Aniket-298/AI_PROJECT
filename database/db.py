"""Database management module for AI Study Planner Agent.
Provides connection handling, schema initialization, and parameterized CRUD operations.
"""

import os
import sqlite3
from datetime import datetime, date
from typing import List, Dict, Any, Optional

DEFAULT_DB_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "study_planner.db")
SCHEMA_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "schema.sql")

DAYS_OF_WEEK = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]


class Database:
    def __init__(self, db_path: str = DEFAULT_DB_PATH):
        self.db_path = db_path
        os.makedirs(os.path.dirname(self.db_path), exist_ok=True)
        self.init_db()

    def get_connection(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON;")
        return conn

    def init_db(self):
        """Initialize tables and default data if not already existing."""
        with open(SCHEMA_PATH, "r", encoding="utf-8") as f:
            schema_sql = f.read()

        with self.get_connection() as conn:
            conn.executescript(schema_sql)
            # Ensure student record exists
            cursor = conn.cursor()
            cursor.execute("SELECT COUNT(*) FROM students")
            if cursor.fetchone()[0] == 0:
                cursor.execute(
                    "INSERT INTO students (name, target_daily_hours, session_duration_minutes, break_duration_minutes) VALUES (?, ?, ?, ?)",
                    ("Student", 4.0, 50, 10),
                )

            # Ensure default availability exists for Monday-Sunday
            cursor.execute("SELECT COUNT(*) FROM study_availability")
            if cursor.fetchone()[0] == 0:
                for idx, day_name in enumerate(DAYS_OF_WEEK):
                    cursor.execute(
                        """INSERT INTO study_availability 
                           (day_of_week, day_name, start_time, end_time, available_hours, is_enabled)
                           VALUES (?, ?, ?, ?, ?, ?)""",
                        (idx, day_name, "09:00", "13:00", 4.0, 1),
                    )
            conn.commit()

    # ---------------- Student Methods ----------------
    def get_student_settings(self) -> Dict[str, Any]:
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM students ORDER BY id LIMIT 1")
            row = cursor.fetchone()
            return dict(row) if row else {}

    def update_student_settings(self, name: str, target_daily_hours: float, session_duration: int, break_duration: int):
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                """UPDATE students 
                   SET name = ?, target_daily_hours = ?, session_duration_minutes = ?, break_duration_minutes = ?
                   WHERE id = 1""",
                (name, target_daily_hours, session_duration, break_duration),
            )
            conn.commit()

    # ---------------- Subject Methods ----------------
    def add_subject(self, name: str, exam_date: str, difficulty: int, preparation_percentage: float, estimated_remaining_hours: float) -> int:
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                """INSERT INTO subjects (name, exam_date, difficulty, preparation_percentage, estimated_remaining_hours)
                   VALUES (?, ?, ?, ?, ?)""",
                (name.strip(), exam_date, difficulty, preparation_percentage, estimated_remaining_hours),
            )
            conn.commit()
            return cursor.lastrowid

    def update_subject(self, subject_id: int, name: str, exam_date: str, difficulty: int, preparation_percentage: float, estimated_remaining_hours: float, is_completed: int = 0) -> bool:
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                """UPDATE subjects
                   SET name = ?, exam_date = ?, difficulty = ?, preparation_percentage = ?,
                       estimated_remaining_hours = ?, is_completed = ?, updated_at = CURRENT_TIMESTAMP
                   WHERE id = ?""",
                (name.strip(), exam_date, difficulty, preparation_percentage, estimated_remaining_hours, is_completed, subject_id),
            )
            conn.commit()
            return cursor.rowcount > 0

    def delete_subject(self, subject_id: int) -> bool:
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("DELETE FROM subjects WHERE id = ?", (subject_id,))
            conn.commit()
            return cursor.rowcount > 0

    def get_all_subjects(self, include_inactive: bool = False) -> List[Dict[str, Any]]:
        with self.get_connection() as conn:
            cursor = conn.cursor()
            if include_inactive:
                cursor.execute("SELECT * FROM subjects ORDER BY exam_date ASC, difficulty DESC")
            else:
                cursor.execute("SELECT * FROM subjects WHERE is_active = 1 ORDER BY exam_date ASC, difficulty DESC")
            return [dict(row) for row in cursor.fetchall()]

    def get_subject_by_id(self, subject_id: int) -> Optional[Dict[str, Any]]:
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM subjects WHERE id = ?", (subject_id,))
            row = cursor.fetchone()
            return dict(row) if row else None

    # ---------------- Availability Methods ----------------
    def get_all_availability(self) -> List[Dict[str, Any]]:
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM study_availability ORDER BY day_of_week ASC")
            return [dict(row) for row in cursor.fetchall()]

    def update_day_availability(self, day_of_week: int, start_time: str, end_time: str, available_hours: float, is_enabled: int = 1):
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                """UPDATE study_availability
                   SET start_time = ?, end_time = ?, available_hours = ?, is_enabled = ?
                   WHERE day_of_week = ?""",
                (start_time, end_time, available_hours, is_enabled, day_of_week),
            )
            conn.commit()

    # ---------------- Study Session Methods ----------------
    def create_study_session(self, subject_id: int, session_date: str, start_time: str, end_time: str,
                             planned_duration_minutes: int, session_type: str = "standard", notes: str = "") -> int:
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                """INSERT INTO study_sessions 
                   (subject_id, session_date, start_time, end_time, planned_duration_minutes, actual_duration_minutes, session_type, status, notes)
                   VALUES (?, ?, ?, ?, ?, ?, ?, 'pending', ?)""",
                (subject_id, session_date, start_time, end_time, planned_duration_minutes, 0, session_type, notes),
            )
            conn.commit()
            return cursor.lastrowid

    def clear_pending_sessions_from(self, start_date: str):
        """Clears pending sessions starting from a given date (for timetable regeneration)."""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                "DELETE FROM study_sessions WHERE session_date >= ? AND status = 'pending'",
                (start_date,),
            )
            conn.commit()

    def get_sessions(self, start_date: Optional[str] = None, end_date: Optional[str] = None, status: Optional[str] = None) -> List[Dict[str, Any]]:
        with self.get_connection() as conn:
            cursor = conn.cursor()
            query = """
                SELECT s.*, sub.name as subject_name, sub.exam_date, sub.difficulty
                FROM study_sessions s
                JOIN subjects sub ON s.subject_id = sub.id
                WHERE 1=1
            """
            params = []
            if start_date:
                query += " AND s.session_date >= ?"
                params.append(start_date)
            if end_date:
                query += " AND s.session_date <= ?"
                params.append(end_date)
            if status:
                query += " AND s.status = ?"
                params.append(status)
            query += " ORDER BY s.session_date ASC, s.start_time ASC"
            cursor.execute(query, params)
            return [dict(row) for row in cursor.fetchall()]

    def update_session_status(self, session_id: int, status: str, actual_duration_minutes: int, notes: str = "") -> bool:
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                """UPDATE study_sessions
                   SET status = ?, actual_duration_minutes = ?, notes = ?, updated_at = CURRENT_TIMESTAMP
                   WHERE id = ?""",
                (status, actual_duration_minutes, notes, session_id),
            )
            conn.commit()
            return cursor.rowcount > 0

    def get_session_by_id(self, session_id: int) -> Optional[Dict[str, Any]]:
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                """SELECT s.*, sub.name as subject_name, sub.preparation_percentage, sub.estimated_remaining_hours
                   FROM study_sessions s
                   JOIN subjects sub ON s.subject_id = sub.id
                   WHERE s.id = ?""",
                (session_id,),
            )
            row = cursor.fetchone()
            return dict(row) if row else None

    # ---------------- Agent Decision Methods ----------------
    def save_agent_decisions(self, decisions: List[Dict[str, Any]]):
        with self.get_connection() as conn:
            cursor = conn.cursor()
            # Clear old decisions and insert fresh calculations
            cursor.execute("DELETE FROM agent_decisions")
            for d in decisions:
                cursor.execute(
                    """INSERT INTO agent_decisions
                       (subject_id, priority_score, priority_category, urgency_score, weakness_score, difficulty_score, recommended_hours, reasons, academic_risks)
                       VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                    (
                        d["subject_id"],
                        d["priority_score"],
                        d["priority_category"],
                        d["urgency_score"],
                        d["weakness_score"],
                        d["difficulty_score"],
                        d["recommended_hours"],
                        d["reasons"],
                        d.get("academic_risks", ""),
                    ),
                )
            conn.commit()

    def get_latest_agent_decisions(self) -> List[Dict[str, Any]]:
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                """SELECT d.*, s.name as subject_name, s.exam_date, s.difficulty, s.preparation_percentage
                   FROM agent_decisions d
                   JOIN subjects s ON d.subject_id = s.id
                   ORDER BY d.priority_score DESC"""
            )
            return [dict(row) for row in cursor.fetchall()]

    # ---------------- Progress Methods ----------------
    def record_progress(self, subject_id: int, log_date: str, completed_hours: float, preparation_percentage: float, delta_prep: float = 0.0):
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                """INSERT INTO study_progress (subject_id, log_date, completed_hours, preparation_percentage, delta_prep)
                   VALUES (?, ?, ?, ?, ?)""",
                (subject_id, log_date, completed_hours, preparation_percentage, delta_prep),
            )
            conn.commit()

    def get_progress_history(self, subject_id: Optional[int] = None) -> List[Dict[str, Any]]:
        with self.get_connection() as conn:
            cursor = conn.cursor()
            query = """
                SELECT p.*, s.name as subject_name
                FROM study_progress p
                JOIN subjects s ON p.subject_id = s.id
                WHERE 1=1
            """
            params = []
            if subject_id:
                query += " AND p.subject_id = ?"
                params.append(subject_id)
            query += " ORDER BY p.log_date ASC, p.logged_at ASC"
            cursor.execute(query, params)
            return [dict(row) for row in cursor.fetchall()]

    # ---------------- Reset / Demo Methods ----------------
    def reset_database(self):
        """Clears all dynamic data (subjects, sessions, decisions, progress) and resets students & availability to defaults."""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("DELETE FROM study_progress")
            cursor.execute("DELETE FROM agent_decisions")
            cursor.execute("DELETE FROM study_sessions")
            cursor.execute("DELETE FROM subjects")
            cursor.execute("DELETE FROM sqlite_sequence WHERE name IN ('subjects', 'study_sessions', 'agent_decisions', 'study_progress')")
            conn.commit()


# Singleton instance helper
_db_instance: Optional[Database] = None

def get_db(db_path: str = DEFAULT_DB_PATH) -> Database:
    global _db_instance
    if _db_instance is None or _db_instance.db_path != db_path:
        _db_instance = Database(db_path)
    return _db_instance
