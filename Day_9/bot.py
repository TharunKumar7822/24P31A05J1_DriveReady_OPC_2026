
import os
import asyncio
import logging
from pathlib import Path

from dotenv import load_dotenv

# Load .env before importing the agent
BASE_DIR = Path(__file__).resolve().parent

load_dotenv(BASE_DIR / ".env", override=True)

from telegram import Update
from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    ContextTypes,
    filters
)

from langgraph.errors import GraphRecursionError

from team import graph


# --------------------------------
# LOGGING
# --------------------------------

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(message)s",
    handlers=[
        logging.FileHandler(BASE_DIR / "team.log", encoding="utf-8"),
        logging.StreamHandler()
    ]
)

logging.getLogger("httpx").setLevel(logging.WARNING)

log = logging.getLogger("team")


# --------------------------------
# ENVIRONMENT VARIABLES
# --------------------------------

BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")

if not BOT_TOKEN:
    raise ValueError("TELEGRAM_BOT_TOKEN is missing from .env")


# --------------------------------
# LANGGRAPH EXECUTION
# --------------------------------

def run_team(message: str, chat_id: int) -> str:

    config = {
        "configurable": {
            "thread_id": str(chat_id)
        },
        "recursion_limit": 15
    }

    result = graph.invoke(
        {
            "messages": [
                {
                    "role": "user",
                    "content": message
                }
            ]
        },
        config=config
    )

    messages = result.get("messages", [])

    if not messages:
        return "Sorry, I couldn't generate a response."

    response = messages[-1].content

    if isinstance(response, str):
        return response

    if isinstance(response, list):
        return "\n".join(
            str(part.get("text", ""))
            for part in response
            if isinstance(part, dict)
        )

    return str(response)


# --------------------------------
# START COMMAND
# --------------------------------

async def start(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE
) -> None:

    await update.message.reply_text(
        "Hello! Welcome to Sweet Crumbs bakery! 🎂\n\n"
        "I'm your AI bakery assistant.\n\n"
        "You can ask me about:\n"
        "• Cake prices\n"
        "• Opening hours\n"
        "• Delivery\n"
        "• Payment policies\n"
        "• Eggless cakes\n\n"
        "How can I help you today?"
    )


# --------------------------------
# CHAT ID COMMAND
# --------------------------------

async def myid(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE
) -> None:

    await update.message.reply_text(
        f"Your Telegram chat ID is: {update.effective_chat.id}"
    )


# --------------------------------
# CUSTOMER MESSAGES
# --------------------------------

async def on_message(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE
) -> None:

    if not update.message or not update.message.text:
        return

    chat_id = update.effective_chat.id
    message = update.message.text.strip()

    if not message:
        return

    await context.bot.send_chat_action(
        chat_id=chat_id,
        action="typing"
    )

    log.info("Message received from chat %s", chat_id)

    try:
        response = await asyncio.to_thread(
            run_team,
            message,
            chat_id
        )

        # Telegram message limit is 4096 characters
        for start_index in range(0, len(response), 4000):
            await update.message.reply_text(
                response[start_index:start_index + 4000]
            )

    except GraphRecursionError:
        await update.message.reply_text(
            "Sorry, your request was too complex. "
            "Please try asking in a simpler way."
        )

    except Exception:
        log.exception("Error processing Telegram message")

        await update.message.reply_text(
            "Sorry, something went wrong. "
            "Please try again in a moment."
        )


# --------------------------------
# MAIN APPLICATION
# --------------------------------

def main():

    app = (
        Application.builder()
        .token(BOT_TOKEN)
        .build()
    )

    app.add_handler(
        CommandHandler("start", start)
    )

    app.add_handler(
        CommandHandler("myid", myid)
    )

    app.add_handler(
        MessageHandler(
            filters.TEXT & ~filters.COMMAND,
            on_message
        )
    )

    log.info("Sweet Crumbs Telegram bot is starting...")

    app.run_polling(
        allowed_updates=Update.ALL_TYPES
    )


if __name__ == "__main__":
    main()
