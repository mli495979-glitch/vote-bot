import random

from aiogram import Bot
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton

_PENDING: dict[tuple[int, str], int] = {}   # (user_id, poll_id) -> правильный ответ
PASSED: set[tuple[int, str]] = set()        # кто прошёл капчу в этом голосовании


async def send_captcha(bot: Bot, user_id: int, poll_id: str) -> None:
    a, b = random.randint(1, 9), random.randint(1, 9)
    answer = a + b
    _PENDING[(user_id, poll_id)] = answer

    options = {answer}
    while len(options) < 4:
        options.add(max(2, answer + random.randint(-4, 4)))
    options = random.sample(sorted(options), 4)

    kb = InlineKeyboardMarkup(inline_keyboard=[[
        InlineKeyboardButton(text=str(o), callback_data=f"cap:{poll_id}:{o}") for o in options
    ]])
    await bot.send_message(
        user_id, f"🤖 Robot emasligingizni tasdiqlang:\n\n{a} + {b} = ?", reply_markup=kb
    )


def check_answer(user_id: int, poll_id: str, value: int) -> bool | None:
    """None: капча не выдавалась (или устарела), True: верно, False: неверно."""
    expected = _PENDING.get((user_id, poll_id))
    if expected is None:
        return None
    if value == expected:
        _PENDING.pop((user_id, poll_id), None)
        PASSED.add((user_id, poll_id))
        return True
    return False
