import os
from dotenv import load_dotenv

load_dotenv()

BOT_TOKEN = os.getenv("BOT_TOKEN")
if not BOT_TOKEN:
    raise RuntimeError("BOT_TOKEN is not set. Add it to .env or export it in your shell.")

DATABASE_URL = os.getenv("DATABASE_URL")
if not DATABASE_URL:
    raise RuntimeError("DATABASE_URL is not set. Add it to .env or Railway Variables.")

PHONE_HASH_SECRET = os.getenv("PHONE_HASH_SECRET")
if not PHONE_HASH_SECRET:
    raise RuntimeError("PHONE_HASH_SECRET is not set. Add it to .env or Railway Variables.")

# Telegram IDs of people who can use /stats (comma-separated in .env)
ADMIN_IDS = {int(x) for x in os.getenv("ADMIN_IDS", "").split(",") if x.strip()}

CHANNELS = [
    {"chat_id": "@Turtkul24news", "title": "1-kanal", "url": "https://t.me/Turtkul24news"},
    {"chat_id": "@Kar24Uz", "title": "2-kanal", "url": "https://t.me/kar24uz"},
    {"chat_id": "@@turtkulhokim_uz", "title": "3-kanal", "url": "http://t.me/turtkulhokim_uz"}
]
