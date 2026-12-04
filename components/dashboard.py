"""Dashboard Component for AI Study Planner."""

import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from datetime import date, datetime

from database.db import Database
from agent.agent_controller import StudyPlannerAgentController
from utils.date_utils import format_countdown


def render_dashboard(controller: StudyPlannerAgentController, db: Database):
    st.markdown("## 📊 Academic Command Center")
    st.markdown(
        "<p style='color: #94a3b8; margin-top: -12px;'>Real-time situational awareness, preparation metrics, and today's intelligent study plan.</p>",
        unsafe_allow_html=True,
    )

    state = controller.get_agent_state()
    perception = state["perception"]
    decisions = state["decisions"]
    recommendations = state["recommendations"]

    # Key Metrics Bar
    total_subjects = len(perception.all_subjects)
    active_subjects = len(perception.active_subjects)

    if total_subjects > 0:
        overall_prep = round(
            sum(s.preparation_percentage for s in perception.all_subjects) / total_subjects, 1
        )
    else:
        overall_prep = 0.0

    today_str = date.today().strftime("%Y-%m-%d")
    today_sessions = [s for s in perception.today_sessions if s["session_date"] == today_str]
    today_study_hours = round(sum(s["planned_duration_minutes"] for s in today_sessions) / 60.0, 1)

    completed_count = perception.sessions_summary.get("completed", 0)
    pending_count = perception.sessions_summary.get("pending", 0)
    missed_count = perception.sessions_summary.get("missed", 0)

    # Metric Cards Row
    m1, m2, m3, m4, m5, m6 = st.columns(6)
    with m1:
        st.markdown(
            f"""<div class='agent-metric-card'>
                <div class='agent-metric-title'>Active Subjects</div>
                <div class='agent-metric-value'>{active_subjects}</div>
                <small style='color: #94a3b8;'>Total: {total_subjects}</small>
            </div>""",
            unsafe_allow_html=True,
        )
    with m2:
        prep_color = "#10b981" if overall_prep >= 75 else "#f59e0b" if overall_prep >= 45 else "#f43f5e"
        st.markdown(
            f"""<div class='agent-metric-card'>
                <div class='agent-metric-title'>Overall Prep</div>
                <div class='agent-metric-value' style='color: {prep_color};'>{overall_prep}%</div>
                <small style='color: #94a3b8;'>Readiness Score</small>
            </div>""",
            unsafe_allow_html=True,
        )
    with m3:
        st.markdown(
            f"""<div class='agent-metric-card'>
                <div class='agent-metric-title'>Today's Target</div>
                <div class='agent-metric-value' style='color: #38bdf8;'>{today_study_hours}h</div>
                <small style='color: #94a3b8;'>{len(today_sessions)} sessions</small>
            </div>""",
            unsafe_allow_html=True,
        )
    with m4:
        st.markdown(
            f"""<div class='agent-metric-card'>
                <div class='agent-metric-title'>Completed</div>
                <div class='agent-metric-value' style='color: #10b981;'>{completed_count}</div>
                <small style='color: #94a3b8;'>Finished sessions</small>
            </div>""",
            unsafe_allow_html=True,
        )
    with m5:
        st.markdown(
            f"""<div class='agent-metric-card'>
                <div class='agent-metric-title'>Pending</div>
                <div class='agent-metric-value' style='color: #38bdf8;'>{pending_count}</div>
                <small style='color: #94a3b8;'>Upcoming slots</small>
            </div>""",
            unsafe_allow_html=True,
        )
    with m6:
        st.markdown(
            f"""<div class='agent-metric-card'>
                <div class='agent-metric-title'>Missed</div>
                <div class='agent-metric-value' style='color: #f43f5e;'>{missed_count}</div>
                <small style='color: #94a3b8;'>Reallocated by AI</small>
            </div>""",
            unsafe_allow_html=True,
        )

    st.markdown("<br>", unsafe_allow_html=True)

    # Agent Recommendations Callout Section
    st.markdown("### 🤖 Intelligent Agent Recommendations")
    if recommendations:
        for r in recommendations[:4]:  # Show top 4
            t = r.get("type", "info")
            if t == "danger":
                st.error(f"**{r['title']}** — {r['message']}")
            elif t == "warning":
                st.warning(f"**{r['title']}** — {r['message']}")
            elif t == "success":
                st.success(f"**{r['title']}** — {r['message']}")
            else:
                st.info(f"**{r['title']}** — {r['message']}")
    else:
        st.info("No urgent alerts. Maintain your planned timetable.")

    col_left, col_right = st.columns([3, 2])

    with col_left:
        st.markdown("### 📅 Today's Study Timetable")
        if not today_sessions:
            st.info("No study sessions scheduled for today. Head to the **AI Study Planner** to generate an optimized schedule.")
        else:
            for s in today_sessions:
                status = s["status"]
                badge_class = f"badge-{status}"
                st_type = s["session_type"].capitalize()

                st.markdown(
                    f"""<div class='session-card'>
                        <div style='display: flex; justify-content: space-between; align-items: center;'>
                            <strong style='font-size: 1.05rem; color: #f8fafc;'>{s['start_time']} - {s['end_time']} ({s['planned_duration_minutes']}m)</strong>
                            <span class='badge {badge_class}'>{status.upper()}</span>
                        </div>
                        <div style='margin-top: 6px; font-weight: 600; color: #38bdf8;'>
                            {s['subject_name']} <span style='font-size: 0.8rem; color: #94a3b8;'>[{st_type}]</span>
                        </div>
                        <div style='font-size: 0.85rem; color: #cbd5e1; margin-top: 4px;'>{s['notes']}</div>
                    </div>""",
                    unsafe_allow_html=True,
                )

    with col_right:
        st.markdown("### 📈 Subject Readiness")
        if perception.all_subjects:
            df_prep = pd.DataFrame([
                {
                    "Subject": s.name,
                    "Preparation (%)": s.preparation_percentage,
                    "Difficulty": s.difficulty,
                }
                for s in perception.all_subjects
            ])
            fig = px.bar(
                df_prep,
                x="Preparation (%)",
                y="Subject",
                orientation="h",
                text="Preparation (%)",
                color="Preparation (%)",
                color_continuous_scale=["#f43f5e", "#f59e0b", "#10b981"],
                range_x=[0, 100],
            )
            fig.update_layout(
                paper_bgcolor="rgba(0,0,0,0)",
                plot_bgcolor="rgba(0,0,0,0)",
                font=dict(color="#f8fafc"),
                margin=dict(l=10, r=10, t=10, b=10),
                height=260,
                coloraxis_showscale=False,
            )
            fig.update_traces(texttemplate="%{text:.0f}%", textposition="inside")
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("No subjects enrolled. Add subjects in **Subject Management**.")

        # Upcoming Exams quick table
        st.markdown("### ⏳ Upcoming Deadlines")
        if perception.all_subjects:
            deadlines = []
            for s in sorted(perception.all_subjects, key=lambda x: x.days_until_exam):
                deadlines.append({
                    "Subject": s.name,
                    "Exam Date": s.exam_date,
                    "Status": format_countdown(s.days_until_exam),
                    "Difficulty": f"{s.difficulty}/10",
                })
            st.dataframe(pd.DataFrame(deadlines), hide_index=True, use_container_width=True)
        else:
            st.write("No deadlines to show.")
