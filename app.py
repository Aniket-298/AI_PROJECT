"""AI Study Planner Agent - Main Streamlit Application
Course: BTAM531 – Artificial Intelligence
Goal-Based Intelligent Agent using Rule-Based Reasoning and Greedy Scheduling.
"""

import os
import streamlit as st
from datetime import date

from database.db import get_db, Database
from agent.agent_controller import StudyPlannerAgentController
from components.dashboard import render_dashboard
from components.subject_manager import render_subject_manager
from components.timetable_view import render_timetable_view
from components.session_manager import render_session_manager
from components.progress_view import render_progress_view
from components.decision_view import render_decision_view

# Streamlit Page Configuration
st.set_page_config(
    page_title="AI Study Planner Agent | BTAM531",
    page_icon="🎓",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Load custom CSS
css_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets", "style.css")
if os.path.exists(css_path):
    with open(css_path, "r", encoding="utf-8") as f:
        st.markdown(f"<style>{f.read()}</style>", unsafe_allow_html=True)

# Initialize Database and Controller
@st.cache_resource
def init_agent():
    db = get_db()
    controller = StudyPlannerAgentController(db)
    return db, controller

db, controller = init_agent()

# Sidebar Navigation & Student Controls
with st.sidebar:
    st.markdown(
        """
        <div style='text-align: center; padding: 10px 0;'>
            <h2 style='margin: 0; color: #38bdf8;'>🎓 AI Study Planner</h2>
            <p style='color: #94a3b8; font-size: 0.85rem; margin-top: 4px;'>BTAM531 Practical Assignment</p>
        </div>
        """,
        unsafe_allow_html=True,
    )
    st.markdown("<hr style='border-color: #334155; margin-top: 0;'>", unsafe_allow_html=True)

    # Navigation Menu
    page = st.radio(
        "Navigation",
        options=[
            "📊 Dashboard",
            "📚 Subject Management",
            "🧠 AI Study Planner",
            "⏱️ Study Sessions",
            "📈 Progress and Analytics",
            "🔍 Agent Decision Explanation",
        ],
        index=0,
    )

    st.markdown("<hr style='border-color: #334155;'>", unsafe_allow_html=True)

    # Student Profile Quick Settings
    st.markdown("### 👤 Student Settings")
    student_settings = db.get_student_settings()
    current_name = student_settings.get("name", "Student")
    current_target = float(student_settings.get("target_daily_hours", 4.0))

    with st.expander("Edit Daily Target Hours", expanded=False):
        new_name = st.text_input("Name", value=current_name)
        new_target = st.number_input(
            "Daily Study Target (Hours)",
            min_value=1.0,
            max_value=14.0,
            value=current_target,
            step=0.5,
        )
        if st.button("Update Profile"):
            db.update_student_settings(
                name=new_name,
                target_daily_hours=new_target,
                session_duration=student_settings.get("session_duration_minutes", 50),
                break_duration=student_settings.get("break_duration_minutes", 10),
            )
            st.success("Profile updated!")
            st.rerun()

    st.markdown(
        """
        <div style='background: #1e293b; padding: 12px; border-radius: 8px; border: 1px solid #334155; font-size: 0.8rem; color: #94a3b8; margin-top: 20px;'>
            <strong>AI Architecture:</strong> Goal-Based Agent<br>
            <strong>Scheduling:</strong> Greedy Heuristic<br>
            <strong>Decision Logic:</strong> Multi-Criteria Rules<br>
            <strong>Storage:</strong> SQLite Local Persistent
        </div>
        """,
        unsafe_allow_html=True,
    )

# Render Selected View
if page == "📊 Dashboard":
    render_dashboard(controller, db)
elif page == "📚 Subject Management":
    render_subject_manager(db)
elif page == "🧠 AI Study Planner":
    render_timetable_view(controller, db)
elif page == "⏱️ Study Sessions":
    render_session_manager(controller, db)
elif page == "📈 Progress and Analytics":
    render_progress_view(controller, db)
elif page == "🔍 Agent Decision Explanation":
    render_decision_view(controller, db)
