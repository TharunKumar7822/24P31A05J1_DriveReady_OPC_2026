import csv
import os
import chromadb
from dotenv import load_dotenv
from langchain_groq import ChatGroq
from langchain.tools import tool

load_dotenv()
llm = ChatGroq(model="openai/gpt-oss-20b", temperature=0.2, max_retries=3)

CLINIC_FAQS = {
    "branches": "Surya Homoeo Clinic has two branches: Kakinada and Pithapuram.",
    "sunday_closed": "Both Kakinada and Pithapuram branches are closed on Sundays.",
    "new_consultation": "New consultation or new-month visit fee is Rs 200 to Rs 300.",
    "followup_policy": "Follow-up visits within the same calendar month are completely free.",
    "medicine_cost": "Monthly homeopathic medicines usually cost Rs 700 to Rs 800, depending upon the patient's health problem.",
    "diet_rules": "Avoid strong coffee, raw onion, raw garlic, and mint 30 minutes before and after taking homeopathic doses.",
    "storage_rules": "Store homeopathic pills in a cool, dry place away from direct sunlight and strong perfumes.",
    "payment_modes": "Both branches accept cash and UPI payments (GPay, PhonePe, Paytm).",
    "online_consult": "Follow-up consultations can be arranged over phone or WhatsApp for outstation patients with courier medicine delivery.",
    "emergency_policy": "For acute medical emergencies, visit the nearest emergency hospital immediately."
}

client = chromadb.PersistentClient(path="data/chroma")
faq_collection = client.get_or_create_collection(name="surya_clinic_faq")
faq_collection.upsert(ids=list(CLINIC_FAQS.keys()), documents=list(CLINIC_FAQS.values()))

@tool
def get_branch_timings(branch: str, day: str) -> str:
    """Check operating hours for Surya Homoeo Clinic at 'kakinada' or 'pithapuram' on a given day."""
    b, d = branch.strip().lower(), day.strip().lower()
    if d == "sunday":
        return "Both Kakinada and Pithapuram branches are closed on Sundays."
    if b == "kakinada":
        return "Kakinada timings: 10:00 AM to 2:30 PM" if d == "wednesday" else "Kakinada timings: 4:00 PM to 9:30 PM"
    if b == "pithapuram":
        return "Pithapuram timings: 4:00 PM to 9:00 PM" if d == "wednesday" else "Pithapuram timings: 10:00 AM to 2:30 PM"
    return "Available branches are Kakinada and Pithapuram."

@tool
def estimate_clinic_cost(new_month: bool, medicines_for_month: int = 1) -> str:
    """Estimate total cost in Rs for consultation and monthly homeopathic medicines."""
    consult_min, consult_max = (200, 300) if new_month else (0, 0)
    total_min = consult_min + medicines_for_month * 700
    total_max = consult_max + medicines_for_month * 800
    return f"Rs {total_min}-{total_max} (depends upon the health problem)"

@tool
def search_clinic_faq(question: str) -> str:
    """Search Surya Homoeo Clinic policies, diet rules, pill storage, payment modes, and courier consult info."""
    res = faq_collection.query(query_texts=[question], n_results=3)
    return "\n".join(res["documents"][0])

def calculate_estimate(new_month: bool, medicines_for_month: int) -> str:
    consult_min, consult_max = (200, 300) if new_month else (0, 0)
    total_min = consult_min + medicines_for_month * 700
    total_max = consult_max + medicines_for_month * 800
    return f"Rs {total_min}-{total_max} (depends upon the health problem)"

def save_appointment(appt: dict, path: str = "data/appointments.csv") -> None:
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