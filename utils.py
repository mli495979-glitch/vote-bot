import asyncio
import logging
import os

from aiogram import Bot, types
from aiogram.enums import ChatMemberStatus
from aiogram.exceptions import TelegramBadRequest, TelegramForbiddenError

import database as db
from config import CHANNELS, POLLS

log = logging.getLogger(__name__)

# Аварийная пауза: VOTING_PAUSED=1 в Railway Variables, либо команды /pause и /resume
VOTING_STATE = {"paused": os.getenv("VOTING_PAUSED") == "1"}


# ───────────────────────── Проверка подписки ─────────────────────────
async def _in_channel(bot: Bot, chat_id: str, user_id: int) -> bool:
    try:
        member = await bot.get_chat_member(chat_id, user_id)
    except (TelegramBadRequest, TelegramForbiddenError):
        # бот не админ в канале или неверный chat_id
        log.exception("Could not check subscription for %s", chat_id)
        return False
    if member.status in (ChatMemberStatus.LEFT, ChatMemberStatus.KICKED):
        return False
    if member.status == ChatMemberStatus.RESTRICTED and not member.is_member:
        return False
    return True


async def is_subscribed(bot: Bot, user_id: int) -> bool:
    results = await asyncio.gather(
        *(_in_channel(bot, ch["chat_id"], user_id) for ch in CHANNELS)
    )
    return all(results)


# ───────────────────────── Текст результатов ─────────────────────────
async def get_results_text(poll_id: str) -> str:
    """Результаты одного голосования: кандидаты по убыванию числа голосов."""
    poll = POLLS[poll_id]
    counts = await db.get_poll_results(poll_id)

    # sorted() устойчивая: при равенстве голосов порядок как в config.py
    ranked = sorted(poll["candidates"], key=lambda c: counts.get(c[0], 0), reverse=True)
    lines = [
        f"{i}. {name} — {counts.get(cand_id, 0)}"
        for i, (cand_id, name) in enumerate(ranked, start=1)
    ]
    total = sum(counts.get(cand_id, 0) for cand_id, _ in poll["candidates"])

    return f"📊 {poll['title']}\n\n" + "\n".join(lines) + f"\n\n🗳 Jami ovozlar: {total}"


# ───────────────────── Безопасные обёртки над Telegram ─────────────────────
async def safe_answer(callback: types.CallbackQuery, text: str | None = None,
                      show_alert: bool = False) -> None:
    """callback.answer(), который не падает, если запрос уже устарел."""
    try:
        await callback.answer(text, show_alert=show_alert)
    except TelegramBadRequest:
        pass


async def safe_edit(callback: types.CallbackQuery, text: str, reply_markup=None) -> bool:
    """Редактирует сообщение с кнопкой. False — если не удалось
    (сообщение старое/удалено или текст не изменился)."""
    msg = callback.message
    if not isinstance(msg, types.Message):
        return False
    try:
        await msg.edit_text(text, reply_markup=reply_markup)
        return True
    except TelegramBadRequest:
        return False