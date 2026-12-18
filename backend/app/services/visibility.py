from sqlalchemy import or_, select
from sqlalchemy.orm import Session
from app.models import Block, ConnectionRequest, Profile, User, UserSettings

def members_only_ids(db: Session) -> set[int]:
    """Members who chose to hide their profile from logged-out visitors."""
    return set(db.scalars(select(UserSettings.user_id).where(UserSettings.profile_visibility == "members")).all())

def can_view_profile(db: Session, viewer: User | None, target_user_id: int) -> bool:
    if viewer is not None:
        return True
    return target_user_id not in members_only_ids(db)

def blocked_ids(db: Session, user_id: int) -> set[int]:
    out = set(db.scalars(select(Block.blocked_id).where(Block.blocker_id == user_id)).all())
    out |= set(db.scalars(select(Block.blocker_id).where(Block.blocked_id == user_id)).all())
    return out

def connected_ids(db: Session, user_id: int) -> set[int]:
    rows = db.scalars(select(ConnectionRequest).where(ConnectionRequest.status == "accepted", or_(ConnectionRequest.sender_id == user_id, ConnectionRequest.receiver_id == user_id))).all()
    return {r.receiver_id if r.sender_id == user_id else r.sender_id for r in rows}

def display_names(db: Session, user_ids) -> dict[int, Profile]:
    ids = list({int(i) for i in user_ids})
    if not ids:
        return {}
    return {p.user_id: p for p in db.scalars(select(Profile).where(Profile.user_id.in_(ids))).all()}
