from typing import Literal
from typing_extensions import TypedDict
from pydantic import BaseModel, Field
from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.types import interrupt
from clinic_tools import llm, calculate_estimate, save_appointment

class Appointment(BaseModel):
    """Structured appointment draft extracted from a patient's message."""
    patient_name: str = Field(description="Patient's first or full name")
    branch: Literal["kakinada", "pithapuram"] = Field(description="Clinic branch city")
    day: str = Field(description="Day or date requested, e.g. 'Wednesday' or '2 Dec'")
    new_month: bool = Field(description="True if new patient or new month; False if free follow-up in same month")
    medicines_for_month: int = Field(description="Months of medicine requested", ge=1)

class ClinicState(TypedDict, total=False):
    message: str
    appointment: dict
    approved: bool
    reply: str

extractor = llm.with_structured_output(Appointment)

def reception(state: ClinicState) -> dict:
    """Role 1: Extracts appointment details and calculates estimated cost."""
    appt = extractor.invoke(state["message"])
    est = calculate_estimate(appt.new_month, appt.medicines_for_month)
    return {"appointment": {**appt.model_dump(), "estimated_cost": est}}

def doctor_approval(state: ClinicState) -> dict:
    """Pauses the graph and asks the doctor/owner to approve."""
    decision = interrupt({"question": "Approve this clinic appointment?", "appointment": state["appointment"]})
    return {"approved": str(decision).strip().lower() in ("yes", "y")}

def operations(state: ClinicState) -> dict:
    """Role 2: Saves the appointment only after doctor approval."""
    a = state["appointment"]
    save_appointment(a)
    return {
        "reply": f"Confirmed, {a['patient_name']}! Visit booked at {a['branch'].title()} on {a['day']}. "
                 f"Estimated cost: {a['estimated_cost']}."
    }

def decline(state: ClinicState) -> dict:
    return {
        "reply": "Sorry, that slot is currently unavailable. Our clinic desk will call you shortly to reschedule."
    }

def after_approval(state: ClinicState) -> str:
    return "operations" if state["approved"] else "decline"

builder = StateGraph(ClinicState)
builder.add_node("reception", reception)
builder.add_node("doctor_approval", doctor_approval)
builder.add_node("operations", operations)
builder.add_node("decline", decline)

builder.add_edge(START, "reception")
builder.add_edge("reception", "doctor_approval")
builder.add_conditional_edges(
    "doctor_approval",
    after_approval,
    {"operations": "operations", "decline": "decline"}
)
builder.add_edge("operations", END)
builder.add_edge("decline", END)

clinic_graph = builder.compile(checkpointer=InMemorySaver())