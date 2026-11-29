from aiogram import Router, F, types
from aiogram.filters import CommandStart
from aiogram.types import ReplyKeyboardRemove

import database as db
from config import CHANNELS
from keyboards.reply_inline import get_contact_keyboard, get_subscription_keyboard

router = Router()
router.message.filter(F.chat.type == "private")


@router.message(CommandStart())
async def cmd_start(message: types.Message):
    user_id = message.from_user.id

    if await db.has_voted(user_id):
        await message.answer("Siz allaqachon ovoz bergansiz. Rahmat!")
        return
    if await db.is_registered(user_id):
        await message.answer(
            "Kanallarga obuna bo'ling va «Obunani tekshirish» tugmasini bosing:",
            reply_markup=get_subscription_keyboard(CHANNELS),
        )
        return

    await message.answer(
        "Assalomu alaykum! Ovoz berishda qatnashish uchun telefon raqamingizni ulashing.",
        reply_markup=get_contact_keyboard(),
    )


@router.message(F.contact)
async def contact_handler(message: types.Message):
    contact = message.contact
    user_id = message.from_user.id

    # Protection against forwarded / someone else's contact
    if contact.user_id != user_id:
        await message.answer(
            "Faqat o'zingizning kontaktingizni yuborishingiz kerak — pastdagi tugmadan foydalaning.",
            reply_markup=get_contact_keyboard(),
        )
        return

    # Already voted: nothing more to do
    if await db.has_voted(user_id):
        await message.answer(
            "Siz allaqachon ovoz bergansiz. Rahmat!",
            reply_markup=ReplyKeyboardRemove(),
        )
        return

    phone = contact.phone_number
    if not phone.startswith("+"):
        phone = "+" + phone

    # Only Uzbekistan numbers: +998 and 9 digits (rejects +888 and foreign virtual numbers).
    # This check MUST run before add_user, otherwise a foreign number gets registered.
    if not phone.startswith("+998") or len(phone) != 13:
        await message.answer(
            "Faqat O'zbekiston raqamlari (+998) qabul qilinadi.",
            reply_markup=ReplyKeyboardRemove(),
        )
        return

    if not await db.add_user(user_id, phone):
        await message.answer(
            "Bu raqam boshqa akkaunt tomonidan allaqachon ishlatilgan.",
            reply_markup=ReplyKeyboardRemove(),
        )
        return

    await message.answer("Rahmat! Raqamingiz tasdiqlandi.", reply_markup=ReplyKeyboardRemove())
    await message.answer(
        "Endi kanallarga obuna bo'ling va «Obunani tekshirish» tugmasini bosing:",
        reply_markup=get_subscription_keyboard(CHANNELS),
    )
