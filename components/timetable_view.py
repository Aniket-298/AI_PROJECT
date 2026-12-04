"""Timetable View Component for AI Study Planner."""

import streamlit as st
import pandas as pd
from datetime import date, datetime, timedelta

from database.db import Database, DAYS_OF_WEEK
from agent.agent_controller import StudyPlannerAgentController


def render_timetable_view(controller: StudyPlannerAgentController, db: Database):
    st.markdown("## 🧠 Intelligent AI Study Planner")
    st.markdown(
        "<p style='color: #94a3b8; margin-top: -12px;'>Greedy optimization engine balancing deadlines, weakness, and student availability.</p>",
        unsafe_allow_html=True,
    )

    col_btn, col_horiz, col_dur = st.columns([2, 1, 1])
    with col_btn:
        st.write("")
        generate_clicked = st.button("🚀 Generate Intelligent Study Plan", type="primary", use_container_width=True)
    with col_horiz:
        horizon_days = st.selectbox("Planning Horizon", options=[3, 7, 14], index=1)
    with col_dur:
        session_mins = st.selectbox("Session Duration", options=[30, 45, 50, 60], index=2)

    # Weekly Availability Accordion
    with st.expander("⚙️ Configure Daily Availability Windows (Hours & Timings)", expanded=False):
        st.markdown("Adjust your available study hours for each day of the week:")
        current_avail = db.get_all_availability()

        with st.form("form_availability"):
            avail_cols = st.columns(len(DAYS_OF_WEEK))
            new_avail_data = []

            for idx, a in enumerate(current_avail):
                with avail_cols[idx]:
                    st.markdown(f"**{a['day_name'][:3]}**")
                    is_en = st.checkbox("Active", value=bool(a.get("is_enabled", 1)), key=f"en_{idx}")
                    hrs = st.number_input(
                        "Hours",
                        min_value=0.5,
                        max_value=12.0,
                        value=float(a["available_hours"]),
                        step=0.5,
                        key=f"hrs_{idx}",
                    )
                    start_t = st.text_input("Start", value=a["start_time"], key=f"st_{idx}")
                    end_t = st.text_input("End", value=a["end_time"], key=f"et_{idx}")
                    new_avail_data.append((idx, start_t, end_t, hrs, 1 if is_en else 0))

            save_avail = st.form_submit_button("Save Availability Schedule")
            if save_avail:
                for idx, st_t, end_t, hrs, en in new_avail_data:
                    db.update_day_availability(idx, st_t, end_t, hrs, en)
                st.success("Weekly availability settings saved!")
                st.rerun()

    # Trigger plan generation
    if generate_clicked:
        with st.spinner("AI Agent perceiving environment and executing greedy scheduler..."):
            controller.scheduler.session_duration_minutes = session_mins
            plan_result = controller.generate_intelligent_plan(days_ahead=horizon_days)

            st.success(
                f"✅ Timetable generated! Scheduled {len(plan_result.sessions)} study sessions "
                f"({plan_result.total_study_minutes // 60}h {plan_result.total_study_minutes % 60}m study + "
                f"{plan_result.total_break_minutes}m breaks) over {plan_result.days_scheduled} days."
            )

            if plan_result.unmet_demands:
                for unmet in plan_result.unmet_demands:
                    st.warning(f"⚠️ {unmet}")

    st.markdown("<hr style='border-color: #334155;'>", unsafe_allow_html=True)

    # Display Timetable
    all_sessions = db.get_sessions()

    if not all_sessions:
        st.info("No study sessions generated yet. Click **'Generate Intelligent Study Plan'** above.")
        return

    # Filter Sessions: Today / Week / All
    filter_option = st.radio(
        "View Filter:",
        options=["Next 7 Days", "Today Only", "All Scheduled"],
        horizontal=True,
    )

    today_str = date.today().strftime("%Y-%m-%d")
    week_ahead_str = (date.today() + timedelta(days=7)).strftime("%Y-%m-%d")

    if filter_option == "Today Only":
        filtered_sessions = [s for s in all_sessions if s["session_date"] == today_str]
    elif filter_option == "Next 7 Days":
        filtered_sessions = [s for s in all_sessions if today_str <= s["session_date"] <= week_ahead_str]
    else:
        filtered_sessions = all_sessions

    if not filtered_sessions:
        st.info(f"No sessions match the filter: '{filter_option}'.")
        return

    # Group sessions by date
    sessions_by_date = {}
    for s in filtered_sessions:
        d = s["session_date"]
        if d not in sessions_by_date:
            sessions_by_date[d] = []
        sessions_by_date[d].append(s)

    # Render Day Groups
    for s_date, day_sessions in sorted(sessions_by_date.items()):
        parsed_d = datetime.strptime(s_date, "%Y-%m-%d").date()
        day_name = parsed_d.strftime("%A, %d %B %Y")
        is_today = parsed_d == date.today()

        header_prefix = "📌 TODAY — " if is_today else "🗓️ "
        st.markdown(f"#### {header_prefix}{day_name}")

        cols = st.columns(len(day_sessions) if len(day_sessions) <= 4 else 4)
        for i, session in enumerate(day_sessions):
            col_idx = i % 4
            status = session["status"]
            badge_class = f"badge-{status}"

            with cols[col_idx]:
                st.markdown(
                    f"""<div class='session-card'>
                        <div style='display: flex; justify-content: space-between;'>
                            <span style='font-size: 0.85rem; font-weight: 700; color: #f8fafc;'>{session['start_time']} - {session['end_time']}</span>
                            <span class='badge {badge_class}'>{status[:4].upper()}</span>
                        </div>
                        <div style='font-size: 1rem; font-weight: 600; color: #38bdf8; margin: 4px 0;'>
                            {session['subject_name']}
                        </div>
                        <div style='font-size: 0.75rem; color: #94a3b8;'>
                            Type: <strong>{session['session_type'].capitalize()}</strong> ({session['planned_duration_minutes']}m)
                        </div>
                        <div style='font-size: 0.75rem; color: #cbd5e1; margin-top: 4px;'>
                            {session.get('notes', '')}
                        </div>
                    </div>""",
                    unsafe_allow_html=True,
                )
        st.markdown("<br>", unsafe_allow_html=True)
