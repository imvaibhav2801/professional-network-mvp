"""Sign in with Google. The browser gets a Google ID token; we verify it here and issue our own session token."""
import logging
import secrets
from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.core import ratelimit
from app.core.config import settings
from app.core.security import create_access_token, hash_password
from app.db import get_db
from app.models import EmailToken, Profile, ProfileMeta, User
from app.schemas.auth import TokenOutput
from app.api.security import issue_session

log = logging.getLogger("crosslore.google")
router = APIRouter(prefix="/auth", tags=["authentication"])

class GoogleInput(BaseModel):
    credential: str = Field(min_length=20, max_length=4096)
    member_type: str = Field(default="professional", max_length=20)

def verify_google_token(credential: str) -> dict:
    """Checks signature, expiry, issuer and audience. Separate function so tests can replace it."""
    from google.auth.transport import requests as g_requests
    from google.oauth2 import id_token
    return id_token.verify_oauth2_token(credential, g_requests.Request(), settings.google_client_id)

@router.get("/providers")
def providers():
    """Tells the login page which sign-in options are switched on."""
    return {"google": bool(settings.google_client_id), "google_client_id": settings.google_client_id or None}

@router.post("/google", response_model=TokenOutput)
def google_login(payload: GoogleInput, request: Request, db: Session = Depends(get_db)):
    if not settings.google_client_id:
        raise HTTPException(status_code=503, detail="Google sign-in is not set up yet. Use email and password.")
    ratelimit.check("google:" + ratelimit.client_ip(request), 30, 600)
    try:
        info = verify_google_token(payload.credential)
    except Exception:
        raise HTTPException(status_code=401, detail="Google sign-in could not be verified. Try again.")
    email = str(info.get("email", "")).strip().lower()
    if not email or not info.get("email_verified"):
        raise HTTPException(status_code=401, detail="Your Google email address is not verified.")
    user = db.scalar(select(User).where(User.email == email))
    if not user:
        name = (info.get("name") or email.split("@")[0]).strip()[:80] or "Crosslore member"
        # Google accounts get an unusable random password; they can set one later with "Forgot password".
        user = User(email=email, password_hash=hash_password(secrets.token_urlsafe(32)))
        user.profile = Profile(display_name=name, industry="", skills="[]", interests="[]", collaboration_goals="[]")
        db.add(user)
        db.flush()
        member_type = payload.member_type.strip().lower()
        db.add(ProfileMeta(user_id=user.id, member_type=member_type if member_type in {"professional", "learner", "both"} else "professional"))
    # Google has already verified this address, so mark it confirmed (same record email verification uses).
    already = db.scalar(select(EmailToken.id).where(EmailToken.user_id == user.id, EmailToken.kind == "verify", EmailToken.used_at.is_not(None)))
    if not already:
        now = datetime.now(timezone.utc)
        db.add(EmailToken(user_id=user.id, kind="verify", token_hash="google:" + secrets.token_hex(16), expires_at=now, used_at=now))
    token = issue_session(db, user.id, request)
    db.commit()
    return TokenOutput(access_token=token)
