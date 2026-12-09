import asyncpg

from config import DATABASE_URL, DEFAULT_POLL_ID

pool: asyncpg.Pool | None = None


async def init_db() -> None:
    global pool
    pool = await asyncpg.create_pool(DATABASE_URL, min_size=2, max_size=10)
    async with pool.acquire() as conn:
        async with conn.transaction():
            await conn.execute("""
                CREATE TABLE IF NOT EXISTS users (
                    user_id BIGINT PRIMARY KEY,
                    phone TEXT NOT NULL UNIQUE,
                    created_at TIMESTAMPTZ DEFAULT now()
                )""")
            await conn.execute("""
                CREATE TABLE IF NOT EXISTS votes (
                    user_id BIGINT NOT NULL REFERENCES users(user_id),
                    poll_id TEXT NOT NULL,
                    choice TEXT NOT NULL,
                    created_at TIMESTAMPTZ DEFAULT now(),
                    PRIMARY KEY (user_id, poll_id)
                )""")

            # ── Миграция со старой схемы (один голос на пользователя, без poll_id) ──
            # Старые голоса автоматически относятся к первому голосованию (poll_1).
            await conn.execute("ALTER TABLE votes ADD COLUMN IF NOT EXISTS poll_id TEXT")
            await conn.execute(
                "UPDATE votes SET poll_id = $1 WHERE poll_id IS NULL", DEFAULT_POLL_ID
            )
            await conn.execute("ALTER TABLE votes ALTER COLUMN poll_id SET NOT NULL")
            await conn.execute("ALTER TABLE votes DROP CONSTRAINT IF EXISTS votes_choice_check")
            # Если первичный ключ всё ещё только по user_id — заменяем на (user_id, poll_id)
            await conn.execute("""
                DO $$
                BEGIN
                    IF EXISTS (
                        SELECT 1 FROM pg_constraint
                        WHERE conname = 'votes_pkey'
                          AND conrelid = 'votes'::regclass
                          AND array_length(conkey, 1) = 1
                    ) THEN
                        ALTER TABLE votes DROP CONSTRAINT votes_pkey;
                        ALTER TABLE votes ADD PRIMARY KEY (user_id, poll_id);
                    END IF;
                END $$;
            """)
            await conn.execute(
                "CREATE INDEX IF NOT EXISTS votes_poll_choice_idx ON votes (poll_id, choice)"
            )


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


async def has_voted(user_id: int, poll_id: str) -> bool:
    async with pool.acquire() as conn:
        return await conn.fetchval(
            "SELECT 1 FROM votes WHERE user_id = $1 AND poll_id = $2", user_id, poll_id
        ) is not None


async def get_voted_polls(user_id: int) -> set[str]:
    """id всех голосований, в которых пользователь уже проголосовал."""
    async with pool.acquire() as conn:
        rows = await conn.fetch("SELECT poll_id FROM votes WHERE user_id = $1", user_id)
    return {r["poll_id"] for r in rows}


async def add_vote(user_id: int, poll_id: str, choice: str) -> bool:
    """True: голос засчитан. False: пользователь уже голосовал в этом голосовании."""
    async with pool.acquire() as conn:
        result = await conn.execute(
            "INSERT INTO votes (user_id, poll_id, choice) VALUES ($1, $2, $3) "
            "ON CONFLICT DO NOTHING",
            user_id, poll_id, choice,
        )
        return result == "INSERT 0 1"


async def get_poll_results(poll_id: str) -> dict[str, int]:
    """{id кандидата: число голосов} для одного голосования."""
    async with pool.acquire() as conn:
        rows = await conn.fetch(
            "SELECT choice, COUNT(*) AS n FROM votes WHERE poll_id = $1 GROUP BY choice",
            poll_id,
        )
    return {r["choice"]: r["n"] for r in rows}


async def get_stats() -> dict:
    async with pool.acquire() as conn:
        registered = await conn.fetchval("SELECT COUNT(*) FROM users")
        voters = await conn.fetchval("SELECT COUNT(DISTINCT user_id) FROM votes")
        rows = await conn.fetch(
            "SELECT poll_id, choice, COUNT(*) AS n FROM votes GROUP BY poll_id, choice"
        )
    polls: dict[str, dict[str, int]] = {}
    for r in rows:
        polls.setdefault(r["poll_id"], {})[r["choice"]] = r["n"]
    return {"registered": registered, "voters": voters, "polls": polls}


async def reset_user(user_id: int) -> None:
    """ТОЛЬКО ДЛЯ ТЕСТА: удаляет пользователя и его голоса."""
    async with pool.acquire() as conn:
        async with conn.transaction():
            await conn.execute("DELETE FROM votes WHERE user_id = $1", user_id)
            await conn.execute("DELETE FROM users WHERE user_id = $1", user_id)
