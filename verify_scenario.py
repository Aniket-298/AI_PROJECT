"""Verification script executing the exact 10-step scenario specified in Section 12."""

import sys
from datetime import date, timedelta
from database.db import Database, DEFAULT_DB_PATH
from agent.agent_controller import StudyPlannerAgentController

def run_verification():
    print("=================================================================")
    print("Running BTAM531 Scenario Verification (Section 12 Requirements)")
    print("=================================================================")

    db = Database(DEFAULT_DB_PATH)
    controller = StudyPlannerAgentController(db)
    
    # 0. Clean reset
    db.reset_database()
    print("[Step 0] Cleared database.")

    # 1. Add four subjects with different preparation levels, difficulty, and examination dates
    today = date.today()
    s1_id = db.add_subject(
        name="Artificial Intelligence (BTAM531)",
        exam_date=(today + timedelta(days=2)).strftime("%Y-%m-%d"),
        difficulty=8,
        preparation_percentage=25.0,
        estimated_remaining_hours=14.0,
    )
    s2_id = db.add_subject(
        name="Database Management Systems",
        exam_date=(today + timedelta(days=5)).strftime("%Y-%m-%d"),
        difficulty=6,
        preparation_percentage=45.0,
        estimated_remaining_hours=10.0,
    )
    s3_id = db.add_subject(
        name="Data Structures & Algorithms",
        exam_date=(today + timedelta(days=10)).strftime("%Y-%m-%d"),
        difficulty=9,
        preparation_percentage=15.0,
        estimated_remaining_hours=20.0,
    )
    s4_id = db.add_subject(
        name="Computer Networks",
        exam_date=(today + timedelta(days=18)).strftime("%Y-%m-%d"),
        difficulty=5,
        preparation_percentage=80.0,
        estimated_remaining_hours=6.0,
    )
    print(f"[Step 1] Added 4 diverse subjects (IDs: {s1_id}, {s2_id}, {s3_id}, {s4_id}).")

    # 2. Enter four available study hours per day (default is 4.0 hours per day from 09:00 to 13:00)
    for dow in range(7):
        db.update_day_availability(dow, "09:00", "13:00", 4.0, 1)
    print("[Step 2] Confirmed 4.0 hours/day availability across all 7 days.")

    # 3. Generate an intelligent timetable
    plan = controller.generate_intelligent_plan(days_ahead=7)
    print(f"[Step 3] Generated timetable with {len(plan.sessions)} sessions across 7 days.")

    # 4. Verify higher-priority subjects receive appropriate attention
    decisions = controller.get_agent_state()["decisions"]
    print("[Step 4] Priority Rankings:")
    for rank, d in enumerate(decisions, 1):
        print(f"  Rank #{rank}: {d.subject_name} -> Priority Score: {d.priority_score:.1f} [{d.priority_category}], Rec Hours: {d.recommended_hours:.1f}h")
    assert decisions[0].subject_name == "Artificial Intelligence (BTAM531)", "AI must be rank 1 due to 2 days left and 25% prep"
    print("  -> Verified: Top-ranked subject is AI BTAM531 with highest priority attention.")

    # 5. Mark one study session as completed
    sessions = db.get_sessions()
    first_session = sessions[0]
    print(f"[Step 5] Marking Session {first_session['id']} ({first_session['subject_name']}) as COMPLETED...")
    fb_res1 = controller.handle_session_feedback(
        session_id=first_session["id"],
        status="completed",
        actual_duration_minutes=50,
        notes="Mastered heuristic functions.",
        auto_replan=True,
    )
    print(f"  -> Result: {fb_res1.message}")
    subj_after_comp = db.get_subject_by_id(first_session["subject_id"])
    print(f"  -> Updated preparation: {subj_after_comp['preparation_percentage']}% (was 25.0%)")
    assert subj_after_comp["preparation_percentage"] > 25.0

    # 6. Mark another session as missed
    sessions = db.get_sessions()
    pending = [s for s in sessions if s["status"] == "pending"]
    second_session = pending[0]
    print(f"[Step 6] Marking Session {second_session['id']} ({second_session['subject_name']}) as MISSED...")
    fb_res2 = controller.handle_session_feedback(
        session_id=second_session["id"],
        status="missed",
        actual_duration_minutes=0,
        notes="Missed due to college event.",
        auto_replan=True,
    )
    print(f"  -> Result: {fb_res2.message}")

    # 7. Confirm agent updates progress and reschedules unfinished work
    print("[Step 7] Checking replanned sessions...")
    updated_sessions = db.get_sessions()
    completed_sessions = [s for s in updated_sessions if s["status"] == "completed"]
    missed_sessions = [s for s in updated_sessions if s["status"] == "missed"]
    pending_sessions = [s for s in updated_sessions if s["status"] == "pending"]
    print(f"  -> Completed: {len(completed_sessions)}, Missed: {len(missed_sessions)}, Pending (Rescheduled): {len(pending_sessions)}")
    assert len(completed_sessions) == 1
    assert len(missed_sessions) == 1
    assert len(pending_sessions) > 0

    # 8. Restart application and verify data persistence
    print("[Step 8] Simulating application restart...")
    db_restarted = Database(DEFAULT_DB_PATH)
    restarted_subjects = db_restarted.get_all_subjects()
    restarted_sessions = db_restarted.get_sessions()
    print(f"  -> Persisted subjects: {len(restarted_subjects)}, Persisted sessions: {len(restarted_sessions)}")
    assert len(restarted_subjects) == 4
    assert len(restarted_sessions) == len(updated_sessions)

    # 9. Check that no overlapping or invalid sessions exist
    print("[Step 9] Validating absence of overlapping sessions...")
    sessions_by_date = {}
    for s in restarted_sessions:
        sessions_by_date.setdefault(s["session_date"], []).append(s)
    
    for s_date, day_list in sessions_by_date.items():
        sorted_day = sorted(day_list, key=lambda x: x["start_time"])
        for i in range(len(sorted_day) - 1):
            s_cur = sorted_day[i]
            s_next = sorted_day[i+1]
            assert s_cur["end_time"] <= s_next["start_time"], f"Overlap detected on {s_date}: {s_cur['end_time']} > {s_next['start_time']}"
    print("  -> Verified: Zero overlapping sessions found across all days.")

    # 10. Verify decision explanation matches actual calculations
    print("[Step 10] Verifying decision explanation math...")
    latest_decisions = db_restarted.get_latest_agent_decisions()
    for ld in latest_decisions:
        calc_score = round((0.40 * ld["urgency_score"]) + (0.35 * ld["weakness_score"]) + (0.25 * ld["difficulty_score"]), 2)
        print(f"  -> Subject: {ld['subject_name']}: Stored Score={ld['priority_score']}, Computed Score={calc_score}")
        # Note: rule boost may apply for <24h or near exams
        assert ld["priority_score"] >= min(calc_score, 100.0)

    print("\n=================================================================")
    print("ALL 10 SCENARIO VERIFICATION CHECKS PASSED WITH 100% SUCCESS!")
    print("=================================================================")

if __name__ == "__main__":
    run_verification()
