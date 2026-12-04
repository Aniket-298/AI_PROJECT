"""Subject Management Component for AI Study Planner."""

import streamlit as st
import pandas as pd
from datetime import date, datetime, timedelta

from database.db import Database
from utils.validators import validate_subject_input
from utils.date_utils import format_countdown


def render_subject_manager(db: Database):
    st.markdown("## 📚 Subject Portfolio Management")
    st.markdown(
        "<p style='color: #94a3b8; margin-top: -12px;'>Configure academic courses, deadlines, preparation levels, and perceived difficulty.</p>",
        unsafe_allow_html=True,
    )

    tab_list, tab_add, tab_edit, tab_seed = st.tabs(["📋 Current Subjects", "➕ Add New Subject", "✏️ Edit Subject", "⚙️ Academic Presets"])

    subjects = db.get_all_subjects(include_inactive=True)

    with tab_list:
        if not subjects:
            st.info("No subjects currently enrolled. Use the 'Add New Subject' tab or load demo subjects from the 'Academic Presets' tab.")
        else:
            table_data = []
            for s in subjects:
                exam_d = datetime.strptime(s["exam_date"], "%Y-%m-%d").date()
                days_left = (exam_d - date.today()).days
                status_str = "Completed" if s["is_completed"] else format_countdown(days_left)

                table_data.append({
                    "ID": s["id"],
                    "Subject": s["name"],
                    "Exam Date": s["exam_date"],
                    "Exam Countdown": status_str,
                    "Difficulty (1-10)": s["difficulty"],
                    "Preparation (%)": f"{s['preparation_percentage']:.1f}%",
                    "Est. Remaining Hours": f"{s['estimated_remaining_hours']:.1f}h",
                    "Active": "✅ Yes" if s["is_active"] else "❌ No",
                })
            df = pd.DataFrame(table_data)
            st.dataframe(df, hide_index=True, use_container_width=True)

            # Quick delete section
            st.markdown("#### 🗑️ Remove a Subject")
            col_del, col_btn = st.columns([3, 1])
            with col_del:
                subject_to_delete = st.selectbox(
                    "Select Subject to Delete",
                    options=[s["id"] for s in subjects],
                    format_func=lambda x: f"ID {x}: {next(s['name'] for s in subjects if s['id'] == x)}",
                    key="del_subj_select",
                )
            with col_btn:
                st.write("")
                st.write("")
                if st.button("Delete Subject", type="secondary", key="btn_del_subj"):
                    db.delete_subject(subject_to_delete)
                    st.success(f"Subject ID {subject_to_delete} deleted successfully!")
                    st.rerun()

    with tab_add:
        st.markdown("### Enrol a New Academic Course")
        with st.form("form_add_subject", clear_on_submit=True):
            col1, col2 = st.columns(2)
            with col1:
                name = st.text_input("Subject Name *", placeholder="e.g. Design and Analysis of Algorithms")
                exam_date_val = st.date_input(
                    "Examination Date *",
                    min_value=date.today(),
                    value=date.today() + timedelta(days=7),
                )
                difficulty = st.slider(
                    "Conceptual Difficulty (1 = Easy, 10 = Highly Complex) *",
                    min_value=1,
                    max_value=10,
                    value=6,
                )
            with col2:
                preparation = st.slider(
                    "Current Preparation Level (%) *",
                    min_value=0.0,
                    max_value=100.0,
                    value=30.0,
                    step=1.0,
                    help="Honest estimate of how much syllabus you have mastered.",
                )
                est_hours = st.number_input(
                    "Estimated Hours Needed for Thorough Preparation *",
                    min_value=0.5,
                    max_value=100.0,
                    value=12.0,
                    step=0.5,
                )

            submit_add = st.form_submit_button("Enrol Subject", type="primary")

            if submit_add:
                exam_date_str = exam_date_val.strftime("%Y-%m-%d")
                is_valid, err_msg = validate_subject_input(
                    name=name,
                    exam_date_str=exam_date_str,
                    difficulty=difficulty,
                    preparation_percentage=preparation,
                    estimated_remaining_hours=est_hours,
                )

                if not is_valid:
                    st.error(err_msg)
                else:
                    try:
                        db.add_subject(
                            name=name,
                            exam_date=exam_date_str,
                            difficulty=difficulty,
                            preparation_percentage=preparation,
                            estimated_remaining_hours=est_hours,
                        )
                        st.success(f"Enrolled subject '{name}' successfully!")
                        st.rerun()
                    except Exception as e:
                        st.error(f"Failed to add subject: {str(e)}")

    with tab_edit:
        st.markdown("### Modify Subject Information")
        if not subjects:
            st.info("No subjects available to edit.")
        else:
            subj_ids = [s["id"] for s in subjects]
            selected_id = st.selectbox(
                "Choose Subject to Edit",
                options=subj_ids,
                format_func=lambda x: f"ID {x}: {next(s['name'] for s in subjects if s['id'] == x)}",
                key="edit_subj_select",
            )
            selected_subj = next(s for s in subjects if s["id"] == selected_id)

            with st.form("form_edit_subject"):
                col_e1, col_e2 = st.columns(2)
                with col_e1:
                    e_name = st.text_input("Subject Name", value=selected_subj["name"])
                    current_exam_d = datetime.strptime(selected_subj["exam_date"], "%Y-%m-%d").date()
                    e_exam_date = st.date_input("Examination Date", value=current_exam_d)
                    e_diff = st.slider("Difficulty (1-10)", min_value=1, max_value=10, value=selected_subj["difficulty"])
                with col_e2:
                    e_prep = st.slider(
                        "Preparation (%)",
                        min_value=0.0,
                        max_value=100.0,
                        value=float(selected_subj["preparation_percentage"]),
                        step=1.0,
                    )
                    e_hours = st.number_input(
                        "Estimated Remaining Study Hours",
                        min_value=0.0,
                        max_value=100.0,
                        value=float(selected_subj["estimated_remaining_hours"]),
                        step=0.5,
                    )
                    e_completed = st.checkbox("Mark Examination as Completed", value=bool(selected_subj["is_completed"]))

                submit_edit = st.form_submit_button("Save Changes", type="primary")

                if submit_edit:
                    e_date_str = e_exam_date.strftime("%Y-%m-%d")
                    is_valid, err_msg = validate_subject_input(
                        name=e_name,
                        exam_date_str=e_date_str,
                        difficulty=e_diff,
                        preparation_percentage=e_prep,
                        estimated_remaining_hours=e_hours,
                    )
                    if not is_valid:
                        st.error(err_msg)
                    else:
                        db.update_subject(
                            subject_id=selected_id,
                            name=e_name,
                            exam_date=e_date_str,
                            difficulty=e_diff,
                            preparation_percentage=e_prep,
                            estimated_remaining_hours=e_hours,
                            is_completed=1 if e_completed else 0,
                        )
                        st.success(f"Updated '{e_name}' successfully!")
                        st.rerun()

    with tab_seed:
        st.markdown("### 🎓 Academic Demonstration Presets (BTAM531)")
        st.markdown(
            """Load standard academic scenarios designed specifically for practical viva demonstrations.
            This creates 4 diverse subjects testing varied urgencies, difficulties, and preparation levels.
            """
        )

        col_seed1, col_seed2 = st.columns(2)
        with col_seed1:
            if st.button("Load Standard BTAM531 Demo Dataset", type="primary", use_container_width=True):
                db.reset_database()
                today = date.today()

                # 4 scenario subjects:
                # 1. Artificial Intelligence (BTAM531): Exam in 2 days, difficulty 8, prep 25% (Urgent & weak)
                # 2. Database Management Systems: Exam in 5 days, difficulty 6, prep 45% (Medium urgency)
                # 3. Data Structures & Algorithms: Exam in 10 days, difficulty 9, prep 15% (Challenging & weak, but further away)
                # 4. Computer Networks: Exam in 18 days, difficulty 5, prep 80% (High prep, distant)
                db.add_subject(
                    name="Artificial Intelligence (BTAM531)",
                    exam_date=(today + timedelta(days=2)).strftime("%Y-%m-%d"),
                    difficulty=8,
                    preparation_percentage=25.0,
                    estimated_remaining_hours=14.0,
                )
                db.add_subject(
                    name="Database Management Systems",
                    exam_date=(today + timedelta(days=5)).strftime("%Y-%m-%d"),
                    difficulty=6,
                    preparation_percentage=45.0,
                    estimated_remaining_hours=10.0,
                )
                db.add_subject(
                    name="Data Structures & Algorithms",
                    exam_date=(today + timedelta(days=10)).strftime("%Y-%m-%d"),
                    difficulty=9,
                    preparation_percentage=15.0,
                    estimated_remaining_hours=20.0,
                )
                db.add_subject(
                    name="Computer Networks",
                    exam_date=(today + timedelta(days=18)).strftime("%Y-%m-%d"),
                    difficulty=5,
                    preparation_percentage=80.0,
                    estimated_remaining_hours=6.0,
                )
                st.success("Loaded 4 BTAM531 demonstration subjects successfully!")
                st.rerun()

        with col_seed2:
            if st.button("⚠️ Reset All Data (Clear Database)", type="secondary", use_container_width=True):
                db.reset_database()
                st.warning("All subjects, sessions, and logs have been wiped.")
                st.rerun()
