from aiogram import Router, F, types
from aiogram.filters import Command

import database as db
from config import ADMIN_IDS

router = Router()
# Only admins, only in private chat. Everyone else is silently ignored.
router.message.filter(F.chat.type == "private", F.from_user.id.in_(ADMIN_IDS))


@router.message(Command("stats"))
async def stats_handler(message: types.Message):
    s = await db.get_stats()
    total = s["voted"]
    yes_pct = round(s["yes"] / total * 100, 1) if total else 0
    no_pct = round(s["no"] / total * 100, 1) if total else 0

    await message.answer(
        "📊 Ovoz berish statistikasi\n\n"
        f"👤 Ro'yxatdan o'tganlar: {s['registered']}\n"
        f"🗳 Ovoz berganlar: {total}\n\n"
        f"👍 Ha: {s['yes']} ({yes_pct}%)\n"
        f"👎 Yo'q: {s['no']} ({no_pct}%)"
    )