import logging
import uuid
from langgraph.types import Command
from langgraph.errors import GraphRecursionError

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(message)s",
    handlers=[logging.FileHandler("team.log", encoding="utf-8"), logging.StreamHandler()]
)
from clinic_team import clinic_team_graph

print("Type a patient message, or start with 'Doctor:' for clinic posts. Type 'quit' to stop.")
while True:
    msg = input("\n> ").strip()
    if msg.lower() == "quit":
        break

    config = {"configurable": {"thread_id": str(uuid.uuid4())}, "recursion_limit": 6}
    try:
        result = clinic_team_graph.invoke({"message": msg, "done": []}, config)
        if "__interrupt__" in result:
            a = result["__interrupt__"][0].value["appointment"]
            print(
                f"DOCTOR, approve? {a['patient_name']} · {a['branch'].title()} · {a['day']} · "
                f"new_month={a['new_month']} · meds={a['medicines_for_month']}mo · {a['estimated_cost']}"
            )
            result = clinic_team_graph.invoke(Command(resume=input("yes / no: ")), config)
        print("Bot:", result["reply"])
    except GraphRecursionError:
        print("Bot: Sorry, that took longer than expected. Our clinic desk will reply personally.")
    except Exception:
        logging.getLogger("team").exception("error")
        print("Bot: Sorry, something went wrong. Please try again.")