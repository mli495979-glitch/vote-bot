import hashlib
import hmac
import re

import asyncpg

from config import DATABASE_URL, PHONE_HASH_SECRET

_pool: asyncpg.Pool | None = None


def hash_phone(phone: str) -> str:
    """Normalize the phone number and return its HMAC-SHA256 hash.

    The raw number is never stored: the hash is enough to check uniqueness.
    """
    digits = re.sub(r"\D", "", phone)
    return hmac.new(
        PHONE_HASH_SECRET.encode(), digits.encode(), hashlib.sha256
    ).hexdigest()


async def init_db() -> None:
    """Create the connection pool and tables. Call once at bot startup."""
    global _pool
    _pool = await asyncpg.create_pool(DATABASE_URL, min_size=1, max_size=10)
    async with _pool.acquire() as conn:
        await conn.execute("""
            CREATE TABLE IF NOT EXISTS users (
                user_id BIGINT PRIMARY KEY,
                phone_hash TEXT NOT NULL UNIQUE,
                created_at TIMESTAMPTZ NOT NULL DEFAULT now()
            )""")
        await conn.execute("""
            CREATE TABLE IF NOT EXISTS votes (
                user_id BIGINT PRIMARY KEY REFERENCES users(user_id),
                choice TEXT NOT NULL CHECK (choice IN ('yes', 'no')),
                created_at TIMESTAMPTZ NOT NULL DEFAULT now()
            )""")


async def close_db() -> None:
    """Close the pool. Call at bot shutdown."""
    global _pool
    if _pool is not None:
        await _pool.close()
        _pool = None


async def add_user(user_id: int, phone: str) -> bool:
    """True: user registered. False: phone already used by another account."""
    async with _pool.acquire() as conn:
        row = await conn.fetchrow(
            """
            INSERT INTO users (user_id, phone_hash) VALUES ($1, $2)
            ON CONFLICT DO NOTHING
            RETURNING user_id
            """,
            user_id,
            hash_phone(phone),
        )
        if row is not None:
            return True
        # Conflict: either this user is already registered, or the phone is taken.
        return await conn.fetchval(
            "SELECT 1 FROM users WHERE user_id = $1", user_id
        ) is not None


async def is_registered(user_id: int) -> bool:
    async with _pool.acquire() as conn:
        return await conn.fetchval(
            "SELECT 1 FROM users WHERE user_id = $1", user_id
        ) is not None


async def has_voted(user_id: int) -> bool:
    async with _pool.acquire() as conn:
        return await conn.fetchval(
            "SELECT 1 FROM votes WHERE user_id = $1", user_id
        ) is not None


async def add_vote(user_id: int, choice: str) -> bool:
    """True: vote counted. False: user already voted."""
    async with _pool.acquire() as conn:
        row = await conn.fetchrow(
            """
            INSERT INTO votes (user_id, choice) VALUES ($1, $2)
            ON CONFLICT DO NOTHING
            RETURNING user_id
            """,
            user_id,
            choice,
        )
        return row is not None


async def get_stats() -> dict:
    async with _pool.acquire() as conn:
        registered = await conn.fetchval("SELECT COUNT(*) FROM users")
        row = await conn.fetchrow(
            """
            SELECT
                COUNT(*) FILTER (WHERE choice = 'yes') AS yes,
                COUNT(*) FILTER (WHERE choice = 'no') AS no
            FROM votes
            """
        )
    yes, no = row["yes"], row["no"]
    return {"registered": registered, "voted": yes + no, "yes": yes, "no": no}
