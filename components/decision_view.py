"""Agent Decision Explanation Component for AI Study Planner.
Provides Explainable AI (XAI) auditing, mathematical formulas, component breakdowns,
and comparative reasoning for academic evaluation and viva demonstration.
"""

import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

from database.db import Database
from agent.agent_controller import StudyPlannerAgentController


def render_decision_view(controller: StudyPlannerAgentController, db: Database):
    st.markdown("## 🔍 Agent Decision Explanation & Viva Showcase")
    st.markdown(
        "<p style='color: #94a3b8; margin-top: -12px;'>Transparent, deterministic rule-based reasoning and priority score formulation.</p>",
        unsafe_allow_html=True,
    )

    state = controller.get_agent_state()
    decisions = state["decisions"]
    perception = state["perception"]

    if not decisions:
        st.info("No active subjects available for evaluation. Please add subjects in **Subject Management**.")
        return

    # Mathematical Formula Box
    st.markdown(
        """<div class='formula-box'>
            <strong>📐 Core Multi-Criteria Utility / Priority Function:</strong><br>
            Priority Score = (0.40 × Urgency) + (0.35 × Preparation Weakness) + (0.25 × Difficulty)<br>
            <span style='color: #94a3b8; font-size: 0.85rem;'>
            • Urgency ∈ [0, 100]: Computed from remaining days until examination.<br>
            • Preparation Weakness ∈ [0, 100]: 100 - Current Preparation %.<br>
            • Difficulty ∈ [0, 100]: Normalized from raw 1-10 difficulty scale (Difficulty × 10).
            </span>
        </div>""",
        unsafe_allow_html=True,
    )

    # Comparative Ranking Table
    st.markdown("### 🏆 Subject Priority Rankings & Metric Contributions")
    ranking_data = []
    for rank, d in enumerate(decisions, 1):
        ranking_data.append({
            "Rank": f"#{rank}",
            "Subject": d.subject_name,
            "Priority Score": f"{d.priority_score:.1f}",
            "Category": d.priority_category,
            "Urgency (40%)": f"{d.urgency_score:.1f}",
            "Weakness (35%)": f"{d.weakness_score:.1f}",
            "Difficulty (25%)": f"{d.difficulty_score:.1f}",
            "Recommended Hours": f"{d.recommended_hours:.1f}h",
            "Days to Exam": d.days_until_exam,
            "Prep %": f"{d.preparation_percentage:.0f}%",
        })
    df_rank = pd.DataFrame(ranking_data)
    st.dataframe(df_rank, hide_index=True, use_container_width=True)

    # Component Breakdown Chart
    st.markdown("### 📊 Factor Contribution Breakdown by Subject")
    chart_data = []
    for d in decisions:
        chart_data.append({
            "Subject": d.subject_name,
            "Component": "Urgency (40% weight)",
            "Weighted Score": round(0.40 * d.urgency_score, 2),
        })
        chart_data.append({
            "Subject": d.subject_name,
            "Component": "Weakness (35% weight)",
            "Weighted Score": round(0.35 * d.weakness_score, 2),
        })
        chart_data.append({
            "Subject": d.subject_name,
            "Component": "Difficulty (25% weight)",
            "Weighted Score": round(0.25 * d.difficulty_score, 2),
        })

    df_chart = pd.DataFrame(chart_data)
    fig = px.bar(
        df_chart,
        x="Subject",
        y="Weighted Score",
        color="Component",
        title="Additive Priority Score Composition",
        barmode="stack",
        color_discrete_map={
            "Urgency (40% weight)": "#f43f5e",
            "Weakness (35% weight)": "#f59e0b",
            "Difficulty (25% weight)": "#38bdf8",
        },
    )
    fig.update_layout(
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(color="#f8fafc"),
        height=320,
        margin=dict(l=20, r=20, t=40, b=20),
    )
    st.plotly_chart(fig, use_container_width=True)

    # Detailed Explainable Reasoning per Subject
    st.markdown("### 💬 Explainable Agent Reasoning & Academic Risk Assessment")
    for d in decisions:
        badge_cls = f"badge-{d.priority_category.lower()}"
        with st.expander(f"{d.subject_name} — Priority {d.priority_score:.1f} [{d.priority_category.upper()}]", expanded=True):
            col_l, col_r = st.columns([3, 2])
            with col_l:
                st.markdown("**Agent Reasoning Log:**")
                for r in d.reasons:
                    st.markdown(f"- 💡 {r}")
                if d.academic_risks:
                    st.markdown("**Identified Academic Risks:**")
                    for risk in d.academic_risks:
                        st.markdown(f"- ⚠️ <span style='color: #fb7185;'>{risk}</span>", unsafe_allow_html=True)
            with col_r:
                st.markdown(
                    f"""
                    <div class='agent-metric-card'>
                        <div class='agent-metric-title'>Recommended Allocation</div>
                        <div class='agent-metric-value' style='color: #38bdf8;'>{d.recommended_hours:.1f} Hours</div>
                        <small style='color: #94a3b8;'>Days until Exam: <strong>{d.days_until_exam}</strong></small><br>
                        <small style='color: #94a3b8;'>Preparation: <strong>{d.preparation_percentage:.0f}%</strong> | Difficulty: <strong>{d.difficulty_raw}/10</strong></small>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

    # Viva Quick Reference Guide
    with st.expander("🎓 BTAM531 Viva Examiner Quick Reference", expanded=False):
        st.markdown(
            """
            ### AI Concepts Implemented in this Project:
            1. **Intelligent Agent Type:** Goal-Based Agent that formulates plans to achieve academic readiness before examination deadlines.
            2. **PEAS Framework:**
               - **Performance Measure:** Maximized syllabus coverage, elimination of critical preparation deficits, zero deadline violations, balanced cognitive workload.
               - **Environment:** Academic curriculum, examination deadlines, student daily availability windows, progress feedback.
               - **Actuators:** Timetable generation, session status updating, dynamic study hour allocations, alert generation.
               - **Sensors:** Database perception module reading subject readiness, days remaining, session execution history.
            3. **Decision-Making Architecture:** Multi-criteria utility scoring combined with deterministic rules (e.g., <24h urgency override, <30% deficit flagging, high preparation tapering).
            4. **Scheduling Algorithm:** Greedy heuristic search scheduling highest priority candidate into chronological available slots with interleaving to prevent fatigue.
            5. **Adaptation Mechanism:** Feedback loop modifying environmental state on missed or partially completed sessions and dynamically replanning future unallocated demand.
            """
        )
