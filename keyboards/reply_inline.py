import random

from aiogram.types import (
    ReplyKeyboardMarkup, KeyboardButton,
    InlineKeyboardMarkup, InlineKeyboardButton,
)

from config import ACTIVE_POLLS, POLLS


def get_contact_keyboard() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[[KeyboardButton(text="📱 Kontaktni ulashish", request_contact=True)]],
        resize_keyboard=True,
        one_time_keyboard=True,
    )


def get_subscription_keyboard(channels: list[dict]) -> InlineKeyboardMarkup:
    rows = [
        [InlineKeyboardButton(text=f"📢 Obuna bo'lish: {ch['title']}", url=ch["url"])]
        for ch in channels
    ]
    rows.append([InlineKeyboardButton(text="✅ Obunani tekshirish", callback_data="check_sub")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def get_polls_keyboard(voted: set[str]) -> InlineKeyboardMarkup:
    """Меню выбора голосования. ✅ — если пользователь уже проголосовал."""
    rows = [
        [InlineKeyboardButton(
            text=("✅ " if poll_id in voted else "") + poll["button"],
            callback_data=f"poll:{poll_id}",
        )]
        for poll_id, poll in ACTIVE_POLLS.items()
    ]
    return InlineKeyboardMarkup(inline_keyboard=rows)


def get_voting_keyboard(poll_id: str) -> InlineKeyboardMarkup:
    cands = list(POLLS[poll_id]["candidates"])
    random.shuffle(cands)  # у каждого пользователя свой порядок кнопок
    rows = [
        [InlineKeyboardButton(text=name, callback_data=f"vote:{poll_id}:{cand_id}")]
        for cand_id, name in cands
    ]
    return InlineKeyboardMarkup(inline_keyboard=rows)


def get_results_keyboard(poll_id: str) -> InlineKeyboardMarkup:
    rows = [[InlineKeyboardButton(text="🔄 Yangilash", callback_data=f"res:{poll_id}")]]
    # Кнопка «другое голосование» нужна только если голосований больше одного
    if len(ACTIVE_POLLS) > 1:
        rows.append([InlineKeyboardButton(text="🗳 Boshqa ovoz berish", callback_data="menu")])
    return InlineKeyboardMarkup(inline_keyboard=rows)