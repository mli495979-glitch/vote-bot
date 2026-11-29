import os
from dotenv import load_dotenv

load_dotenv()

BOT_TOKEN = os.getenv("BOT_TOKEN")
if not BOT_TOKEN:
    raise RuntimeError("BOT_TOKEN is not set. Add it to .env or export it in your shell.")

DB_PATH = os.getenv("DB_PATH", "votes.db")

# Telegram IDs of people who can use /stats (comma-separated in .env)
ADMIN_IDS = {int(x) for x in os.getenv("ADMIN_IDS", "").split(",") if x.strip()}

CHANNELS = [
    {"chat_id": "@Turtkul24news", "title": "Канал 1", "url": "https://t.me/Turtkul24news"},
    {"chat_id": "@Kar24Uz", "title": "Канал 2", "url": "https://t.me/kar24uz"},
]