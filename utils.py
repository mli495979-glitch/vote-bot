from config import CANDIDATES
import database as db


async def get_results_text() -> str:
    s = await db.get_stats()
    ranked = sorted(CANDIDATES, key=lambda c: s["results"].get(c[0], 0), reverse=True)

    lines = [
        f"{i}. {name} — {s['results'].get(cand_id, 0)}"
        for i, (cand_id, name, _) in enumerate(ranked, start=1)
    ]
    return "📊 Hozirgi natijalar:\n\n" + "\n".join(lines)