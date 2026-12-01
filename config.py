import os
from dotenv import load_dotenv

load_dotenv()

BOT_TOKEN = os.getenv("BOT_TOKEN")
if not BOT_TOKEN:
    raise RuntimeError("BOT_TOKEN is not set. Add it to .env or export it in your shell.")

DATABASE_URL = os.getenv("DATABASE_URL")
if not DATABASE_URL:
    raise RuntimeError("DATABASE_URL is not set.")

# (id, имя, путь к фото). id хранится в базе, не меняйте его во время голосования
CANDIDATES = [
    ("cand_1", "Masharipov Mansur Ismailovich", "photos/cand_1.jpg"),
    ("cand_2", "Sultanov Anvar Abdullayevich", "photos/cand_2.jpg"),
    ("cand_3", "Yangibaev Bobur Xadjibaevich", "photos/cand_3.jpg"),
    ("cand_4", "Jumabaeva Inobat Kurbanbaevna", "photos/cand_4.jpg"),
    ("cand_5", "Ismailov Zaxriddin Nuriddinovich", "photos/cand_5.jpg"),
    ("cand_6", "Ganiyev Arslon Rustamovich", "photos/cand_6.jpg"),
]
CANDIDATE_NAMES = {cid: name for cid, name, _ in CANDIDATES}

VOTE_QUESTION = "«Jayhun e’tirofi – 2026»: Yilning eng yaxshi hokim o‘rinbosari kim?"
CHOOSE_TEXT = "👇 Nomzodni tanlang:"

PHONE_HASH_SECRET = os.getenv("PHONE_HASH_SECRET")
if not PHONE_HASH_SECRET:
    raise RuntimeError("PHONE_HASH_SECRET is not set. Add it to .env or Railway Variables.")

# Telegram IDs of people who can use /stats (comma-separated in .env)
ADMIN_IDS = {int(x) for x in os.getenv("ADMIN_IDS", "").split(",") if x.strip()}

CHANNELS = [
    {"chat_id": "@Turtkul24news", "title": "1-kanal", "url": "https://t.me/Turtkul24news"},
    {"chat_id": "@turtkulhokim_uz", "title": "2-kanal", "url": "http://t.me/turtkulhokim_uz"}
]
