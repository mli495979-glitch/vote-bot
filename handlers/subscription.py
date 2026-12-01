import logging
from aiogram import Bot, Router, F, types
from aiogram.exceptions import TelegramBadRequest, TelegramForbiddenError
from aiogram.enums import ChatMemberStatus
from aiogram.types import FSInputFile, InputMediaPhoto

import database as db
from config import CHANNELS, CANDIDATES, VOTE_QUESTION, CHOOSE_TEXT
from keyboards.reply_inline import get_voting_keyboard

router = Router()
log = logging.getLogger(__name__)


async def is_subscribed(bot: Bot, user_id: int) -> bool:
    for ch in CHANNELS:
        try:
            member = await bot.get_chat_member(ch["chat_id"], user_id)
        except (TelegramBadRequest, TelegramForbiddenError):
            # бот не админ в канале или неверный chat_id
            log.exception("Could not check subscription for %s", ch["chat_id"])
            return False
        if member.status in (ChatMemberStatus.LEFT, ChatMemberStatus.KICKED):
            return False
        if member.status == ChatMemberStatus.RESTRICTED and not member.is_member:
            return False
    return True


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

    # Убираем кнопку «Проверить», чтобы альбом не отправлялся повторно
    try:
        await callback.message.edit_text("✅ Obuna tasdiqlandi!")
    except TelegramBadRequest:
        pass
    await callback.answer()

    media = [
        InputMediaPhoto(
            media=FSInputFile(path),
            caption=VOTE_QUESTION if i == 0 else None,
        )
        for i, (_, _, path) in enumerate(CANDIDATES)
    ]
    await callback.message.answer_media_group(media)
    await callback.message.answer(CHOOSE_TEXT, reply_markup=get_voting_keyboard())