import os

from aiogram import Router, F, types
from aiogram.filters import Command

import database as db
from config import ADMIN_IDS, POLLS
from handlers.captcha import PASSED
from utils import VOTING_STATE

router = Router()
router.message.filter(F.chat.type == "private", F.from_user.id.in_(ADMIN_IDS))


@router.message(Command("stats"))
async def stats_handler(message: types.Message):
    s = await db.get_stats()

    parts = [
        "📊 Ovoz berish statistikasi\n",
        f"👤 Ro'yxatdan o'tganlar: {s['registered']}",
        f"🗳 Kamida bitta ovoz berganlar: {s['voters']}",
        f"⏸ Pauza: {'ha' if VOTING_STATE['paused'] else 'yoq'}",
    ]

    for poll_id, poll in POLLS.items():
        counts = s["polls"].get(poll_id, {})
        total = sum(counts.get(cid, 0) for cid, _ in poll["candidates"])
        if not poll["enabled"] and total == 0:
            continue  # выключенное голосование без голосов не показываем

        ranked = sorted(poll["candidates"], key=lambda c: counts.get(c[0], 0), reverse=True)
        lines = []
        for cand_id, name in ranked:
            n = counts.get(cand_id, 0)
            pct = round(n / total * 100, 1) if total else 0
            lines.append(f"• {name}: {n} ({pct}%)")

        status = "" if poll["enabled"] else " (o'chirilgan)"
        parts.append(f"\n{poll['button']}{status}\nJami: {total}\n" + "\n".join(lines))

    await message.answer("\n".join(parts))


@router.message(Command("pause"))
async def pause_handler(message: types.Message):
    VOTING_STATE["paused"] = True
    await message.answer("⏸ Ovoz berish to'xtatildi.")


@router.message(Command("resume"))
async def resume_handler(message: types.Message):
    VOTING_STATE["paused"] = False
    await message.answer("▶️ Ovoz berish davom etmoqda.")


@router.message(Command("reset"))
async def reset_handler(message: types.Message):
    # Работает только если в .env стоит ALLOW_RESET=1 (на боевом боте НЕ ставьте!)
    if os.getenv("ALLOW_RESET") != "1":
        return
    uid = message.from_user.id
    await db.reset_user(uid)
    PASSED.difference_update({k for k in PASSED if k[0] == uid})
    await message.answer("🧹 Siz o'chirildingiz. /start bosing.")


# ВРЕМЕННО: отправьте боту фото, он вернёт file_id. После использования удалите.
@router.message(F.photo)
async def photo_file_id(message: types.Message):
    await message.answer(f"<code>{message.photo[-1].file_id}</code>", parse_mode="HTML")