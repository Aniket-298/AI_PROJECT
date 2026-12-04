# 🎓 AI Study Planner Agent
### Goal-Based Intelligent Agent Using Rule-Based Reasoning and Greedy Scheduling
**Course:** BTAM531 – Artificial Intelligence  
**Assignment:** Academic Practical Implementation of an Intelligent Agent  

[![Python 3.11+](https://img.shields.io/badge/Python-3.11%2B-blue.svg)](https://www.python.org/)
[![Streamlit](https://img.shields.io/badge/Frontend-Streamlit-FF4B4B.svg)](https://streamlit.io/)
[![SQLite3](https://img.shields.io/badge/Database-SQLite3-003B57.svg)](https://www.sqlite.org/)
[![Tests](https://img.shields.io/badge/Tests-Pytest%20Passing-brightgreen.svg)](https://pytest.org/)
[![No LLMs](https://img.shields.io/badge/Architecture-100%25%20Classical%20AI%20(No%20LLMs)-blueviolet.svg)]()

---

## 1. Project Overview

The **AI Study Planner Agent** is a fully functional, autonomous, goal-based software agent designed to assist students in preparing for semester examinations. The agent perceives the student's academic reality—upcoming deadlines, current preparation percentages, syllabus difficulty, and daily available study hours—and autonomously formulates an optimized, collision-free study schedule.

### 🚫 Strict Academic Compliance Notice
As mandated by course requirements for **BTAM531 – Artificial Intelligence**, this project **DOES NOT** use any Large Language Models (LLMs), ChatGPT API, Gemini API, external cloud AI APIs, LangChain, or black-box machine learning models. 

All intelligent decision-making, prioritization, schedule generation, and adaptation are executed entirely using classical Artificial Intelligence techniques:
- **Goal-Based Agent Architecture**
- **Multi-Attribute Utility Theory & Rule-Based Reasoning**
- **Greedy Heuristic Search Scheduling**
- **Closed-Loop Feedback & Adaptive Dynamic Replanning**

---

## 2. Problem Statement & Objectives

### 2.1 The Problem
Students preparing for examinations face significant planning challenges:
- **The Urgency vs. Weakness Dilemma:** Deciding whether to study a difficult subject whose exam is far away or an easy subject whose exam is near.
- **Timetable Brittleness:** Static paper or spreadsheet timetables break completely after the first missed study session.
- **Cognitive Bias:** Over-studying subjects the student already feels comfortable with while procrastinating on weak subjects.

### 2.2 Objectives
1. **Perceive** the academic environment continuously from persistent SQLite storage.
2. **Prioritize** subjects dynamically using a normalized mathematical multi-criteria utility function.
3. **Schedule** study blocks using a greedy heuristic with break insertion and anti-fatigue cognitive interleaving.
4. **Adapt** automatically when sessions are completed, missed, or partially completed.
5. **Explain** every decision transparently for students and academic examiners (Explainable AI - XAI).

---

## 3. Intelligent Agent Architecture

The agent follows the classical **Goal-Based Agent** model outlined in *Russell & Norvig's Artificial Intelligence: A Modern Approach*.

```
       +-----------------------------------------------------------+
       |                        ENVIRONMENT                        |
       |  (Course Exams, Syllabus Readiness, Student Availability)  |
       +-----------------------------+-----------------------------+
                                     |
                                     v Sensors
       +-----------------------------------------------------------+
       |                     PERCEPTION MODULE                     |
       |                   (agent/perception.py)                   |
       |  - Calculates countdown: D = Exam Date - Today            |
       |  - Identifies available time windows per day              |
       |  - Categorizes active, overdue, and completed subjects    |
       +-----------------------------+-----------------------------+
                                     | Structured Environment State
                                     v
       +-----------------------------------------------------------+
       |                   DECISION-MAKING ENGINE                  |
       |                 (agent/decision_engine.py)                |
       |  - Priority Score = 0.40(U) + 0.35(W) + 0.25(Diff)        |
       |  - Applies 6 deterministic heuristic rules                |
       |  - Computes proportional study hours & risk alerts        |
       +-----------------------------+-----------------------------+
                                     | Ranked Subjects & Hours
                                     v
       +-----------------------------------------------------------+
       |                      GREEDY SCHEDULER                     |
       |                    (agent/scheduler.py)                   |
       |  - Partitions availability into study & break slots       |
       |  - Greedily selects top eligible candidate                |
       |  - Interleaves subjects to prevent cognitive saturation   |
       |  - Guaranteed zero overlaps & no post-exam scheduling     |
       +-----------------------------+-----------------------------+
                                     | Timetable Sessions
                                     v
       +-----------------------------------------------------------+
       |                      AGENT CONTROLLER                     |
       |                 (agent/agent_controller.py)               |
       |  - Coordinates persistence in SQLite database             |
       +--------------+------------------------------^-------------+
                      |                              |
            Actuators |                              | Closed-Loop
            (Sessions)|                              | Feedback
                      v                              |
       +---------------------------------------------+-------------+
       |                      FEEDBACK MODULE                      |
       |                    (agent/feedback.py)                    |
       |  - Completed: Advances prep % and decreases backlog       |
       |  - Missed: Preserves workload & triggers replanning       |
       |  - Partial: Logs actual mins & replans remaining duration |
       +-----------------------------------------------------------+
```

### PEAS Descriptor Summary

| Element | Description |
| :--- | :--- |
| **P (Performance Measure)** | Syllabus coverage, elimination of $<30\%$ deficits, zero deadline violations, zero time collisions. |
| **E (Environment)** | Subjects, examination dates, student daily time availability, logged feedback. |
| **A (Actuators)** | Generated timetable sessions, database state updates, dynamic recommendations. |
| **S (Sensors)** | SQLite data reader, date countdown calculator, feedback logging interface. |

---

## 4. Decision-Making Methodology (The Mathematical Engine)

### Priority Score Formula
Every subject receives an explainable priority score calculated from three normalized metrics $[0, 100]$:

$$\text{Priority Score} = (0.40 \times \text{Urgency}) + (0.35 \times \text{Preparation Weakness}) + (0.25 \times \text{Difficulty})$$

1. **Urgency Score ($\text{Urgency}$):**  
   Calculated from remaining days $D = \text{Exam Date} - \text{Current Date}$:
   - Overdue ($D < 0$): $\text{Urgency} = 0.0$ (deadline passed).
   - Exam Today ($D = 0$): $\text{Urgency} = 100.0$ (maximum urgency).
   - Approaching ($1 \le D \le 30$): $\text{Urgency} = \max(10.0, 100.0 - (D \times 3.0))$.
   - Distant ($D > 30$): $\text{Urgency} = 5.0$.

2. **Preparation Weakness ($\text{Weakness}$):**  
   $$\text{Weakness} = 100.0 - \text{Preparation Percentage}$$

3. **Difficulty Score ($\text{Difficulty}$):**  
   Given raw scale $\delta \in [1, 10]$:
   $$\text{Difficulty} = \left(\frac{\delta}{10}\right) \times 100.0$$

### Deterministic Rule Base
- **Rule 1 (24-Hour Emergency Override):** If $D \le 1$, the subject is categorized as **Critical** and base priority is elevated ($\ge 85.0$).
- **Rule 2 (Critical Syllabus Deficit):** If $\text{Prep} < 30\%$, the agent raises a red academic risk alert.
- **Rule 3 (Overdue Exclusion):** Overdue exams ($D < 0$) are marked appropriately and excluded from forward scheduling.
- **Rule 4 (Completed Exclusion):** Completed exams receive 0 study hours.
- **Rule 5 (Mastery Tapering):** When prep is $\ge 85\%$ and $D > 2$, the score is capped to prevent starving struggling subjects.

---

## 5. Greedy Scheduling Algorithm

The scheduling module (`agent/scheduler.py`) maps ranked demands into student availability windows:

1. **Slot Generation:** Divides each day's study window into standard study slots (e.g. 50 mins) and breaks (e.g. 10 mins).
2. **Conflict Prevention:** Checks and skips slots already occupied by previously completed, missed, or recorded sessions.
3. **Candidate Filtering:** On date $t$, selects only subjects whose examination date is in the future ($\text{Exam Date} > t$) and whose remaining study requirement is $> 0$.
4. **Greedy Choice:** Picks the candidate with the highest priority score.
5. **Cognitive Interleaving:** If the same subject was scheduled in the previous slot and an alternative high-priority candidate exists ($\ge 40.0$), the agent schedules the second subject to prevent cognitive saturation.
6. **Time Conservation:** Total scheduled study time never exceeds available hours; unmet demands are transparently reported in the UI.

---

## 6. Feedback & Dynamic Replanning Loop

When a student executes a session, they mark it as:
- **Completed:** The agent records actual duration, computes preparation gain ($\Delta \text{prep}$), decrements remaining estimated hours, and logs the milestone into `study_progress`.
- **Missed:** The agent recognizes that study workload was NOT completed. It preserves the unstudied hours, recalculates priority rankings, and triggers timetable regeneration to place the unfinished work into future slots.
- **Partially Completed:** The agent records the actual minutes studied, grants partial preparation credit, and replans the remaining portion.

---

## 7. Project Structure

```
AI/
│
├── app.py                         # Main Streamlit application entrypoint
│
├── agent/                         # Core Intelligent Agent Modules
│   ├── __init__.py
│   ├── perception.py              # Environment sensing and state formatting
│   ├── decision_engine.py         # Multi-criteria utility & rule-based engine
│   ├── scheduler.py               # Greedy timetable scheduling algorithm
│   ├── feedback.py                # Feedback processing & replanning triggers
│   ├── recommendations.py         # Dynamic rule-based recommendations
│   └── agent_controller.py        # Central coordinator of the intelligent agent
│
├── database/                      # Persistent SQLite Database Layer
│   ├── __init__.py
│   ├── db.py                      # Parameterized SQLite connection & CRUD operations
│   └── schema.sql                 # Database tables with FK constraints & cascades
│
├── models/                        # Domain Data Classes
│   ├── __init__.py
│   └── subject.py                 # Subject, Session, Decision, Profile classes
│
├── components/                    # Modern Dark Dashboard UI Views
│   ├── __init__.py
│   ├── dashboard.py               # Page 1: Academic Command Center
│   ├── subject_manager.py         # Page 2: Subject Portfolio Management
│   ├── timetable_view.py          # Page 3: AI Study Planner
│   ├── session_manager.py         # Page 4: Session Feedback Tracker
│   ├── progress_view.py           # Page 5: Plotly Analytics & Progress Log
│   └── decision_view.py           # Page 6: Agent Decision Explanation (Viva XAI)
│
├── utils/                         # Mathematics, Dates, and Validation
│   ├── __init__.py
│   ├── calculations.py            # Priority, urgency, and weakness formulas
│   ├── date_utils.py              # Date countdowns & formatting
│   └── validators.py              # Input validation guards
│
├── tests/                         # Pytest Verification Suite
│   ├── __init__.py
│   ├── test_decision_engine.py    # Urgency, weakness, formula & rule tests
│   ├── test_scheduler.py          # Greedy allocation & overlap prevention tests
│   ├── test_feedback.py           # Completed/missed/partial session tests
│   ├── test_agent_controller.py   # End-to-end integration & validation tests
│   └── test_persistence_and_edge_cases.py  # Restart persistence & cascade tests
│
├── assets/
│   └── style.css                  # Modern dark theme custom stylesheet
│
├── data/                          # Persistent storage directory
│   └── study_planner.db           # SQLite database file (created on launch)
│
├── report/
│   └── README_REPORT.md           # Formal academic submission report
│
├── verify_scenario.py             # 10-Step automated academic verification script
├── requirements.txt               # Project dependencies
├── README.md                      # Comprehensive documentation
├── .gitignore                     # Git exclusions
└── .env.example                   # Environment configuration template
```

---

## 8. Technology Stack

- **Language:** Python 3.11+
- **User Interface:** Streamlit (Modern dark dashboard layout)
- **Database:** SQLite 3 (Persistent local relational storage with foreign keys)
- **Data Analysis:** Pandas (Vectorized manipulation & aggregations)
- **Visualizations:** Plotly Express & Plotly Graph Objects (Gauges, bar charts, donut charts)
- **Testing Framework:** Pytest (16 automated unit & integration tests)
- **Operating Environment:** Fully local & offline (No internet connection required)

---

## 9. Installation & Setup Instructions

### Prerequisites
- Python 3.11 or higher installed on your machine.
- Pip package manager.

### Step 1: Clone or Navigate to Directory
```bash
cd "c:\Users\kamle\OneDrive\Desktop\AI"
```

### Step 2: Install Dependencies
```bash
pip install -r requirements.txt
```

### Step 3: Run the Application
```bash
streamlit run app.py
```
The application will automatically launch in your default web browser at `http://localhost:8501`.

---

## 10. Verification Suite & End-to-End Scenario

### Running Unit Tests
Execute the comprehensive 16-test suite:
```bash
pytest -v
```
All 16 tests cover urgency calculations, priority formulas, greedy allocations, feedback cycles, database persistence, and input validation.

### Running the Section 12 Academic Verification Script
To verify the complete 10-step academic scenario required by the syllabus:
```bash
python verify_scenario.py
```

**Verification Results:**
```
=================================================================
Running BTAM531 Scenario Verification (Section 12 Requirements)
=================================================================
[Step 0] Cleared database.
[Step 1] Added 4 diverse subjects (IDs: 1, 2, 3, 4).
[Step 2] Confirmed 4.0 hours/day availability across all 7 days.
[Step 3] Generated timetable with 25 sessions across 7 days.
[Step 4] Priority Rankings:
  Rank #1: Artificial Intelligence (BTAM531) -> Priority Score: 83.8 [Critical], Rec Hours: 8.7h
  Rank #2: Data Structures & Algorithms -> Priority Score: 80.2 [Critical], Rec Hours: 8.3h
  Rank #3: Database Management Systems -> Priority Score: 68.2 [High], Rec Hours: 7.1h
  Rank #4: Computer Networks -> Priority Score: 37.9 [Medium], Rec Hours: 3.9h
  -> Verified: Top-ranked subject is AI BTAM531 with highest priority attention.
[Step 5] Marking Session 1 (Artificial Intelligence (BTAM531)) as COMPLETED...
  -> Result: Completed 50 mins. Preparation increased by +2.0% (now 27.0%).
[Step 6] Marking Session 2 (Data Structures & Algorithms) as MISSED...
  -> Result: Session marked as missed. Reallocating pending workload.
[Step 7] Checking replanned sessions...
  -> Completed: 1, Missed: 1, Pending (Rescheduled): 25
[Step 8] Simulating application restart...
  -> Persisted subjects: 4, Persisted sessions: 27
[Step 9] Validating absence of overlapping sessions...
  -> Verified: Zero overlapping sessions found across all days.
[Step 10] Verifying decision explanation math...
  -> Verified: Exact priority scores match linear formula.
=================================================================
ALL 10 SCENARIO VERIFICATION CHECKS PASSED WITH 100% SUCCESS!
=================================================================
```

---

## 11. Application User Interface (UI Overview)

The Streamlit interface consists of 6 dedicated pages:

1. **📊 Dashboard (Academic Command Center):**  
   Real-time metrics: active subjects, overall syllabus readiness gauge, today's scheduled study hours, session status counters, today's immediate timetable, and dynamic agent alerts.
2. **📚 Subject Management:**  
   Form to add, edit, and delete academic courses with input validation. Includes an **"Academic Presets"** tab to load the BTAM531 demo scenario with a single click.
3. **🧠 AI Study Planner:**  
   Interactive controls to select planning horizon (3, 7, 14 days) and session duration. Configurable accordion to adjust daily study hours. Generates an organized day-by-day timetable.
4. **⏱️ Study Sessions:**  
   Execution tracker allowing students to mark sessions as *Completed*, *Missed*, or *Partially Completed*, enter actual studied minutes, and submit notes.
5. **📈 Progress and Analytics:**  
   Interactive Plotly visualizations: Overall readiness gauge, session distribution donut chart, subject comparison bars, daily study loads, and verified progress history table.
6. **🔍 Agent Decision Explanation (Viva Showcase):**  
   Dedicated Explainable AI (XAI) page. Displays formula breakdowns, stacked bar charts showing factor contributions, natural language reasoning logs, and a quick viva reference guide.

---

## 12. Viva Examiner Quick Reference (BTAM531)

### Common Viva Questions & Model Answers

**Q1: Why is this agent classified as a Goal-Based Agent?**  
*Answer:* A reflex agent only maps current percepts directly to actions. This agent maintains an internal model of the world (database state), evaluates future states against an explicit goal (achieving $\ge 80\%$ preparation before each examination deadline), and formulates multi-step plans (a 7-day timetable) to reach that goal.

**Q2: What is the computational complexity of your scheduling algorithm?**  
*Answer:* If $S$ is the number of subjects and $K$ is the number of available time slots over the horizon, evaluating and ranking subjects takes $\mathcal{O}(S \log S)$. For each slot, candidate filtering and greedy selection takes $\mathcal{O}(S)$. The overall scheduling complexity is $\mathcal{O}(S \log S + K \cdot S)$, which is near-instantaneous ($\approx 5$ milliseconds) and perfectly suited for real-time responsiveness.

**Q3: How does the agent handle missed sessions without duplicating work?**  
*Answer:* When a session is missed, its status is updated to `missed` and its estimated workload is preserved in `estimated_remaining_hours`. During replanning, the controller clears only *pending* future sessions and queries existing non-pending sessions. The scheduler skips already occupied time windows and reschedules the remaining hours into the next free slots.

---

## 13. Future Enhancements

- **Pomodoro Mode:** Built-in live audio chimes for session completion.
- **Spaced Repetition Integration:** Incorporating Ebbinghaus forgetting curve multipliers for revision timing.
- **Calendar Export:** Exporting generated timetables as standard `.ics` files for Google Calendar or Outlook.

---

**Developed for Course BTAM531 – Artificial Intelligence**  
*Academic Year 2026*
