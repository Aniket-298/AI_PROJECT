"""Study Sessions Feedback Component for AI Study Planner."""

import streamlit as st
import pandas as pd
from datetime import date, datetime

from database.db import Database
from agent.agent_controller import StudyPlannerAgentController


def render_session_manager(controller: StudyPlannerAgentController, db: Database):
    st.markdown("## ⏱️ Study Session Tracker & Feedback Engine")
    st.markdown(
        "<p style='color: #94a3b8; margin-top: -12px;'>Log study execution, report missed or partial sessions, and trigger automatic agent replanning.</p>",
        unsafe_allow_html=True,
    )

    all_sessions = db.get_sessions()

    if not all_sessions:
        st.info("No study sessions scheduled. Generate a plan first in the **AI Study Planner**.")
        return

    # Filter selector
    filter_col1, filter_col2 = st.columns([2, 2])
    with filter_col1:
        status_filter = st.selectbox(
            "Filter by Session Status",
            options=["Pending Only", "Today's Sessions", "All Sessions", "Completed", "Missed"],
            index=0,
        )

    today_str = date.today().strftime("%Y-%m-%d")

    if status_filter == "Pending Only":
        display_sessions = [s for s in all_sessions if s["status"] == "pending"]
    elif status_filter == "Today's Sessions":
        display_sessions = [s for s in all_sessions if s["session_date"] == today_str]
    elif status_filter == "Completed":
        display_sessions = [s for s in all_sessions if s["status"] == "completed"]
    elif status_filter == "Missed":
        display_sessions = [s for s in all_sessions if s["status"] == "missed"]
    else:
        display_sessions = all_sessions

    st.markdown(f"Showing **{len(display_sessions)}** study sessions:")

    if not display_sessions:
        st.info(f"No sessions match the selected filter '{status_filter}'.")
        return

    for session in display_sessions:
        s_id = session["id"]
        status = session["status"]
        badge_class = f"badge-{status}"

        with st.expander(
            f"📅 {session['session_date']} | ⏰ {session['start_time']} - {session['end_time']} | 📖 {session['subject_name']} [{status.upper()}]",
            expanded=(status == "pending" and session["session_date"] == today_str),
        ):
            c1, c2 = st.columns([3, 2])
            with c1:
                st.markdown(
                    f"""
                    - **Subject:** {session['subject_name']}
                    - **Planned Duration:** {session['planned_duration_minutes']} minutes ({session['session_type'].capitalize()})
                    - **Current Status:** <span class='badge {badge_class}'>{status.upper()}</span>
                    - **Actual Duration Studied:** {session.get('actual_duration_minutes', 0)} minutes
                    - **Current Notes:** {session.get('notes', 'None')}
                    """,
                    unsafe_allow_html=True,
                )

            with c2:
                st.markdown("#### 📝 Submit Execution Feedback")
                with st.form(f"feedback_form_{s_id}"):
                    action = st.radio(
                        "Outcome:",
                        options=["Completed", "Missed", "Partially Completed"],
                        horizontal=True,
                        key=f"act_{s_id}",
                    )
                    actual_mins = st.number_input(
                        "Actual Studied Minutes",
                        min_value=0,
                        max_value=180,
                        value=session["planned_duration_minutes"] if action == "Completed" else 25 if action == "Partially Completed" else 0,
                        key=f"mins_{s_id}",
                    )
                    notes = st.text_input("Session Notes / Reflections", placeholder="e.g. Completed Chapter 3 problems", key=f"notes_{s_id}")
                    auto_replan = st.checkbox("Auto-Replan Remaining Schedule", value=True, key=f"replan_{s_id}")

                    submit_fb = st.form_submit_button("Submit Feedback & Update Agent", type="primary")

                    if submit_fb:
                        status_map = {
                            "Completed": "completed",
                            "Missed": "missed",
                            "Partially Completed": "partially_completed",
                        }
                        chosen_status = status_map[action]

                        try:
                            result = controller.handle_session_feedback(
                                session_id=s_id,
                                status=chosen_status,
                                actual_duration_minutes=actual_mins,
                                notes=notes,
                                auto_replan=auto_replan,
                            )
                            st.success(result.message)
                            if result.requires_replanning:
                                st.info("🔄 Schedule automatically adapted to reflect updated workload.")
                            st.rerun()
                        except Exception as e:
                            st.error(f"Error submitting feedback: {str(e)}")
