import json
import logging
from typing import Literal
from typing_extensions import TypedDict
from pydantic import BaseModel, Field
from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.memory import InMemorySaver
from clinic_tools import llm
from clinic_agents import sales, marketing, doctor_approval, operations, decline

log = logging.getLogger("team")

class ClinicTeamState(TypedDict, total=False):
    message: str       # written by: app               | read by: supervisor, sales, marketing
    reply: str         # written by: each agent        | read by: app
    appointment: dict  # written by: sales ONLY        | read by: doctor_approval, operations
    approved: bool     # written by: doctor_approval   | read by: supervisor
    slip: str          # written by: operations ONLY   | read by: app
    post: str          # written by: marketing ONLY    | read by: doctor/owner
    done: list         # written by: each worker       | read by: supervisor
    next: str          # written by: supervisor ONLY   | read by: routing edge

class Decision(BaseModel):
    next: Literal["marketing", "sales", "operations", "FINISH"]
    reason: str = Field(description="One short reason")

SUPERVISOR_PROMPT = """You manage the Surya Homoeo Clinic AI team. Respond ONLY in JSON with keys "next" and "reason".
Choose who works next:
- "marketing": the DOCTOR/OWNER asks for a health awareness post, camp notice, or reminder (messages starting "Doctor:" or "Owner:").
- "sales": a PATIENT asks about branch hours, fees, diet rules, or wants to book an appointment.
- "operations": a complete appointment exists (has_appointment is true) and hasn't been processed yet.
- "FINISH": the request has been fully handled.
Each worker acts at most once per request."""

decider = llm.with_structured_output(Decision, method="json_mode")

def supervisor(state: ClinicTeamState) -> dict:
    done = state.get("done", [])
    if "approved" in state:
        nxt, why = "FINISH", "appointment handled"
    elif "marketing" in done:
        nxt, why = "FINISH", "post drafted"
    elif "sales" in done and not state.get("appointment"):
        nxt, why = "FINISH", "patient answered"
    else:
        summary = {"message": state["message"], "done": done, "has_appointment": "appointment" in state}
        d = decider.invoke([("system", SUPERVISOR_PROMPT), ("human", json.dumps(summary))])
        nxt, why = d.next, d.reason
    log.info("supervisor -> %s (%s)", nxt, why)
    return {"next": nxt}

def route(state: ClinicTeamState) -> str:
    return state["next"]

def after_approval(state: ClinicTeamState) -> str:
    return "operations" if state["approved"] else "decline"

builder = StateGraph(ClinicTeamState)
for name, fn in [
    ("supervisor", supervisor),
    ("sales", sales),
    ("marketing", marketing),
    ("doctor_approval", doctor_approval),
    ("operations", operations),
    ("decline", decline)
]:
    builder.add_node(name, fn)

builder.add_edge(START, "supervisor")
builder.add_conditional_edges(
    "supervisor",
    route,
    {
        "sales": "sales",
        "marketing": "marketing",
        "operations": "doctor_approval",
        "FINISH": END
    }
)
builder.add_conditional_edges(
    "doctor_approval",
    after_approval,
    {"operations": "operations", "decline": "decline"}
)
for name in ["sales", "marketing", "operations", "decline"]:
    builder.add_edge(name, "supervisor")

clinic_team_graph = builder.compile(checkpointer=InMemorySaver())