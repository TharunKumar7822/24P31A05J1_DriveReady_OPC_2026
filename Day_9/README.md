# Sweet Crumbs Home Bakery — Telegram Multi-Agent Bot (Day 9 Capstone)

A multi-agent assistant for **Sweet Crumbs Home Bakery** built with LangGraph, LangChain, Groq (`openai/gpt-oss-120b`), ChromaDB, `python-telegram-bot`, `gspread` (Google Sheets), and Gmail SMTP[cite: 5, 6, 7, 8, 9, 11].

## Architecture Overview

The core agent team (`team.py` and `agents.py`) stays focused on bakery logic, while external adapters in `bot.py` and `tools.py` handle real-world communication and record-keeping[cite: 5, 6, 7, 8, 11]:

* **Telegram Front Door (`bot.py`)**
  * Handles `/start` and `/myid` commands plus customer and owner text messages
  * Runs synchronous graph invocations via `asyncio.to_thread` so the bot stays responsive
  * Sends inline **Approve** / **Decline** buttons to `OWNER_CHAT_ID` when an order pauses at `owner_approval`, then resumes the same thread with `Command(resume=...)`[cite: 5, 7, 8, 11]
* **Team Supervisor & Graph (`team.py`)**
  * Routes owner requests (`Owner: ...`) to `marketing`, customer queries/orders to `sales`, and complete orders through `owner_approval` to `operations` (or `decline`)[cite: 5, 7, 8, 11]
* **Agents (`agents.py`)**
  * `sales`: answers questions using menu prices, opening hours, and FAQ search, and extracts structured `Order` details (`name`, `item`, `qty`, `date`, `eggless`)
  * `marketing`: drafts short promotional posts for the owner
  * `owner_approval`: pauses execution using `interrupt(...)` until the owner taps Approve or Decline
  * `operations`: saves approved orders, generates an invoice, and emails a copy to `OWNER_EMAIL`
* **Tools & Adapters (`tools.py`)**
  * Menu (`plum cake`, `chocolate cake`, `cupcake`), opening hours, and ChromaDB FAQ search (`data/chroma`)
  * `save_order(order)`: appends approved orders to Google Sheets via `gspread` using `credentials.json`, falling back to `data/orders.csv` if Sheets fails
  * `send_email(...)`: sends invoice emails over `smtp.gmail.com:465` using `SMTP_SSL`[cite: 6, 7, 11]

## Project Structure

```text
.
├── bot.py              # Telegram bot front door & owner approval buttons
├── team.py             # LangGraph supervisor & workflow graph
├── agents.py           # sales, marketing, owner_approval, operations, decline
├── tools.py            # LLM, menu, hours, ChromaDB FAQ, Google Sheets & Gmail helpers
├── requirements.txt    # Python dependencies
├── .env                # Environment secrets (do NOT commit)
├── .gitignore          # Ignores secrets, logs, and local data
└── credentials.json    # Google Cloud service account key (do NOT commit)
