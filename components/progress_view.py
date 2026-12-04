"""Progress and Analytics Component for AI Study Planner."""

import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from datetime import date, datetime

from database.db import Database
from agent.agent_controller import StudyPlannerAgentController
from utils.date_utils import format_countdown


def render_progress_view(controller: StudyPlannerAgentController, db: Database):
    st.markdown("## 📈 Performance Analytics & Progress Monitoring")
    st.markdown(
        "<p style='color: #94a3b8; margin-top: -12px;'>Visual tracking of study discipline, completion velocity, and readiness trajectories.</p>",
        unsafe_allow_html=True,
    )

    state = controller.get_agent_state()
    perception = state["perception"]
    subjects = perception.all_subjects
    sessions = db.get_sessions()
    progress_history = db.get_progress_history()

    if not subjects:
        st.info("No subjects found. Add subjects in **Subject Management**.")
        return

    # Row 1: Overall Gauge & Sessions Breakdown
    col_gauge, col_pie = st.columns([1, 1])

    with col_gauge:
        avg_prep = (
            sum(s.preparation_percentage for s in subjects) / len(subjects) if subjects else 0.0
        )
        fig_gauge = go.Figure(
            go.Indicator(
                mode="gauge+number+delta",
                value=avg_prep,
                title={"text": "Overall Syllabus Mastery", "font": {"color": "#f8fafc", "size": 18}},
                number={"suffix": "%", "font": {"color": "#f8fafc", "size": 36}},
                gauge={
                    "axis": {"range": [0, 100], "tickcolor": "#94a3b8"},
                    "bar": {"color": "#38bdf8"},
                    "steps": [
                        {"range": [0, 40], "color": "rgba(244, 63, 94, 0.3)"},
                        {"range": [40, 75], "color": "rgba(245, 158, 11, 0.3)"},
                        {"range": [75, 100], "color": "rgba(16, 185, 129, 0.3)"},
                    ],
                    "threshold": {
                        "line": {"color": "#10b981", "width": 4},
                        "thickness": 0.75,
                        "value": 80,
                    },
                },
            )
        )
        fig_gauge.update_layout(
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            height=280,
            margin=dict(l=20, r=20, t=40, b=20),
        )
        st.plotly_chart(fig_gauge, use_container_width=True)

    with col_pie:
        summary = perception.sessions_summary
        pie_data = pd.DataFrame([
            {"Status": "Completed", "Count": summary["completed"], "Color": "#10b981"},
            {"Status": "Pending", "Count": summary["pending"], "Color": "#38bdf8"},
            {"Status": "Missed", "Count": summary["missed"], "Color": "#f43f5e"},
            {"Status": "Partial", "Count": summary["partially_completed"], "Color": "#f59e0b"},
        ])
        pie_data = pie_data[pie_data["Count"] > 0]

        if not pie_data.empty:
            fig_pie = px.pie(
                pie_data,
                names="Status",
                values="Count",
                title="Session Execution Distribution",
                hole=0.45,
                color="Status",
                color_discrete_map={
                    "Completed": "#10b981",
                    "Pending": "#38bdf8",
                    "Missed": "#f43f5e",
                    "Partial": "#f59e0b",
                },
            )
            fig_pie.update_layout(
                paper_bgcolor="rgba(0,0,0,0)",
                plot_bgcolor="rgba(0,0,0,0)",
                font=dict(color="#f8fafc"),
                height=280,
                margin=dict(l=20, r=20, t=40, b=20),
            )
            st.plotly_chart(fig_pie, use_container_width=True)
        else:
            st.info("No session execution data yet. Complete or record sessions to see distribution.")

    st.markdown("<br>", unsafe_allow_html=True)

    # Row 2: Subject-wise Readiness & Countdown
    c_sub1, c_sub2 = st.columns([3, 2])
    with c_sub1:
        st.markdown("### 📊 Subject-Wise Preparation Progress")
        df_sub = pd.DataFrame([
            {
                "Subject": s.name,
                "Preparation (%)": s.preparation_percentage,
                "Remaining Hours": s.estimated_remaining_hours,
            }
            for s in sorted(subjects, key=lambda x: x.preparation_percentage, reverse=True)
        ])
        fig_bars = px.bar(
            df_sub,
            x="Subject",
            y="Preparation (%)",
            color="Preparation (%)",
            color_continuous_scale=["#f43f5e", "#f59e0b", "#10b981"],
            range_y=[0, 100],
            text="Preparation (%)",
        )
        fig_bars.update_layout(
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            font=dict(color="#f8fafc"),
            height=300,
            margin=dict(l=20, r=20, t=20, b=20),
            coloraxis_showscale=False,
        )
        fig_bars.update_traces(texttemplate="%{text:.0f}%", textposition="outside")
        st.plotly_chart(fig_bars, use_container_width=True)

    with c_sub2:
        st.markdown("### ⏳ Examination Proximity")
        countdown_items = []
        for s in sorted(subjects, key=lambda x: x.days_until_exam):
            countdown_items.append({
                "Subject": s.name,
                "Exam Date": s.exam_date,
                "Countdown": format_countdown(s.days_until_exam),
                "Difficulty": f"{s.difficulty}/10",
            })
        st.dataframe(pd.DataFrame(countdown_items), hide_index=True, use_container_width=True)

    # Row 3: Study Hours by Date & Progress Log
    st.markdown("### 📅 Planned vs Executed Study Hours")
    if sessions:
        df_ses = pd.DataFrame(sessions)
        daily_hours = df_ses.groupby("session_date")["planned_duration_minutes"].sum().reset_index()
        daily_hours["Hours"] = round(daily_hours["planned_duration_minutes"] / 60.0, 1)

        fig_daily = px.bar(
            daily_hours,
            x="session_date",
            y="Hours",
            title="Daily Study Load (Hours)",
            labels={"session_date": "Date", "Hours": "Planned Hours"},
            color="Hours",
            color_continuous_scale="Blues",
        )
        fig_daily.update_layout(
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            font=dict(color="#f8fafc"),
            height=280,
            margin=dict(l=20, r=20, t=30, b=20),
            coloraxis_showscale=False,
        )
        st.plotly_chart(fig_daily, use_container_width=True)

    # Progress History Log
    st.markdown("### 📜 Verified Study Progress Log")
    if progress_history:
        df_p = pd.DataFrame(progress_history)
        st.dataframe(
            df_p[["log_date", "subject_name", "completed_hours", "preparation_percentage", "delta_prep", "logged_at"]],
            hide_index=True,
            use_container_width=True,
        )
    else:
        st.info("No progress records logged yet. Complete study sessions in **Study Sessions** to generate audit logs.")
