import random
import time
from collections import defaultdict, deque

from aiogram import Router, F, types
from aiogram.exceptions import TelegramAPIError
from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup

import database as db
from config import ACTIVE_POLLS, ADMIN_IDS, DEFAULT_POLL_ID
from keyboards.reply_inline import get_results_keyboard
from utils import VOTING_STATE, is_subscribed, get_results_text, safe_answer, safe_edit

router = Router()

# ───────────────────────── Настройки защиты ─────────────────────────
CAPTCHA_TTL = 120     # секунд на ответ
MAX_FAILS = 2         # ошибок до блокировки
BLOCK_SECONDS = 300   # блокировка после ошибок

# Автопауза при всплеске голосов за одного кандидата
SPIKE_WINDOW = 60     # окно в секундах
SPIKE_VOTES = 20      # голосов за кандидата в окне
SPIKE_SHARE = 0.8     # доля кандидата среди всех голосов окна

PAUSED_TEXT = "⏸ Ovoz berish vaqtincha to'xtatilgan. Keyinroq urinib ko'ring."

_pending: dict[int, dict] = {}
_blocked: dict[int, float] = {}
_recent: dict[str, deque] = defaultdict(deque)   # poll_id -> (время, cand_id)


# ───────────────────────── Капча ─────────────────────────
def _cleanup() -> None:
    now = time.time()
    for uid in [u for u, c in _pending.items() if c["expires"] < now]:
        _pending.pop(uid, None)
    for uid in [u for u, t in _blocked.items() if t < now]:
        _blocked.pop(uid, None)


def _new_challenge(user_id: int, poll_id: str, cand_id: str, fails: int = 0):
    if len(_pending) > 2000:
        _cleanup()
    a, b = random.randint(3, 9), random.randint(3, 9)
    answer = a + b
    wrong: set[int] = set()
    while len(wrong) < 5:
        w = answer + random.choice([-4, -3, -2, -1, 1, 2, 3, 4])
        if w > 0 and w != answer:
            wrong.add(w)
    options = list(wrong) + [answer]
    random.shuffle(options)

    _pending[user_id] = {
        "poll_id": poll_id, "cand_id": cand_id, "answer": answer,
        "expires": time.time() + CAPTCHA_TTL, "fails": fails,
    }
    buttons = [InlineKeyboardButton(text=str(o), callback_data=f"cap:{o}") for o in options]
    kb = InlineKeyboardMarkup(inline_keyboard=[buttons[:3], buttons[3:]])
    return f"🤖 Robot emasligingizni tasdiqlang:\n\n{a} + {b} = ?", kb


# ───────────────────────── Автопауза при всплеске ─────────────────────────
async def _check_spike(bot, poll_id: str, cand_id: str) -> None:
    now = time.time()
    dq = _recent[poll_id]
    dq.append((now, cand_id))