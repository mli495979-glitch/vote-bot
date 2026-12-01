import os
from dotenv import load_dotenv

load_dotenv()

BOT_TOKEN = os.getenv("BOT_TOKEN")
if not BOT_TOKEN:
    raise RuntimeError("BOT_TOKEN is not set. Add it to .env or export it in your shell.")

DATABASE_URL = os.getenv("DATABASE_URL")
if not DATABASE_URL:
    raise RuntimeError("DATABASE_URL is not set.")

# (id, имя, путь к фото). id хранится в базе, не меняйте его во время голосования.
# Третье поле больше не используется (бот отправляет коллаж по COLLAGE_FILE_ID).
CANDIDATES = [
    ("cand_1", "Masharipov Mansur Ismailovich", ""),
    ("cand_2", "Sultanov Anvar Abdullayevich", ""),
    ("cand_3", "Yangibaev Bobur Xadjibaevich", ""),
    ("cand_4", "Jumabaeva Inobat Kurbanbaevna", ""),
    ("cand_5", "Ismailov Zaxriddin Nuriddinovich", ""),
    ("cand_6", "Ganiyev Arslon Rustamovich", ""),
]
CANDIDATE_NAMES = {cid: name for cid, name, _ in CANDIDATES}

VOTE_QUESTION = "«Jayhun e’tirofi – 2026»: Yilning eng yaxshi hokim o‘rinbosari kim?"
CHOOSE_TEXT = "👇 Nomzodni tanlang:"

# file_id коллажа: отправьте картинку боту (как фото), он вернёт file_id
COLLAGE_FILE_ID = "AgACAgIAAxkBAAICMWsPLEUz9bHnORfZQz45cEg6B1EIAAIuMWsbHTF5SM1G5nvmV8ONAQADAgADeQADPQQ"
COLLAGE_CAPTION = VOTE_QUESTION + "\n\n" + "\n".join(
    f"{i}. {name}" for i, (_, name, _) in enumerate(CANDIDATES, start=1)
)

PHONE_HASH_SECRET = os.getenv("PHONE_HASH_SECRET")
if not PHONE_HASH_SECRET:
    raise RuntimeError("PHONE_HASH_SECRET is not set. Add it to .env or Railway Variables.")

# Telegram IDs of people who can use /stats (comma-separated in .env)
ADMIN_IDS = {int(x) for x in os.getenv("ADMIN_IDS", "").split(",") if x.strip()}

CHANNELS = [
    {"chat_id": "@Turtkul24news", "title": "1-kanal", "url": "https://t.me/Turtkul24news"},
    {"chat_id": "@turtkulhokim_uz", "title": "2-kanal", "url": "http://t.me/turtkulhokim_uz"}
]