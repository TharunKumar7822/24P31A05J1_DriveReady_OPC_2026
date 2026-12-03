
import os
import logging
from pathlib import Path

from dotenv import load_dotenv
from langchain_groq import ChatGroq
from langchain.tools import tool
from langgraph.prebuilt import create_react_agent
from langgraph.checkpoint.memory import MemorySaver

import chromadb

from tools import save_order, save_order_csv, send_email

# Load environment variables
BASE_DIR = Path(__file__).resolve().parent

load_dotenv(BASE_DIR / ".env", override=True)

log = logging.getLogger("team")


# --------------------------------
# AI MODEL
# --------------------------------

groq_api_key = os.getenv("GROQ_API_KEY")

if not groq_api_key:
    raise ValueError("GROQ_API_KEY is missing from .env")

llm = ChatGroq(
    model="openai/gpt-oss-120b",
    temperature=0.2,
    max_retries=3,
    api_key=groq_api_key
)


# --------------------------------
# BAKERY MENU
# --------------------------------

MENU = {
    "plum cake": 500,
    "chocolate cake": 650,
    "cupcake": 80
}


# --------------------------------
# OPENING HOURS
# --------------------------------

HOURS = {
    "monday": "9 am to 8 pm",
    "tuesday": "9 am to 8 pm",
    "wednesday": "9 am to 8 pm",
    "thursday": "9 am to 8 pm",
    "friday": "9 am to 8 pm",
    "saturday": "9 am to 8 pm",
    "sunday": "10 am to 6 pm"
}


# --------------------------------
# FREQUENTLY ASKED QUESTIONS
# --------------------------------

FAQS = {
    "delivery": "We deliver within 5 km of the bakery. Delivery is Rs 50, free for orders above Rs 1,000.",
    "payment": "We accept UPI and cash. Orders above Rs 1,000 need a 50% advance by UPI.",
    "cancellation": "Cancellation is free up to 12 hours before pickup. After that, the advance is not refunded.",
    "photo_cake": "Photo cakes and custom designs need 48 hours' notice.",
    "notice": "Regular orders need 24 hours' notice.",
    "eggless": "All our cakes have eggless versions at the same price.",
    "allergens": "Plum cake contains nuts and dried fruit. Cupcakes and chocolate cake are nut-free.",
    "storage": "Keep cakes in the fridge and eat them within 3 days.",
    "message": "A message on the cake is free, up to 20 letters.",
    "candles": "Candles are free with every cake.",
    "discounts": "Bulk-order discounts need the owner's approval.",
    "pickup": "Pickup is during opening hours: Monday to Saturday 9 am to 8 pm, Sunday 10 am to 6 pm."
}


# --------------------------------
# CHROMADB
# --------------------------------

chroma_client = chromadb.PersistentClient(
    path=str(BASE_DIR / "data" / "chroma")
)

faq_collection = chroma_client.get_or_create_collection(
    name="sweet_crumbs_faq"
)

faq_collection.upsert(
    ids=list(FAQS.keys()),
    documents=list(FAQS.values())
)


# --------------------------------
# AI TOOLS
# --------------------------------

@tool
def get_price(item: str, qty: int = 1) -> str:
    """Get the price of bakery items.

    Args:
        item: Cake name, such as plum cake, chocolate cake or cupcake.
        qty: Quantity requested.
    """

    if qty < 1:
        return "Quantity must be at least 1."

    price = MENU.get(item.lower().strip())

    if price is None:
        return (
            f"{item} is not available. "
            f"Our menu includes: {', '.join(MENU.keys())}."
        )

    return f"{qty} x {item} = Rs {price * qty}"


@tool
def is_open(day: str) -> str:
    """Check the bakery opening hours for a day."""

    hours = HOURS.get(day.lower().strip())

    if not hours:
        return "Please provide a valid day of the week."

    return f"We are open {hours} on {day}."


@tool
def search_faq(question: str) -> str:
    """Search bakery policies about delivery, payment, cancellation,
    photo cakes, allergens, storage, candles and cake messages."""

    results = faq_collection.query(
        query_texts=[question],
        n_results=3
    )

    documents = results.get("documents", [[]])[0]

    if not documents:
        return "I couldn't find an answer to that question."

    return "\n".join(documents)


# --------------------------------
# AGENT INSTRUCTIONS
# --------------------------------

SYSTEM_PROMPT = """
You are the friendly AI assistant for Sweet Crumbs bakery.

Your responsibilities:

1. Answer customer questions politely.
2. Help customers understand the cake menu.
3. Use get_price for all price calculations.
4. Use is_open for opening hours.
5. Use search_faq for bakery policies.
6. Never invent prices or policies.
7. All prices are in Indian Rupees (Rs).
8. Ask customers for clarification when information is missing.
9. Be concise, friendly and professional.
10. Do not claim an order has been placed or approved.
    This version does not yet implement order placement.
11. If you don't know something, tell the customer honestly.

Bakery menu:
- Plum cake: Rs 500
- Chocolate cake: Rs 650
- Cupcake: Rs 80

Be helpful and welcoming.
"""


# --------------------------------
# LANGGRAPH AGENT
# --------------------------------

memory = MemorySaver()

tools = [
    get_price,
    is_open,
    search_faq
]

graph = create_react_agent(
    model=llm,
    tools=tools,
    prompt=SYSTEM_PROMPT,
    checkpointer=memory
)

log.info("Sweet Crumbs AI agent initialized successfully")
