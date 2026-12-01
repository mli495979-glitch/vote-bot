import asyncpg
from config import DATABASE_URL

pool: asyncpg.Pool | None = None


async def init_db() -> None:
    global pool
    pool = await asyncpg.create_pool(DATABASE_URL, min_size=2, max_size=10)
    async with pool.acquire() as conn:
        await conn.execute("""
            CREATE TABLE IF NOT EXISTS users (
                user_id BIGINT PRIMARY KEY,
                phone TEXT NOT NULL UNIQUE,
                created_at TIMESTAMPTZ DEFAULT now()
            )""")
        await conn.execute("""
            CREATE TABLE IF NOT EXISTS votes (
                user_id BIGINT PRIMARY KEY REFERENCES users(user_id),
                choice TEXT NOT NULL,
                created_at TIMESTAMPTZ DEFAULT now()
            )""")
        # снимаем старое ограничение yes/no, если таблица уже была создана
        await conn.execute("ALTER TABLE votes DROP CONSTRAINT IF EXISTS votes_choice_check")


async def add_user(user_id: int, phone: str) -> bool:
    """True: пользователь зарегистрирован. False: номер уже занят другим аккаунтом."""
    async with pool.acquire() as conn:
        try:
            await conn.execute(
                "INSERT INTO users (user_id, phone) VALUES ($1, $2)", user_id, phone
            )
            return True
        except asyncpg.UniqueViolationError:
            row = await conn.fetchval("SELECT 1 FROM users WHERE user_id = $1", user_id)
            return row is not None


async def is_registered(user_id: int) -> bool:
    async with pool.acquire() as conn:
        return await conn.fetchval("SELECT 1 FROM users WHERE user_id = $1", user_id) is not None


async def has_voted(user_id: int) -> bool:
    async with pool.acquire() as conn:
        return await conn.fetchval("SELECT 1 FROM votes WHERE user_id = $1", user_id) is not None


async def add_vote(user_id: int, choice: str) -> bool:
    """True: голос засчитан. False: пользователь уже голосовал."""
    async with pool.acquire() as conn:
        result = await conn.execute(
            "INSERT INTO votes (user_id, choice) VALUES ($1, $2) ON CONFLICT DO NOTHING",
            user_id, choice,
        )
        return result == "INSERT 0 1"


async def get_vote_counts() -> dict[str, int]:
    async with pool.acquire() as conn:
        rows = await conn.fetch("SELECT choice, COUNT(*) AS n FROM votes GROUP BY choice")
    return {r["choice"]: r["n"] for r in rows}


async def get_stats() -> dict:
    async with pool.acquire() as conn:
        registered = await conn.fetchval("SELECT COUNT(*) FROM users")
        rows = await conn.fetch("SELECT choice, COUNT(*) AS n FROM votes GROUP BY choice")
    results = {r["choice"]: r["n"] for r in rows}
    return {"registered": registered, "voted": sum(results.values()), "results": results}