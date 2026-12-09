"""Выбор голосования, показ выбранного голосования и результатов.

Этот модуль НЕ импортирует другие handlers (чтобы не было циклических импортов):
его функции вызывают start.py и subscription.py.
"""
import logging

from aiogram import Bot, Router, F, types
from aiogram.exceptions import TelegramBadRequest

import database as db
from config import (
    ACTIVE_POLLS, POLLS, CHOOSE_POLL_TEXT, CHOOSE_CANDIDATE_TEXT, POLL_CHOSEN_TEXT,
)
from handlers.captcha import PASSED, send_captcha, check_answer
from keyboards.reply_inline import get_polls_keyboard, get_voting_keyboard, get_results_keyboard
from utils import is_subscribed, get_results_text, safe_answer, safe_edit

router = Router()
log = logging.getLogger(__name__)


# ───────────────────────── Функции показа (их вызывают другие модули) ─────────────────────────
async def show_menu(bot: Bot, user_id: int) -> None:
    """Меню «какое голосование выбрать»."""
    voted = await db.get_voted_polls(user_id)
    await bot.send_message(user_id, CHOOSE_POLL_TEXT, reply_markup=get_polls_keyboard(voted))


async def open_poll(bot: Bot, user_id: int, poll_id: str) -> None:
    """Само голосование: коллаж + кнопки. Если уже голосовал — сразу результаты."""
    poll = POLLS[poll_id]

    if await db.has_voted(user_id, poll_id):
        results = await get_results_text(poll_id)
        await bot.send_message(
            user_id,
            f"Siz bu ovoz berishda allaqachon qatnashgansiz. Rahmat!\n\n{results}",
            reply_markup=get_results_keyboard(poll_id),
        )
        return

    # Капча — до показа кандидатов
    if (user_id, poll_id) not in PASSED:
        await send_captcha(bot, user_id, poll_id)
        return

    keyboard = get_voting_keyboard(poll_id)

    if poll["collage_file_id"]:
        try:
            await bot.send_photo(user_id, poll["collage_file_id"], caption=poll["caption"])
        except TelegramBadRequest:
            # неверный/чужой file_id — не ломаем голосование, показываем текстом
            log.exception("Bad collage_file_id for %s", poll_id)
        else:
            await bot.send_message(user_id, CHOOSE_CANDIDATE_TEXT, reply_markup=keyboard)
            return

    await bot.send_message(
        user_id, f"{poll['caption']}\n\n{CHOOSE_CANDIDATE_TEXT}", reply_markup=keyboard
    )


async def show_menu_or_poll(bot: Bot, user_id: int) -> None:
    """После подписки всегда показываем выбор голосования."""
    await show_menu(bot, user_id)


# ───────────────────────── Проверка доступа ─────────────────────────
async def _access_ok(callback: types.CallbackQuery) -> bool:
    """Пользователь должен быть зарегистрирован и подписан на каналы."""
    user_id = callback.from_user.id
    if not await db.is_registered(user_id):
        await safe_answer(callback, "Avval tasdiqlashdan o'ting: /start", show_alert=True)
        return False
    if not await is_subscribed(callback.bot, user_id):
        await safe_answer(callback, "Obunani tekshiring: /start", show_alert=True)
        return False
    return True


# ───────────────────────── Обработчики кнопок ─────────────────────────
@router.callback_query(F.data.startswith("poll:"))
async def choose_poll(callback: types.CallbackQuery):
    poll_id = callback.data.split(":", 1)[1]
    poll = ACTIVE_POLLS.get(poll_id)
    if poll is None:
        await safe_answer(callback, "Bu ovoz berish topilmadi yoki yopilgan.", show_alert=True)
        return
    if not await _access_ok(callback):
        return

    await safe_answer(callback)
    # Убираем кнопки меню, чтобы не нажимали повторно
    await safe_edit(callback, POLL_CHOSEN_TEXT.format(name=poll["button"]))
    await open_poll(callback.bot, callback.from_user.id, poll_id)


@router.callback_query(F.data == "menu")
async def back_to_menu(callback: types.CallbackQuery):
    if not await _access_ok(callback):
        return
    await safe_answer(callback)
    await show_menu(callback.bot, callback.from_user.id)


@router.callback_query(F.data.startswith("res:"))
async def refresh_results(callback: types.CallbackQuery):
    """Кнопка «Yangilash»: обновить результаты (только тем, кто в этом голосовании проголосовал)."""
    poll_id = callback.data.split(":", 1)[1]
    if poll_id not in POLLS:
        await safe_answer(callback, "Bu ovoz berish topilmadi.", show_alert=True)
        return
    if not await db.has_voted(callback.from_user.id, poll_id):
        await safe_answer(callback, "Natijalarni ko'rish uchun avval ovoz bering.", show_alert=True)
        return

    results = await get_results_text(poll_id)
    # если цифры не изменились, Telegram откажет в редактировании — это нормально
    await safe_edit(callback, results, get_results_keyboard(poll_id))
    await safe_answer(callback)


@router.callback_query(F.data.startswith("cap:"))
async def captcha_answer(callback: types.CallbackQuery):
    try:
        _, poll_id, value = callback.data.split(":")
        value = int(value)
    except ValueError:
        await safe_answer(callback)
        return

    user_id = callback.from_user.id
    if poll_id not in ACTIVE_POLLS:
        await safe_answer(callback, "Bu ovoz berish topilmadi yoki yopilgan.", show_alert=True)
        return
    if not await _access_ok(callback):
        return

    result = check_answer(user_id, poll_id, value)
    if result is True:
        await safe_answer(callback)
        await safe_edit(callback, "✅ To'g'ri!")
        await open_poll(callback.bot, user_id, poll_id)   # теперь покажет кандидатов
        return

    if result is False:
        await safe_answer(callback, "❌ Noto'g'ri. Yangi misol yuborildi.", show_alert=True)
    else:
        await safe_answer(callback)
    try:
        await callback.message.delete()
    except TelegramBadRequest:
        pass
    await send_captcha(callback.bot, user_id, poll_id)
