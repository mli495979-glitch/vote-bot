import aiosqlite
from config import DB_PATH


async def init_db() -> None:
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("""
            CREATE TABLE IF NOT EXISTS users (
                user_id INTEGER PRIMARY KEY,
                phone TEXT NOT NULL UNIQUE,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            )""")
        await db.execute("""
            CREATE TABLE IF NOT EXISTS votes (
                user_id INTEGER PRIMARY KEY REFERENCES users(user_id),
                choice TEXT NOT NULL CHECK (choice IN ('yes', 'no')),
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            )""")
        await db.commit()


async def add_user(user_id: int, phone: str) -> bool:
    """True: user registered. False: phone already used by another account."""
    async with aiosqlite.connect(DB_PATH) as db:
        try:
            await db.execute(
                "INSERT INTO users (user_id, phone) VALUES (?, ?)", (user_id, phone)
            )
            await db.commit()
            return True
        except aiosqlite.IntegrityError:
            cur = await db.execute("SELECT 1 FROM users WHERE user_id = ?", (user_id,))
            return await cur.fetchone() is not None


async def is_registered(user_id: int) -> bool:
    async with aiosqlite.connect(DB_PATH) as db:
        cur = await db.execute("SELECT 1 FROM users WHERE user_id = ?", (user_id,))
        return await cur.fetchone() is not None


async def has_voted(user_id: int) -> bool:
    async with aiosqlite.connect(DB_PATH) as db:
        cur = await db.execute("SELECT 1 FROM votes WHERE user_id = ?", (user_id,))
        return await cur.fetchone() is not None


async def add_vote(user_id: int, choice: str) -> bool:
    """True: vote counted. False: user already voted."""
    async with aiosqlite.connect(DB_PATH) as db:
        cur = await db.execute(
            "INSERT OR IGNORE INTO votes (user_id, choice) VALUES (?, ?)",
            (user_id, choice),
        )
        await db.commit()
        return cur.rowcount == 1


async def get_stats() -> dict:
    async with aiosqlite.connect(DB_PATH) as db:
        cur = await db.execute("SELECT COUNT(*) FROM users")
        registered = (await cur.fetchone())[0]

        cur = await db.execute("SELECT choice, COUNT(*) FROM votes GROUP BY choice")
        rows = dict(await cur.fetchall())

    yes = rows.get("yes", 0)
    no = rows.get("no", 0)
    return {"registered": registered, "voted": yes + no, "yes": yes, "no": no}