# Surya Homoeo Clinic – Multi-Agent AI Workforce

A LangGraph supervisor-managed multi-agent assistant for **Surya Homoeo Clinic** (Kakinada & Pithapuram branches), handling patient FAQs, appointment bookings with doctor-in-the-loop approval, appointment slip generation, and clinic awareness drafts.

## Project Structure
- `clinic_tools.py`: LLM setup, ChromaDB RAG FAQ store, branch timings tool, cost estimator tool, and CSV appointment persistence.
- `clinic_agents.py`: Specialist worker nodes (`sales`, `marketing`, `doctor_approval`, `operations`, `decline`).
- `clinic_team.py`: `ClinicTeamState` contract, rule-first + LLM-judgement `supervisor`, and compiled LangGraph workflow.
- `clinic_app.py`: Terminal runner with human-in-the-loop `Command(resume=...)`, `recursion_limit` protection, and `team.log` auditing.

## Role Cards

| Field | Marketing | Front-Desk Support & Sales | Operations |
| :--- | :--- | :--- | :--- |
| **Job** | Draft health awareness posts and follow-up reminders | Answer clinic FAQs/timings and collect complete appointment bookings | Save doctor-approved bookings and generate appointment slips |
| **Tools** | None (drafting only) | `get_branch_timings`, `estimate_clinic_cost`, `search_clinic_faq` | `save_appointment` |
| **Reads** | `message` | `message` | `appointment` |
| **Writes** | `post`, `reply`, `done` | `reply`, `appointment`, `done` | `slip`, `reply`, `done` |
| **Needs Approval?** | Yes (doctor reviews before posting) | Only for fee waivers/discounts | Yes (always routes through `doctor_approval`) |
| **Never** | Make medical cure claims or invent discounts | Diagnose symptoms, suggest medicines, or save bookings directly | Modify appointment details or chat beyond the confirmation slip |

## Shared-State Contract (`ClinicTeamState`)
- `message`: written by `clinic_app.py` | read by `supervisor`, `sales`, `marketing`
- `reply`: written by each active worker | read by `clinic_app.py`
- `appointment`: written by `sales` ONLY | read by `doctor_approval`, `operations`
- `approved`: written by `doctor_approval` ONLY | read by `supervisor`
- `slip`: written by `operations` ONLY | read by `clinic_app.py`
- `post`: written by `marketing` ONLY | read by doctor/owner
- `done`: appended by each worker | read by `supervisor`
- `next`: written by `supervisor` ONLY | read by conditional routing edge

## How to Run
```bash
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python clinic_app.py
