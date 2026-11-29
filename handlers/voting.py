from aiogram import Router, F, types

import database as db
from handlers.subscription import is_subscribed

router = Router()


@router.callback_query(F.data.in_({"vote_yes", "vote_no"}))
async def process_vote(callback: types.CallbackQuery):
    user_id = callback.from_user.id
    choice = callback.data.removeprefix("vote_")  # "yes" / "no"

    if not await db.is_registered(user_id):
        await callback.answer("Avval tasdiqlashdan o'ting: /start", show_alert=True)
        return
    if not await is_subscribed(callback.bot, user_id):
        await callback.answer("Siz kanaldan chiqib ketgansiz. Qaytadan obuna bo'ling.", show_alert=True)
        return

    if await db.add_vote(user_id, choice):
        await callback.message.edit_text("🎉 Rahmat! Ovozingiz hisobga olindi.")
        await callback.answer()
    else:
        await callback.answer("Siz allaqachon ovoz bergansiz.", show_alert=True)