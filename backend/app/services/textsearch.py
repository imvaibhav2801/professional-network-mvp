"""Word-based matching so "python developer" finds "Developer (Python)": every word must appear somewhere, in any order."""
import re
from sqlalchemy import and_, or_


def words(q: str | None, limit: int = 6) -> list[str]:
    return [w for w in re.findall(r"[\w+#.]+", (q or "").lower()) if len(w) > 1 or w.isdigit()][:limit]


def sql_match(q: str | None, *columns):
    """SQL condition: each word must match at least one of the columns. Returns None for an empty query."""
    ws = words(q)
    if not ws:
        return None
    return and_(*[or_(*[c.ilike(f"%{w.replace('%', '').replace('_', '')}%") for c in columns]) for w in ws])


def text_match(q: str | None, text: str) -> bool:
    hay = text.lower()
    return all(w in hay for w in words(q))
