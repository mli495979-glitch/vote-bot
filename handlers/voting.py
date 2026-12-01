from aiogram import Router, F, types

import database as db
from config import CANDIDATE_NAMES
from handlers.subscription import is_subscribed
from utils import get_results_text

router = Router()


@router.callback_query(F.data.startswith("vote:"))
async def process_vote(callback: types.CallbackQuery):
    user_id = callback.from_user.id
    cand_id = callback.data.split(":", 1)[1]

    name = CANDIDATE_NAMES.get(cand_id)
    if name is None:
        await callback.answer("Noma'lum nomzod.", show_alert=True)
        return
    if not await db.is_registered(user_id):
        await callback.answer("Avval tasdiqlashdan o'ting: /start", show_alert=True)
        return
    if not await is_subscribed(callback.bot, user_id):
        await callback.answer("Siz kanaldan chiqib ketgansiz. Qaytadan obuna bo'ling.", show_alert=True)
        return

    if await db.add_vote(user_id, cand_id):
        results = await get_results_text()
        await callback.message.edit_text(
            f"🎉 Rahmat! Ovozingiz «{name}» uchun hisobga olindi.\n\n{results}"
        )
        await callback.answer()
    else:
        await callback.answer("Siz allaqachon ovoz bergansiz.", show_alert=True)