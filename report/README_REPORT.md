# Academic Practical Assignment Report
## Course Code: BTAM531 – Artificial Intelligence
### Degree: B.Tech in Artificial Intelligence & Machine Learning (AIML)

---

# AI Study Planner Agent
## A Goal-Based Intelligent Agent Using Rule-Based Reasoning and Greedy Scheduling

**Student / Candidate Name:** Academic Candidate  
**Semester:** 5th / 6th Semester  
**Academic Subject:** Artificial Intelligence (BTAM531)  
**Implementation Platform:** Python 3.11+, Streamlit, SQLite, Plotly, Pandas, Pytest  

---

## 1. Executive Summary

The **AI Study Planner Agent** is an autonomous, goal-based intelligent software agent engineered to optimize student revision timetables. Modern students face complex multi-course examination schedules where competing deadlines, varying difficulty levels, and syllabus deficits make manual timetable generation suboptimal and prone to human cognitive bias. 

Rather than relying on opaque large language model (LLM) APIs, external neural network weights, or static spreadsheets, this project is built entirely on classical Artificial Intelligence foundations:
- **Goal-Based Agent Architecture** (Russell & Norvig paradigm)
- **Multi-Criteria Rule-Based Utility Decision Making**
- **Greedy Heuristic Search Scheduling**
- **Dynamic Closed-Loop Feedback & Adaptive Replanning**

---

## 2. Problem Statement & Objectives

### 2.1 The Problem
Students frequently encounter:
1. **The Procrastination Paradox:** Spending time on easier subjects where preparation is already high while deferring urgent, difficult subjects.
2. **Scheduling Fragility:** When a scheduled study session is missed due to fatigue or emergencies, static timetables fail completely, leading to schedule abandonment.
3. **Cognitive Fatigue:** Studying the same dense subject for 6 hours consecutively without cognitive interleaving or spaced repetition.

### 2.2 Project Objectives
1. Implement a goal-based agent that perceives academic state (courses, deadlines, preparation %, available daily hours).
2. Compute an explainable, deterministic priority metric balancing examination urgency, syllabus weakness, and conceptual difficulty.
3. Apply a greedy scheduling heuristic to generate daily and weekly study timetables bounded by availability and without scheduling after examinations.
4. Establish an automated feedback loop where completed sessions update readiness and missed/partial sessions dynamically replan pending workloads into upcoming slots.
5. Provide Explainable AI (XAI) auditing so students and examiners can inspect why one subject was prioritized over another.

---

## 3. Intelligent Agent Characterization (PEAS Framework)

In classical Artificial Intelligence, intelligent agents are formally defined by their **PEAS** descriptor:

| PEAS Element | Implementation in AI Study Planner Agent |
| :--- | :--- |
| **Performance Measure ($P$)** | • Maximized syllabus coverage across all subjects.<br>• Minimization of preparation deficits ($<30\%$) prior to deadlines.<br>• Zero exam deadline violations ($0$ post-exam study sessions).<br>• Zero overlapping study commitments.<br>• Efficient utilization of student's available daily hours. |
| **Environment ($E$)** | • Academic subjects, examination dates, difficulty levels.<br>• Daily time availability windows ($[T_{start}, T_{end}]$).<br>• Student execution feedback logs (completed, missed, partial). |
| **Actuators ($A$)** | • Timetable generator emitting structured study sessions.<br>• SQLite database state updater (adjusting prep %, remaining hours).<br>• Actionable study recommendations and risk advisories. |
| **Sensors ($S$)** | • Perception Module reading database records.<br>• System clock and calendar determining remaining days until exams.<br>• Student feedback inputs recorded via Streamlit UI. |

---

## 4. Architectural Design & Agent Structure

```
                  ┌─────────────────────────────────────────┐
                  │               ENVIRONMENT               │
                  │ (Subjects, Deadlines, Available Hours)  │
                  └────────────────────┬────────────────────┘
                                       │
                                       ▼ Sensors
                  ┌─────────────────────────────────────────┐
                  │            PERCEPTION MODULE            │
                  │          (agent/perception.py)          │
                  │  • Days until exam calculation          │
                  │  • Available slots identification       │
                  │  • Deficit & session history tracking   │
                  └────────────────────┬────────────────────┘
                                       │ Structured State
                                       ▼
                  ┌─────────────────────────────────────────┐
                  │         DECISION-MAKING ENGINE          │
                  │       (agent/decision_engine.py)        │
                  │  • Normalized multi-criteria scoring    │
                  │  • Rule-based risk evaluation           │
                  │  • Proportional study time allocation   │
                  └────────────────────┬────────────────────┘
                                       │ Ranked Subjects + Hours
                                       ▼
                  ┌─────────────────────────────────────────┐
                  │            GREEDY SCHEDULER             │
                  │          (agent/scheduler.py)           │
                  │  • Time slot partitioning & breaks      │
                  │  • Heuristic candidate selection        │
                  │  • Overlap & deadline collision guards  │
                  └────────────────────┬────────────────────┘
                                       │ Timetable Plan
                                       ▼
                  ┌─────────────────────────────────────────┐
                  │             AGENT CONTROLLER            │
                  │       (agent/agent_controller.py)       │
                  │   Coordinates persistence in SQLite     │
                  └─────────┬─────────────────────▲─────────┘
                            │                     │
                    Actuators (Sessions)          │ Feedback Loop
                            ▼                     │
                  ┌─────────────────────────────────────────┐
                  │             FEEDBACK MODULE             │
                  │           (agent/feedback.py)           │
                  │  Completed / Missed / Partial Sessions  │
                  └─────────────────────────────────────────┘
```

---

## 5. Mathematical & Algorithmic Formulation

### 5.1 Multi-Criteria Priority Utility Function
Every subject $i$ is evaluated using a weighted multi-attribute utility function:

$$\text{Priority Score}_i = (0.40 \times \text{Urgency}_i) + (0.35 \times \text{Weakness}_i) + (0.25 \times \text{Difficulty}_i)$$

Where all components are normalized to the range $[0, 100]$:

1. **Urgency ($\text{Urgency}_i$):**
   Let $D_i = \text{Exam Date}_i - \text{Current Date}$.
   $$\text{Urgency}_i = \begin{cases} 
   0.0 & \text{if } D_i < 0 \text{ (Examination is overdue)} \\
   100.0 & \text{if } D_i = 0 \text{ (Examination is today)} \\
   \max(10.0, 100.0 - (D_i \times 3.0)) & \text{if } 1 \le D_i \le 30 \\
   5.0 & \text{if } D_i > 30 \text{ (Distant deadline)}
   \end{cases}$$

2. **Preparation Weakness ($\text{Weakness}_i$):**
   $$\text{Weakness}_i = 100.0 - \text{Preparation Percentage}_i$$

3. **Difficulty Score ($\text{Difficulty}_i$):**
   Given a raw instructor/student perceived difficulty $\delta_i \in [1, 10]$:
   $$\text{Difficulty}_i = \left(\frac{\delta_i}{10}\right) \times 100.0$$

### 5.2 Deterministic Rules Applied
- **Rule 1 (Urgent 24-Hour Override):** If $D_i \le 1$, assign Critical category and enforce $\text{Priority Score} \ge 85.0$.
- **Rule 2 (Critical Syllabus Deficit):** If $\text{Preparation Percentage}_i < 30\%$, flag academic risk alert.
- **Rule 3 (Overdue Guard):** If $D_i < 0$, set $\text{Priority Score} = 0.0$ and exclude from future allocations.
- **Rule 4 (Completed Course Exclusion):** If course examination completed, exclude from future study schedules.
- **Rule 5 (Mastery Tapering):** If $\text{Preparation Percentage}_i \ge 85\%$ and $D_i > 2$, dampen score to prevent starving struggling subjects.

### 5.3 Greedy Heuristic Scheduling Algorithm
1. Calculate available chronological time slots for each day in $[T_{start}, T_{end}]$ using standard duration (e.g. 50 min) and break buffers (e.g. 10 min).
2. Exclude any slot overlapping with existing completed or missed sessions.
3. Filter candidate subjects eligible for date $t$: subject must be active, have remaining study demand $> 0$, and $\text{Exam Date} > t$.
4. Select highest priority candidate greedily.
5. Apply interleaving: if previous slot was subject $A$ and a second eligible subject $B$ exists with $\text{Priority} \ge 40$, schedule subject $B$ to prevent cognitive saturation.
6. Deduct slot duration from candidate's remaining requirement.
7. Repeat until time windows or subject demands are exhausted.

---

## 6. Verification and Experimental Results

The agent was verified against a standard 10-step validation test suite (`verify_scenario.py`):
1. **Diverse Subject Enrolment:** 4 subjects added:
   - *AI (BTAM531):* Exam in 2 days, Difficulty 8/10, Prep 25% (Urgent & weak)
   - *DSA:* Exam in 10 days, Difficulty 9/10, Prep 15% (Challenging & weak)
   - *DBMS:* Exam in 5 days, Difficulty 6/10, Prep 45% (Medium urgency)
   - *CN:* Exam in 18 days, Difficulty 5/10, Prep 80% (High prep, distant)
2. **Rank Ordering Result:** The agent assigned Rank 1 to *AI (BTAM531)* (Score: 83.8), followed by *DSA* (80.2), *DBMS* (68.2), and *CN* (37.9).
3. **Execution & Dynamic Adaptation:**
   - Completed Session: AI prep jumped from 25.0% to 27.0%.
   - Missed Session: DSA session was missed; the agent immediately replanned unfinished hours into upcoming available slots without duplicating completed work.
4. **Collision & Constraint Verification:** Zero overlapping sessions detected; database persisted across connection restarts; foreign keys cascaded cleanly.

---

## 7. Viva Discussion & Questions

1. **Why is this a Goal-Based Agent and not a Reflex Agent?**  
   *Answer:* A Simple Reflex Agent acts only on condition-action rules for the immediate instant ($S \to A$) without memory or foresight. The AI Study Planner possesses internal state, projects consequences over a future planning horizon (e.g. 7-day schedule), evaluates states against an explicit goal (maximizing exam preparedness before specific deadlines), and adjusts when deviations occur.

2. **Why use Greedy Scheduling instead of Genetic Algorithms or Constraint Programming?**  
   *Answer:* For student timetabling where priority differences are decisive, greedy heuristic search runs in $\mathcal{O}(N \log N)$ time, provides deterministic explainability, and satisfies hard availability constraints without convergence uncertainty or excessive computation.

3. **How does the system ensure Explainable AI (XAI)?**  
   *Answer:* The Decision Explanation view explicitly exposes the exact linear combination $0.40 \times U + 0.35 \times W + 0.25 \times D$ alongside natural language logs detailing why specific rules were triggered.

---

## 8. Conclusion
The AI Study Planner Agent demonstrates how classical AI principles—utility scoring, heuristic search, and closed-loop feedback—deliver robust, explainable, and practical software solutions. The system fulfills all requirements for the BTAM531 Artificial Intelligence practical examination.
