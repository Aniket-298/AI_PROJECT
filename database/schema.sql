-- Database Schema for AI Study Planner Agent
-- SQLite compatible

PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS students (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL DEFAULT 'Student',
    target_daily_hours REAL NOT NULL DEFAULT 4.0,
    session_duration_minutes INTEGER NOT NULL DEFAULT 50,
    break_duration_minutes INTEGER NOT NULL DEFAULT 10,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS subjects (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL UNIQUE,
    exam_date DATE NOT NULL,
    difficulty INTEGER NOT NULL CHECK(difficulty BETWEEN 1 AND 10),
    preparation_percentage REAL NOT NULL CHECK(preparation_percentage BETWEEN 0 AND 100),
    estimated_remaining_hours REAL NOT NULL DEFAULT 10.0,
    is_active INTEGER NOT NULL DEFAULT 1,
    is_completed INTEGER NOT NULL DEFAULT 0,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS study_availability (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    day_of_week INTEGER NOT NULL UNIQUE CHECK(day_of_week BETWEEN 0 AND 6),
    day_name TEXT NOT NULL,
    start_time TEXT NOT NULL DEFAULT '09:00',
    end_time TEXT NOT NULL DEFAULT '13:00',
    available_hours REAL NOT NULL DEFAULT 4.0,
    is_enabled INTEGER NOT NULL DEFAULT 1
);

CREATE TABLE IF NOT EXISTS study_sessions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    subject_id INTEGER NOT NULL,
    session_date DATE NOT NULL,
    start_time TEXT NOT NULL,
    end_time TEXT NOT NULL,
    planned_duration_minutes INTEGER NOT NULL,
    actual_duration_minutes INTEGER DEFAULT 0,
    session_type TEXT NOT NULL CHECK(session_type IN ('standard', 'revision', 'break')),
    status TEXT NOT NULL CHECK(status IN ('pending', 'completed', 'missed', 'partially_completed')) DEFAULT 'pending',
    notes TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (subject_id) REFERENCES subjects(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS agent_decisions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    subject_id INTEGER NOT NULL,
    priority_score REAL NOT NULL,
    priority_category TEXT NOT NULL CHECK(priority_category IN ('Critical', 'High', 'Medium', 'Low')),
    urgency_score REAL NOT NULL,
    weakness_score REAL NOT NULL,
    difficulty_score REAL NOT NULL,
    recommended_hours REAL NOT NULL,
    reasons TEXT NOT NULL,
    academic_risks TEXT,
    decision_timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (subject_id) REFERENCES subjects(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS study_progress (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    subject_id INTEGER NOT NULL,
    log_date DATE NOT NULL,
    completed_hours REAL NOT NULL DEFAULT 0.0,
    preparation_percentage REAL NOT NULL,
    delta_prep REAL DEFAULT 0.0,
    logged_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (subject_id) REFERENCES subjects(id) ON DELETE CASCADE
);
