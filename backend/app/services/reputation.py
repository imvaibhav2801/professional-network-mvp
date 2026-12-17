from sqlalchemy import func, select
from sqlalchemy.orm import Session
from app.models import ReputationEvent

LEVELS = [
    (0, "Newcomer"),
    (50, "Contributor"),
    (150, "Connector"),
    (350, "Collaborator"),
    (700, "Catalyst"),
    (1200, "Luminary"),
]

def award_points(db: Session, user_id: int, event_key: str, points: int, reason: str):
    """Award points once for a specific meaningful action; caller commits transaction."""
    if points <= 0:
        return
    existing = db.scalar(select(ReputationEvent.id).where(
        ReputationEvent.user_id == user_id,
        ReputationEvent.event_key == event_key,
    ))
    if existing:
        return
    db.add(ReputationEvent(
        user_id=user_id,
        event_key=event_key[:180],
        points=points,
        reason=reason[:160],
    ))

def reputation_summary(db: Session, user_id: int):
    total = db.scalar(select(func.coalesce(func.sum(ReputationEvent.points), 0)).where(
        ReputationEvent.user_id == user_id
    )) or 0
    level_index = max(i for i, (threshold, _) in enumerate(LEVELS) if total >= threshold)
    threshold, name = LEVELS[level_index]
    next_level = LEVELS[level_index + 1] if level_index + 1 < len(LEVELS) else None
    next_threshold = next_level[0] if next_level else threshold
    events = db.scalars(select(ReputationEvent).where(
        ReputationEvent.user_id == user_id
    ).order_by(ReputationEvent.created_at.desc()).limit(8)).all()
    return {
        "points": int(total),
        "level": name,
        "next_level": next_level[1] if next_level else None,
        "points_to_next_level": max(0, next_threshold - int(total)),
        "progress_percent": int((int(total) - threshold) * 100 / (next_threshold - threshold)) if next_level else 100,
        "recent_activity": [{"reason": e.reason, "points": e.points, "created_at": e.created_at} for e in events],
    }
