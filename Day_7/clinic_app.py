import uuid
from langgraph.types import Command
from clinic_graph import clinic_graph

while True:
    msg = input("\nPatient (or 'quit'): ").strip()
    if msg.lower() == "quit":
        break

    config = {"configurable": {"thread_id": str(uuid.uuid4())}}
    try:
        result = clinic_graph.invoke({"message": msg}, config)
        if "__interrupt__" in result:
            appt = result["__interrupt__"][0].value["appointment"]
            print(
                f"\n[DOCTOR APPROVAL NEEDED] {appt['patient_name']} | "
                f"Branch: {appt['branch'].title()} | Day: {appt['day']} | "
                f"New Month: {appt['new_month']} | Meds: {appt['medicines_for_month']} mo | "
                f"Est: {appt['estimated_cost']}"
            )
            answer = input("Approve? (yes / no): ")
            result = clinic_graph.invoke(Command(resume=answer), config)

        print("Bot:", result["reply"])
    except Exception as e:
        print("Bot: Please provide your name, branch (Kakinada/Pithapuram), day, visit type, and medicine months.")
        print("   (Validation/Error:", e, ")")