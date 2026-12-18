"""Small in-memory rate limiter. It is per server process, which is enough to blunt
password guessing and signup spam on a single instance; use Redis if you scale out."""
import time
from collections import defaultdict, deque
from fastapi import HTTPException, Request
from app.core.config import settings

_hits: dict[str, deque] = defaultdict(deque)

def client_ip(request: Request) -> str:
    # The hosting proxy appends the real client address at the end; earlier entries can be
    # forged by the client, so read the last one.
    forwarded = request.headers.get("x-forwarded-for", "")
    if forwarded:
        return forwarded.split(",")[-1].strip()
    return request.client.host if request.client else "unknown"

def check(key: str, limit: int, window_seconds: int) -> None:
    if not settings.rate_limit_enabled:
        return
    now = time.monotonic()
    queue = _hits[key]
    while queue and now - queue[0] > window_seconds:
        queue.popleft()
    if len(queue) >= limit:
        raise HTTPException(status_code=429, detail="Too many attempts. Please wait a few minutes and try again.")
    queue.append(now)
