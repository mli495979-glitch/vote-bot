import os
import re

from dotenv import load_dotenv

load_dotenv()

BOT_TOKEN = os.getenv("BOT_TOKEN")
if not BOT_TOKEN:
    raise RuntimeError("BOT_TOKEN is not set. Add it to .env or export it in your shell.")

DATABASE_URL = os.getenv("DATABASE_URL")
if not DATABASE_URL:
    raise RuntimeError("DATABASE_URL is not set.")

PHONE_HASH_SECRET = os.getenv("PHONE_HASH_SECRET")
if not PHONE_HASH_SECRET:
    raise RuntimeError("PHONE_HASH_SECRET is not set. Add it to .env or Railway Variables.")

# Telegram IDs of people who can use /stats (comma-separated in .env)
ADMIN_IDS = {int(x) for x in os.getenv("ADMIN_IDS", "").split(",") if x.strip()}

CHANNELS = [
    {"chat_id": "@Turtkul24news", "title": "1-kanal", "url": "https://t.me/Turtkul24news"},
    {"chat_id": "@turtkulhokim_uz", "title": "2-kanal", "url": "http://t.me/turtkulhokim_uz"},
]

# ══════════════════════════════════════════════════════════════════════════
#                              ГОЛОСОВАНИЯ
# ══════════════════════════════════════════════════════════════════════════
# Шаблон одного голосования (скопируйте блок "poll_2", чтобы добавить третье):
#
#   ключ ("poll_2")   — id голосования. Хранится в базе: латинские буквы, цифры
#                       и "_", БЕЗ пробелов и ":". Не меняйте после старта.
#   enabled           — True: голосование видно пользователям.
#                       False: скрыто (так можно заранее залить код, пока
#                       шаблон не заполнен).
#   button            — текст кнопки в меню выбора голосования
#   title             — заголовок над результатами
#   question          — вопрос (подпись под коллажем)
#   collage_file_id   — file_id картинки-коллажа. Получить: администратор
#                       отправляет боту картинку КАК ФОТО, бот отвечает file_id.
#                       Если оставить "" — бот покажет только текст без картинки.
#   candidates        — список (id, имя на кнопке). id хранится в базе, не меняйте
#                       после старта. Минимум 2 кандидата.
POLLS = {
    # ВАЖНО: "poll_1" — ваше текущее голосование. Его id кандидатов (cand_1 ... cand_6)
    # совпадают с теми, что были, поэтому уже собранные голоса сохранятся.
    "poll_1": {
        "enabled": True,
        "button": "🏆 Yilning eng yaxshi hokim o‘rinbosari",
        "title": "«Jayhun e’tirofi – 2026» natijalari",
        "question": "«Jayhun e’tirofi – 2026»: Yilning eng yaxshi hokim o‘rinbosari kim?",
        "collage_file_id": "AgACAgIAAxkBAAIpymsX8kvkQhHYXydSKIXprFGpcJgdAAKXJWsbf5DASFAiu_8oOid8AQADAgADeQADPQQ",
        "candidates": [
            ("cand_1", "Masharipov Mansur Ismailovich"),
            ("cand_2", "Sultanov Anvar Abdullayevich"),
            ("cand_3", "Yangibaev Bobur Xadjibaevich"),
            ("cand_4", "Jumabaeva Inobat Kurbanbaevna"),
            ("cand_5", "Ismailov Zaxriddin Nuriddinovich"),
            ("cand_6", "Ganiyev Arslon Rustamovich"),
        ],
    },
    # ── ШАБЛОН ВТОРОГО ГОЛОСОВАНИЯ: заполните и поставьте "enabled": True ──
    "poll_2": {
        "enabled": True,
        "button": "JAYHUN E’TIROFI – 2026 | TO‘RTKO‘L TUMANI ",
        "title": "«JAYHUN E’TIROFI – 2026 | TO‘RTKO‘L TUMANI»  natijalari",
        "question": "«Yilning eng mas’uliyatli kommunal va infratuzilma tashkiloti» 💡💧🔥🛣",
        "collage_file_id": "AgACAgIAAxkBAAIpyGsX8kVMNM9xDHFDEvBbQQKE2RF2AALLJmsbf5DASL58cr_WyHKZAQADAgADeQADPQQ",
        "candidates": [
            ("cand_1", "To‘rtko‘l tuman Elektr ta’minoti korxonasi — elektr energiyasi ta’minoti va tarmoqlarni yangilash bo‘yicha"),
            ("cand_2", "«To‘rtko‘ltumangaz» gaz ta’minoti bo‘limi — tabiiy va suyultirilgan gaz yetkazish hamda tizim barqarorligi bo‘yicha."),
            ("cand_3", "«Suv ta’minoti» tuman bo‘limi (Suvoqava) — aholini ichimlik suvi bilan ta’minlash va tarmoqlar xizmati bo‘yicha."),
            ("cand_4", "Obodonlashtirish boshqarmasi — tuman markazi va ko‘chalari tozaligi, ko‘kalamzorlashtirish va obodlik bo‘yicha."),
            ("cand_5", "Yo‘llardan foydalanish unitar korxonasi (Yo‘l xo‘jaligi) — yo‘llarni ta’mirlash, saqlash va infratuzilmani yaxshilash bo‘yicha."),
            ("cand_6", "«Toza hudud» DUK tuman filiali — maishiy chiqindilarni o‘z vaqtida tashish va ekologik tozalik bo‘yicha."),
        ],
    },
}

# Голоса, сохранённые до появления нескольких голосований, относятся к первому
DEFAULT_POLL_ID = next(iter(POLLS))

# ───────────────────────────── ТЕКСТЫ ─────────────────────────────
CHOOSE_POLL_TEXT = "Qaysi ovoz berishda qatnashmoqchisiz?\n\n👇 Birini tanlang:"
CHOOSE_CANDIDATE_TEXT = "👇 Nomzodni tanlang:"
POLL_CHOSEN_TEXT = "Tanlandi: {name}"


# ─────────────────── Проверка настроек и подготовка ───────────────────
_ID_RE = re.compile(r"^[A-Za-z0-9_]+$")


def _validate_and_prepare() -> None:
    for poll_id, poll in POLLS.items():
        if not _ID_RE.match(poll_id):
            raise RuntimeError(f"POLLS: id '{poll_id}' может содержать только буквы, цифры и _")

        cands = poll["candidates"]
        if len(cands) < 2:
            raise RuntimeError(f"{poll_id}: нужно минимум 2 кандидата")

        ids = [cid for cid, _ in cands]
        if len(set(ids)) != len(ids):
            raise RuntimeError(f"{poll_id}: id кандидатов повторяются")

        for cid in ids:
            if not _ID_RE.match(cid):
                raise RuntimeError(f"{poll_id}: id кандидата '{cid}' может содержать только буквы, цифры и _")
            # ограничение Telegram на callback_data — 64 байта
            if len(f"vote:{poll_id}:{cid}".encode()) > 64:
                raise RuntimeError(f"{poll_id}/{cid}: id слишком длинные (callback_data > 64 байт)")

        # Подпись под коллажем: вопрос + нумерованный список кандидатов
        # Подпись под коллажем: только вопрос, кандидаты показываются кнопками
        caption = poll["question"]
        if poll.get("collage_file_id") and len(caption) > 1024:
            raise RuntimeError(f"{poll_id}: подпись под картинкой {len(caption)} символов, максимум 1024")
        poll["caption"] = caption


_validate_and_prepare()

# Только включённые голосования (их видят пользователи)
ACTIVE_POLLS = {pid: p for pid, p in POLLS.items() if p["enabled"]}
if not ACTIVE_POLLS:
    raise RuntimeError("Ни одно голосование не включено (enabled: True)")
