from aiogram import Router, F, types

import database as db
from config import ACTIVE_POLLS, DEFAULT_POLL_ID
from handlers.captcha import PASSED, send_captcha
from keyboards.reply_inline import get_results_keyboard
from utils import is_subscribed, get_results_text, safe_answer, safe_edit

router = Router()


def _parse_vote(data: str) -> tuple[str, str] | None:
    """'vote:<poll_id>:<cand_id>' → (poll_id, cand_id).
    Старый формат 'vote:<cand_id>' (сообщения, отправленные до обновления) → первое голосование."""
    parts = data.split(":")
    if len(parts) == 3:
        return parts[1], parts[2]
    if len(parts) == 2:
        return DEFAULT_POLL_ID, parts[1]
    return None


@router.callback_query(F.data.startswith("vote:"))
async def process_vote(callback: types.CallbackQuery):
    user_id = callback.from_user.id

    parsed = _parse_vote(callback.data)
    poll = ACTIVE_POLLS.get(parsed[0]) if parsed else None
    if poll is None:
        await safe_answer(callback, "Bu ovoz berish topilmadi yoki yopilgan.", show_alert=True)
        return
    poll_id, cand_id = parsed

    name = dict(poll["candidates"]).get(cand_id)
    if name is None:
        await safe_answer(callback, "Noma'lum nomzod.", show_alert=True)
        return
    if not await db.is_registered(user_id):
        await safe_answer(callback, "Avval tasdiqlashdan o'ting: /start", show_alert=True)
        return
    if not await is_subscribed(callback.bot, user_id):
        await safe_answer(callback, "Siz kanaldan chiqib ketgansiz. Qaytadan obuna bo'ling.", show_alert=True)
        return

    if (user_id, poll_id) not in PASSED:
        await safe_answer(callback, "Avval captchadan o'ting.", show_alert=True)
        await send_captcha(callback.bot, user_id, poll_id)
        return

    if not await db.add_vote(user_id, poll_id, cand_id):
        await safe_answer(callback, "Siz bu ovoz berishda allaqachon qatnashgansiz.", show_alert=True)
        return

    # Шаг 5: результаты именно того голосования, в котором проголосовал пользователь
    results = await get_results_text(poll_id)
    text = f"🎉 Rahmat! Ovozingiz «{name}» uchun hisobga olindi.\n\n{results}"
    keyboard = get_results_keyboard(poll_id)

    if not await safe_edit(callback, text, keyboard):
        # исходное сообщение недоступно — отправляем новое
        await callback.bot.send_message(user_id, text, reply_markup=keyboard)
    await safe_answer(callback)
