from aiogram import Router, F, types

import database as db
from handlers.polls import show_menu_or_poll
from utils import is_subscribed, safe_answer, safe_edit

router = Router()


@router.callback_query(F.data == "check_sub")
async def check_subscription_handler(callback: types.CallbackQuery):
    user_id = callback.from_user.id

    if not await db.is_registered(user_id):
        await safe_answer(callback, "Avval telefon raqamingizni yuboring: /start", show_alert=True)
        return
    if not await is_subscribed(callback.bot, user_id):
        await safe_answer(callback, "❌ Siz barcha kanallarga obuna bo'lmagansiz!", show_alert=True)
        return

    await safe_answer(callback)
    # Убираем кнопку «Проверить», чтобы меню не отправлялось повторно
    await safe_edit(callback, "✅ Obuna tasdiqlandi!")

    # Шаг 3: выбор голосования (или сразу голосование, если оно одно)
    await show_menu_or_poll(callback.bot, user_id)
