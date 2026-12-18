import json
import secrets
from datetime import datetime, timedelta, timezone
from hashlib import sha256
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.models import EmailToken, Invite, ProfileMeta, UserSettings

MEMBER_TYPES = {"professional", "learner", "both"}

def _load(value: str | None) -> list:
    try:
        data = json.loads(value or "[]")
        return data if isinstance(data, list) else []
    except ValueError:
        return []

def extras_for(db: Session, user_ids: list[int]) -> dict[int, dict]:
    """Member type, teach/learn lists and verified badge for many users in two queries."""
    ids = list({int(i) for i in user_ids})
    out = {i: {"member_type": "professional", "offers": [], "learning": [], "verified": False, "open_to": [], "open_note": ""} for i in ids}
    if not ids:
        return out
    for meta in db.scalars(select(ProfileMeta).where(ProfileMeta.user_id.in_(ids))).all():
        out[meta.user_id].update(member_type=meta.member_type or "professional", offers=_load(meta.offers), learning=_load(meta.learning))
    for st in db.scalars(select(UserSettings).where(UserSettings.user_id.in_(ids))).all():
        out[st.user_id].update(open_to=_load(st.open_to), open_note=st.open_note or "")
    for uid in db.scalars(select(EmailToken.user_id).where(EmailToken.kind == "verify", EmailToken.used_at.is_not(None), EmailToken.user_id.in_(ids))).all():
        out[uid]["verified"] = True
    return out

def hash_token(token: str) -> str:
    return sha256(token.encode()).hexdigest()

def issue_token(db: Session, user_id: int, kind: str, hours: int) -> str:
    """Create a one-time token, store only its hash, and return the raw value for the email link."""
    raw = secrets.token_urlsafe(32)
    db.add(EmailToken(user_id=user_id, kind=kind, token_hash=hash_token(raw), expires_at=datetime.now(timezone.utc) + timedelta(hours=hours)))
    db.flush()
    return raw

def consume_token(db: Session, raw: str, kind: str) -> int | None:
    """Return the user id for a valid unused token and mark it used; otherwise None."""
    row = db.scalar(select(EmailToken).where(EmailToken.token_hash == hash_token(raw), EmailToken.kind == kind))
    if not row or row.used_at is not None:
        return None
    expires = row.expires_at if row.expires_at.tzinfo else row.expires_at.replace(tzinfo=timezone.utc)
    if expires < datetime.now(timezone.utc):
        return None
    row.used_at = datetime.now(timezone.utc)
    return row.user_id

def is_verified(db: Session, user_id: int) -> bool:
    return extras_for(db, [user_id])[user_id]["verified"]

def invite_code_for(db: Session, user_id: int) -> str:
    invite = db.scalar(select(Invite).where(Invite.user_id == user_id))
    if invite:
        return invite.code
    code = secrets.token_urlsafe(6).replace("-", "x").replace("_", "y")[:8].lower()
    db.add(Invite(user_id=user_id, code=code))
    db.flush()
    return code
