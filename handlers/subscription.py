import asyncio
import logging

from aiogram import Bot, Router, F, types
from aiogram.enums import ChatMemberStatus
from aiogram.exceptions import TelegramBadRequest, TelegramForbiddenError

import database as db
from config import CHANNELS, COLLAGE_FILE_ID, COLLAGE_CAPTION, CHOOSE_TEXT
from keyboards.reply_inline import get_voting_keyboard

router = Router()
log = logging.getLogger(__name__)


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


async def send_candidates_album(message: types.Message) -> None:
    await message.answer_photo(COLLAGE_FILE_ID, caption=COLLAGE_CAPTION)


@router.callback_query(F.data == "check_sub")
async def check_subscription_handler(callback: types.CallbackQuery):
    user_id = callback.from_user.id

    if not await db.is_registered(user_id):
        await callback.answer("Avval telefon raqamingizni yuboring: /start", show_alert=True)
        return
    if await db.has_voted(user_id):
        await callback.answer("Siz allaqachon ovoz bergansiz.", show_alert=True)
        return
    if not await is_subscribed(callback.bot, user_id):
        await callback.answer("❌ Siz barcha kanallarga obuna bo'lmagansiz!", show_alert=True)
        return

    await callback.answer()
    try:
        await callback.message.edit_text("✅ Obuna tasdiqlandi!")
    except TelegramBadRequest:
        pass

    await send_candidates_album(callback.message)
    await callback.message.answer(CHOOSE_TEXT, reply_markup=get_voting_keyboard())