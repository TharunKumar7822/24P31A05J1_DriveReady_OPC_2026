import csv
import os
from dotenv import load_dotenv
from langchain_groq import ChatGroq

load_dotenv()
llm = ChatGroq(model="openai/gpt-oss-20b", temperature=0.2, max_retries=3)

def calculate_estimate(new_month: bool, medicines_for_month: int) -> str:
    consult_min, consult_max = (200, 300) if new_month else (0, 0)
    total_min = consult_min + medicines_for_month * 700
    total_max = consult_max + medicines_for_month * 800
    return f"Rs {total_min}-{total_max} (depends upon the health problem)"

def save_appointment(appt: dict, path: str = "data/appointments.csv") -> None:
    """Append one doctor-approved appointment to the CSV file."""
    os.makedirs("data", exist_ok=True)
    is_new = not os.path.exists(path)
    with open(path, "a", newline="") as f:
        writer = csv.DictWriter(
            f,
            fieldnames=["patient_name", "branch", "day", "new_month", "medicines_for_month", "estimated_cost"]
        )
        if is_new:
            writer.writeheader()
        writer.writerow(appt)