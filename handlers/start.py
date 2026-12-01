import re

from aiogram import Router, F, types
from aiogram.filters import CommandStart
from aiogram.types import ReplyKeyboardRemove

import database as db
from config import CHANNELS
from keyboards.reply_inline import get_contact_keyboard, get_subscription_keyboard
from utils import get_results_text

router = Router()
router.message.filter(F.chat.type == "private")

UZ_PHONE_RE = re.compile(r"^\+998\d{9}$")


@router.message(CommandStart())
async def cmd_start(message: types.Message):
    user_id = message.from_user.id

    if await db.has_voted(user_id):
        results = await get_results_text()
        await message.answer(f"Siz allaqachon ovoz bergansiz. Rahmat!\n\n{results}")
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

    # Защита от пересланных / чужих контактов
    if contact.user_id != message.from_user.id:
        await message.answer(
            "Faqat o'zingizning kontaktingizni yuborishingiz kerak — pastdagi tugmadan foydalaning.",
            reply_markup=get_contact_keyboard(),
        )
        return

    # Оставляем только цифры и добавляем "+"
    phone = "+" + re.sub(r"\D", "", contact.phone_number)

    # Только номера Узбекистана: +998 и ещё 9 цифр
    if not UZ_PHONE_RE.match(phone):
        await message.answer(
            "Faqat O'zbekiston raqamlari (+998) qabul qilinadi.",
            reply_markup=ReplyKeyboardRemove(),
        )
        return

    if not await db.add_user(message.from_user.id, phone):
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