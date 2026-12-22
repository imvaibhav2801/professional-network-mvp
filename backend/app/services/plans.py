"""What each plan includes. Free members keep everything they already have; limits only stop *adding* beyond the cap."""
from datetime import datetime, timezone
from fastapi import HTTPException
from sqlalchemy.orm import Session
from app.models import Subscription

RANK = {"Free": 0, "Premium": 1, "Pro": 2}
LIMITS = {
    #                       Free  Premium  Pro
    "saved_searches":      (3,    15,      50),
    "open_rooms":          (2,    5,       25),
    "gallery_photos":      (6,    12,      24),
    "viewers_shown":       (3,    10,      10),
}
RANK_BOOST = {"Free": 0, "Premium": 6, "Pro": 12}  # added to match score in people search; never creates a match on its own


def plan_of(db: Session, user_id: int) -> str:
    sub = db.get(Subscription, user_id)
    if not sub:
        return "Free"
    until = sub.active_until if sub.active_until.tzinfo else sub.active_until.replace(tzinfo=timezone.utc)
    return sub.plan if until > datetime.now(timezone.utc) and sub.plan in RANK else "Free"


def limit(db: Session, user_id: int, key: str) -> int:
    return LIMITS[key][RANK[plan_of(db, user_id)]]


def all_limits(db: Session, user_id: int) -> dict:
    i = RANK[plan_of(db, user_id)]
    return {k: v[i] for k, v in LIMITS.items()}


def enforce(db: Session, user_id: int, key: str, current: int, noun: str) -> None:
    """Raise 402 when adding one more `noun` would pass the plan's cap."""
    cap = limit(db, user_id, key)
    if current >= cap:
        plan = plan_of(db, user_id)
        nxt = "Premium" if plan == "Free" else "Pro"
        extra = "" if plan == "Pro" else f" Upgrade to {nxt} on the Pricing page for more."
        raise HTTPException(402, f"Your {plan} plan allows {cap} {noun}.{extra}")


def boosts(db: Session) -> dict[int, int]:
    """user_id -> ranking boost for everyone with an active paid plan."""
    now = datetime.now(timezone.utc)
    out = {}
    for s in db.query(Subscription).filter(Subscription.active_until > now).all():
        out[s.user_id] = RANK_BOOST.get(s.plan, 0)
    return out
