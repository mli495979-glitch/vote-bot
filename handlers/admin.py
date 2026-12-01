from aiogram import Router, F, types
from aiogram.filters import Command

import database as db
from config import ADMIN_IDS, CANDIDATES

router = Router()
router.message.filter(F.chat.type == "private", F.from_user.id.in_(ADMIN_IDS))


@router.message(Command("stats"))
async def stats_handler(message: types.Message):
    s = await db.get_stats()
    total = s["voted"]

    ranked = sorted(CANDIDATES, key=lambda c: s["results"].get(c[0], 0), reverse=True)
    lines = []
    for cand_id, name, _ in ranked:
        n = s["results"].get(cand_id, 0)
        pct = round(n / total * 100, 1) if total else 0
        lines.append(f"• {name}: {n} ({pct}%)")

    await message.answer(
        "📊 Ovoz berish statistikasi\n\n"
        f"👤 Ro'yxatdan o'tganlar: {s['registered']}\n"
        f"🗳 Ovoz berganlar: {total}\n\n"
        + "\n".join(lines)
    )