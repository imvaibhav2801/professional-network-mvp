from datetime import datetime, timezone
from uuid import uuid4
from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.api.deps import get_current_user
from app.core.config import settings
from app.core.security import create_access_token, jwt
from app.db import get_db
from app.models import SecuritySession, User
from app.services.email import send_email

router = APIRouter(prefix="/security", tags=["account security"])

def issue_session(db: Session, user_id: int, request: Request) -> str:
    session_id = uuid4().hex
    agent = (request.headers.get("user-agent") or "Unknown device")[:500]
    ip = request.client.host if request.client else ""
    previous = db.scalars(select(SecuritySession).where(SecuritySession.user_id == user_id).order_by(SecuritySession.created_at.desc()).limit(10)).all()
    db.add(SecuritySession(id=session_id, user_id=user_id, user_agent=agent, ip_address=ip))
    if previous and not any(row.user_agent == agent and row.ip_address == ip for row in previous):
        account = db.get(User, user_id)
        if account:
            send_email(account.email, "New sign-in to your Crosslore account", f"A sign-in from a new device or network was detected.\\n\\nDevice: {agent[:180]}\\nIP address: {ip or 'Unavailable'}\\nTime: {datetime.now(timezone.utc).isoformat()}\\n\\nIf this was not you, open Settings → Security Centre, revoke unfamiliar sessions and change your password.")
    return create_access_token(str(user_id), session_id)

@router.get("/sessions")
def list_sessions(request: Request, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    token = request.headers.get("authorization", "").removeprefix("Bearer ").strip()
    current_id = None
    try:
        current_id = jwt.decode(token, settings.jwt_secret, algorithms=[settings.jwt_algorithm]).get("jti")
    except Exception:
        pass
    rows = db.scalars(select(SecuritySession).where(SecuritySession.user_id == user.id, SecuritySession.revoked_at.is_(None)).order_by(SecuritySession.last_seen_at.desc()).limit(50)).all()
    return [{"id": r.id, "device": r.user_agent, "ip_address": r.ip_address, "created_at": r.created_at.isoformat(), "last_seen_at": r.last_seen_at.isoformat(), "is_current": r.id == current_id} for r in rows]

@router.delete("/sessions/{session_id}")
def revoke_session(session_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    row = db.scalar(select(SecuritySession).where(SecuritySession.id == session_id, SecuritySession.user_id == user.id))
    if not row:
        raise HTTPException(404, "Session not found")
    row.revoked_at = datetime.now(timezone.utc)
    db.commit()
    return {"status": "revoked"}

@router.post("/sessions/revoke-others")
def revoke_other_sessions(request: Request, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    token = request.headers.get("authorization", "").removeprefix("Bearer ").strip()
    current_id = None
    try:
        current_id = jwt.decode(token, settings.jwt_secret, algorithms=[settings.jwt_algorithm]).get("jti")
    except Exception:
        pass
    now = datetime.now(timezone.utc)
    rows = db.scalars(select(SecuritySession).where(SecuritySession.user_id == user.id, SecuritySession.revoked_at.is_(None))).all()
    count = 0
    for row in rows:
        if row.id != current_id:
            row.revoked_at = now
            count += 1
    db.commit()
    return {"status": "revoked", "count": count}


@router.get("/activity")
def security_activity(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = db.scalars(select(SecuritySession).where(SecuritySession.user_id == user.id).order_by(SecuritySession.created_at.desc()).limit(30)).all()
    return [{"id": r.id, "device": r.user_agent, "ip_address": r.ip_address, "created_at": r.created_at.isoformat(), "revoked_at": r.revoked_at.isoformat() if r.revoked_at else None, "status": "revoked" if r.revoked_at else "active"} for r in rows]


@router.delete("/sessions/current")
def revoke_current_session(request: Request, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    token = request.headers.get("authorization", "").removeprefix("Bearer ").strip()
    try:
        current_id = jwt.decode(token, settings.jwt_secret, algorithms=[settings.jwt_algorithm]).get("jti")
    except Exception:
        current_id = None
    if not current_id:
        return {"status": "legacy_session"}
    row = db.scalar(select(SecuritySession).where(SecuritySession.id == current_id, SecuritySession.user_id == user.id))
    if row and row.revoked_at is None:
        row.revoked_at = datetime.now(timezone.utc)
        db.commit()
    return {"status": "revoked"}
