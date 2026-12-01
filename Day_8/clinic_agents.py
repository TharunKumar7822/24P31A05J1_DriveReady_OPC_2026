import logging
from typing import Literal, Optional
from pydantic import BaseModel, Field
from langchain.agents import create_agent
from langgraph.types import interrupt
from clinic_tools import (
    llm, get_branch_timings, estimate_clinic_cost,
    search_clinic_faq, calculate_estimate, save_appointment
)

log = logging.getLogger("team")

class Appointment(BaseModel):
    patient_name: str = Field(description="Patient's first or full name")
    branch: Literal["kakinada", "pithapuram"] = Field(description="Clinic branch city")
    day: str = Field(description="Day or date of visit")
    new_month: bool = Field(description="True if new visit/new month; False if same-month follow-up")
    medicines_for_month: int = Field(description="Months of medicine requested", ge=0)

class AppointmentCheck(BaseModel):
    complete: bool = Field(description="True ONLY if patient_name, branch, day, new_month, and medicines_for_month are ALL provided")
    appointment: Optional[Appointment] = Field(default=None, description="Fill only when complete is true")

SALES_PROMPT = """You are Front-Desk Support & Sales for Surya Homoeo Clinic.
Use get_branch_timings, estimate_clinic_cost, and search_clinic_faq; never guess.
Never diagnose symptoms or suggest medicines; say "Consult doctor as soon as possible."
If the patient wants to book, ensure you have patient_name, branch (kakinada/pithapuram), day, new_month (true/false), and medicines_for_month; ask for anything missing.
When complete, tell them the estimated cost and that the doctor will confirm shortly. Under 60 words."""

sales_agent = create_agent(
    model=llm,
    tools=[get_branch_timings, estimate_clinic_cost, search_clinic_faq],
    system_prompt=SALES_PROMPT
)
checker = llm.with_structured_output(AppointmentCheck, method="json_mode")

def sales(state: dict) -> dict:
    result = sales_agent.invoke({"messages": [{"role": "user", "content": state["message"]}]})
    update = {"reply": result["messages"][-1].content, "done": state.get("done", []) + ["sales"]}
    try:
        check = checker.invoke(
            "Respond ONLY in JSON with keys 'complete' (boolean) and 'appointment' (object or null). "
            "Set complete=true ONLY if patient_name, branch ('kakinada' or 'pithapuram'), day, new_month (bool), "
            "and medicines_for_month (int) are ALL explicitly provided.\n"
            f"Patient message: {state['message']}"
        )
        if check.complete and check.appointment:
            a = check.appointment.model_dump()
            a["estimated_cost"] = calculate_estimate(a["new_month"], a["medicines_for_month"])
            update["appointment"] = a
    except Exception:
        log.warning("sales: appointment extraction skipped or incomplete")
    log.info("sales: appointment=%s", update.get("appointment"))
    return update

def marketing(state: dict) -> dict:
    post = llm.invoke([
        ("system", "You write short, warm patient awareness posts or follow-up reminders for Surya Homoeo Clinic "
                   "(Kakinada & Pithapuram). Under 45 words. Never make medical cure claims or invent discounts."),
        ("human", state["message"])
    ]).content
    log.info("marketing: draft post written")
    return {
        "post": post,
        "reply": "Draft post for doctor review:\n" + post,
        "done": state.get("done", []) + ["marketing"]
    }

def doctor_approval(state: dict) -> dict:
    decision = interrupt({"question": "Approve this clinic appointment?", "appointment": state["appointment"]})
    approved = str(decision).strip().lower() in ("yes", "y")
    log.info("doctor_approval: approved=%s", approved)
    return {"approved": approved}

def operations(state: dict) -> dict:
    a = state["appointment"]
    save_appointment(a)
    slip = (
        f"APPOINTMENT SLIP · Surya Homoeo Clinic ({a['branch'].title()})\n"
        f"Patient: {a['patient_name']} | Day: {a['day']} | New Month: {a['new_month']} | Meds: {a['medicines_for_month']} mo\n"
        f"Estimated Cost: {a['estimated_cost']}"
    )
    log.info("operations: saved appointment and generated slip for %s", a["patient_name"])
    return {
        "slip": slip,
        "reply": f"Confirmed, {a['patient_name']}!\n{slip}",
        "done": state.get("done", []) + ["operations"]
    }

def decline(state: dict) -> dict:
    log.info("decline: doctor declined slot")
    return {"reply": "Sorry, that slot is currently unavailable. Our clinic desk will call you shortly to reschedule."}