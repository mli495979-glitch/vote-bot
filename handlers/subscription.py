import asyncio
import logging

from aiogram import Bot, Router, F, types
from aiogram.enums import ChatMemberStatus
from aiogram.exceptions import TelegramBadRequest, TelegramForbiddenError
from aiogram.types import FSInputFile, InputMediaPhoto

import database as db
from config import CHANNELS, CANDIDATES, VOTE_QUESTION, CHOOSE_TEXT
from keyboards.reply_inline import get_voting_keyboard

router = Router()
log = logging.getLogger(__name__)

_photo_ids: list[str] = []
_photo_lock = asyncio.Lock()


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
    # Первый раз загружаем файлы, дальше используем file_id от Telegram
    async with _photo_lock:
        if not _photo_ids:
            media = [
                InputMediaPhoto(
                    media=FSInputFile(path),
                    caption=VOTE_QUESTION if i == 0 else None,
                )
                for i, (_, _, path) in enumerate(CANDIDATES)
            ]
            sent = await message.answer_media_group(media)
            _photo_ids.extend(m.photo[-1].file_id for m in sent)
            return

    media = [
        InputMediaPhoto(media=fid, caption=VOTE_QUESTION if i == 0 else None)
        for i, fid in enumerate(_photo_ids)
    ]
    await message.answer_media_group(media)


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

    await callback.answer()  # сразу убираем «часики» на кнопке
    try:
        await callback.message.edit_text("✅ Obuna tasdiqlandi!")
    except TelegramBadRequest:
        pass

    await send_candidates_album(callback.message)
    await callback.message.answer(CHOOSE_TEXT, reply_markup=get_voting_keyboard())