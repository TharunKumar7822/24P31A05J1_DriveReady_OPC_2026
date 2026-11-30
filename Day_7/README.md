# Day 7 – VS Code Migration, Agent Hand-offs & Human-in-the-Loop Approval

Moved the project out of Google Colab into a local **VS Code** environment (`.venv`, `.env`, `.gitignore`, `requirements.txt`) and implemented a **4-node LangGraph approval workflow** (`interrupt()` + `Command(resume=...)`) with persistent checkpoints (`InMemorySaver`) across both **Sweet Crumbs Home Bakery** and **Surya Homoeo Clinic**.

## Project Structure

- `clinic_tools.py` – Loads `.env` credentials (`ChatGroq` with `openai/gpt-oss-20b`), calculates consultation/medicine fee estimates, and appends doctor-approved records to `data/appointments.csv`.
- `clinic_graph.py` – Defines `ClinicState`, the Pydantic `Appointment` hand-off schema, and the 4-node graph (`reception` → `doctor_approval` → `operations` / `decline`) compiled with `InMemorySaver()`.
- `clinic_app.py` – Interactive CLI runner that pauses at `__interrupt__` for live doctor confirmation (`yes` / `no`) and resumes execution via `Command(resume=...)` using the same `thread_id`.
- `tools.py`, `graph.py`, `app.py` – Guided bakery approval workflow (`sales` → `owner_approval` → `operations` / `decline`) saving approved orders to `data/orders.csv`.

## Key Concepts Verified
- **Clean Hand-offs:** `reception` extracts and validates structured patient details via Pydantic before handing off to `doctor_approval` and `operations`.
- **Structural Safety:** There is no graph edge from `reception` to `operations`—every appointment must pass through `interrupt()` first.
- **Node Re-execution on Resume:** Verified why database/CSV writes must live in a separate node *after* `interrupt()` rather than above it, preventing duplicate entries when `Command(resume=...)` restarts the paused node.
