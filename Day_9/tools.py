
import os
import csv
import logging
import smtplib
from pathlib import Path
from email.message import EmailMessage

import gspread
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent

load_dotenv(BASE_DIR / ".env", override=True)

log = logging.getLogger("team")

# Google Sheets connection
credentials_path = BASE_DIR / "credentials.json"

gc = gspread.service_account(
    filename=str(credentials_path)
)

sheet_id = os.getenv("SHEET_ID")

if not sheet_id:
    raise ValueError("SHEET_ID is missing from .env")

sheet = gc.open_by_key(sheet_id).sheet1


def save_order_csv(order: dict) -> None:
    """Save an order to a local CSV backup."""

    data_dir = BASE_DIR / "data"
    data_dir.mkdir(exist_ok=True)

    path = data_dir / "orders.csv"

    fields = [
        "name", "item", "qty",
        "date", "eggless", "total"
    ]

    is_new = not path.exists()

    with open(path, "a", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=fields)

        if is_new:
            writer.writeheader()

        writer.writerow(order)


def save_order(order: dict) -> None:
    """Save an order to Google Sheets, with CSV fallback."""

    row = [
        order["name"],
        order["item"],
        order["qty"],
        order["date"],
        order["eggless"],
        order["total"]
    ]

    try:
        sheet.append_row(row)
        log.info("Order saved to Google Sheets")

    except Exception:
        log.exception("Google Sheets failed; using CSV backup")
        save_order_csv(order)


def send_email(to: str, subject: str, body: str) -> None:
    """Send an email using Gmail SMTP."""

    email_address = os.getenv("GMAIL_ADDRESS")
    app_password = os.getenv("GMAIL_APP_PASSWORD")

    if not email_address or not app_password:
        log.warning("Gmail credentials are missing")
        return

    msg = EmailMessage()

    msg["From"] = email_address
    msg["To"] = to
    msg["Subject"] = subject

    msg.set_content(body)

    try:
        with smtplib.SMTP_SSL("smtp.gmail.com", 465) as server:
            server.login(email_address, app_password)
            server.send_message(msg)

        log.info("Email sent successfully")

    except Exception:
        log.exception("Email sending failed")
