import asyncio
import logging
import os
import time

from aiogram import Bot, types
from aiogram.enums import ChatMemberStatus
from aiogram.exceptions import (
    TelegramAPIError, TelegramBadRequest, TelegramForbiddenError,
    TelegramNetworkError, TelegramRetryAfter,
)

import database as db
from config import CHANNELS, POLLS

log = logging.getLogger(__name__)

# Аварийная пауза: VOTING_PAUSED=1 в Railway Variables, либо команды /pause и /resume
VOTING_STATE = {"paused": os.getenv("VOTING_PAUSED") == "1"}


class SubscriptionCheckError(Exception):
    """Telegram не ответил на проверку подписки (сеть/лимиты), хотя попытки были."""


# ───────────────────────── Проверка подписки ─────────────────────────
async def _in_channel(bot: Bot, chat_id: str, user_id: int) -> bool:
    member = None
    for attempt in range(3):
        try:
            member = await bot.get_chat_member(chat_id, user_id)
            break
        except (TelegramBadRequest, TelegramForbiddenError):
            # бот не админ в канале или неверный chat_id
            log.exception("Could not check subscription for %s", chat_id)
            return False
        except TelegramRetryAfter as e:
            await asyncio.sleep(min(e.retry_after, 3))
        except TelegramNetworkError:
            await asyncio.sleep(0.5 * (attempt + 1))

    if member is None:
        raise SubscriptionCheckError(chat_id)

    if member.status in (ChatMemberStatus.LEFT, ChatMemberStatus.KICKED):
        return False
    if member.status == ChatMemberStatus.RESTRICTED and not member.is_member:
        return False
    return True


_SUB_OK: dict[int, float] = {}
SUB_CACHE_TTL = 300  # секунд: подтверждённую подписку не перепроверяем


async def is_subscribed(bot: Bot, user_id: int) -> bool:
    if os.getenv("SKIP_SUBSCRIPTION") == "1":   # ТОЛЬКО ДЛЯ ТЕСТА (в .env тестового бота)
        return True

    now = time.time()
    if _SUB_OK.get(user_id, 0) > now:
        return True

    results = await asyncio.gather(
        *(_in_channel(bot, ch["chat_id"], user_id) for ch in CHANNELS)
    )
    ok = all(results)
    if ok:
        if len(_SUB_OK) > 20000:
            for k in [k for k, t in _SUB_OK.items() if t < now]:
                _SUB_OK.pop(k, None)
        _SUB_OK[user_id] = now + SUB_CACHE_TTL
    return ok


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
    """callback.answer(), который не падает ни на какой ошибке Telegram."""
    try:
        await callback.answer(text, show_alert=show_alert)
    except TelegramAPIError:
        pass


async def safe_edit(callback: types.CallbackQuery, text: str, reply_markup=None) -> bool:
    """Редактирует сообщение. False — если не удалось."""
    msg = callback.message
    if not isinstance(msg, types.Message):
        return False
    try:
        await msg.edit_text(text, reply_markup=reply_markup)
        return True
    except TelegramRetryAfter as e:
        await asyncio.sleep(min(e.retry_after, 5))
        try:
            await msg.edit_text(text, reply_markup=reply_markup)
            return True
        except TelegramAPIError:
            return False
    except TelegramAPIError:
        return False