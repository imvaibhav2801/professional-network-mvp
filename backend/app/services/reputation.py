from sqlalchemy import func, select
from sqlalchemy.orm import Session
from app.models import ReputationEvent

# Levels reflect consistent, constructive participation in the Crosslore
# professional ecosystem. They are contribution milestones, not skill ratings.
LEVELS = [
    (0, "Member"),
    (50, "Contributor"),
    (150, "Collaborator"),
    (350, "Trusted Contributor"),
    (700, "Community Leader"),
    (1200, "Distinguished Contributor"),
    (2000, "Ecosystem Builder"),
]

def award_points(db: Session, user_id: int, event_key: str, points: int, reason: str):
    """Record experience for a meaningful contribution; caller commits transaction."""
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
    total = int(db.scalar(select(func.coalesce(func.sum(ReputationEvent.points), 0)).where(
        ReputationEvent.user_id == user_id
    )) or 0)
    level_index = max(i for i, (threshold, _) in enumerate(LEVELS) if total >= threshold)
    threshold, name = LEVELS[level_index]
    next_level = LEVELS[level_index + 1] if level_index + 1 < len(LEVELS) else None
    next_threshold = next_level[0] if next_level else threshold
    progress = int((total - threshold) * 100 / (next_threshold - threshold)) if next_level else 100
    events = db.scalars(select(ReputationEvent).where(
        ReputationEvent.user_id == user_id
    ).order_by(ReputationEvent.created_at.desc()).limit(8)).all()
    recent = [{"reason": e.reason, "exp": e.points, "created_at": e.created_at} for e in events]
    # Keep legacy keys for clients that have not yet updated; all new UI uses EXP.
    return {
        "exp": total,
        "level": name,
        "next_level": next_level[1] if next_level else None,
        "exp_to_next_level": max(0, next_threshold - total),
        "progress_percent": max(0, min(100, progress)),
        "recent_activity": recent,
        "points": total,
        "points_to_next_level": max(0, next_threshold - total),
    }
