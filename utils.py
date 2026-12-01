import database as db
from config import CANDIDATES


async def get_results_text() -> str:
    counts = await db.get_vote_counts()
    ranked = sorted(CANDIDATES, key=lambda c: counts.get(c[0], 0), reverse=True)
    lines = [
        f"{i}. {name} — {counts.get(cid, 0)}"
        for i, (cid, name, _) in enumerate(ranked, start=1)
    ]
    return "📊 Hozirgi natijalar:\n\n" + "\n".join(lines)