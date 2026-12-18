from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.api.auth import send_verification_email
from app.api.deps import get_current_user
from app.core import ratelimit
from app.core.config import settings
from app.core.security import hash_password
from app.db import get_db
from app.models import EmailToken, ProfileMeta, User
from app.services.email import send_email
from app.services.extras import consume_token, is_verified, issue_token

router = APIRouter(prefix="/auth", tags=["account"])

class TokenBody(BaseModel):
    token: str = Field(min_length=10, max_length=200)

class ForgotBody(BaseModel):
    email: str = Field(min_length=5, max_length=255)

class ResetBody(BaseModel):
    token: str = Field(min_length=10, max_length=200)
    password: str = Field(min_length=8, max_length=128)

@router.get("/status")
def account_status(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    meta = db.scalar(select(ProfileMeta).where(ProfileMeta.user_id == user.id))
    return {"email": user.email, "email_verified": is_verified(db, user.id), "member_type": meta.member_type if meta else "professional", "onboarded": bool(meta and meta.onboarded)}

@router.post("/verify/request")
def request_verification(request: Request, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    if is_verified(db, user.id):
        return {"status": "already_verified", "delivered": True}
    ratelimit.check(f"verify:{user.id}", 3, 3600)
    delivered = send_verification_email(db, user)
    db.commit()
    return {"status": "sent" if delivered else "unavailable", "delivered": delivered}

@router.post("/verify/confirm")
def confirm_verification(body: TokenBody, db: Session = Depends(get_db)):
    user_id = consume_token(db, body.token, "verify")
    if user_id is None:
        raise HTTPException(400, "This confirmation link is invalid or has expired. Request a new one from your account.")
    db.commit()
    return {"status": "verified"}

@router.post("/password/forgot")
def forgot_password(body: ForgotBody, request: Request, db: Session = Depends(get_db)):
    ratelimit.check("forgot:" + ratelimit.client_ip(request), 5, 3600)
    user = db.scalar(select(User).where(User.email == body.email.strip().lower()))
    if user and user.is_active:
        token = issue_token(db, user.id, "reset", hours=1)
        link = f"{settings.frontend_url.rstrip('/')}/reset-password?token={token}"
        send_email(user.email, "Reset your Crosslore password", f"We received a request to reset your password.\n\nChoose a new password here:\n{link}\n\nThe link works for 1 hour. If you did not ask for this, you can ignore this email.")
        db.commit()
    # Same answer whether or not the address exists, so the form cannot be used to find accounts.
    return {"status": "ok"}

@router.post("/password/reset")
def reset_password(body: ResetBody, request: Request, db: Session = Depends(get_db)):
    ratelimit.check("reset:" + ratelimit.client_ip(request), 10, 3600)
    user_id = consume_token(db, body.token, "reset")
    if user_id is None:
        raise HTTPException(400, "This reset link is invalid or has expired. Ask for a new one.")
    user = db.get(User, user_id)
    if not user:
        raise HTTPException(400, "This reset link is invalid or has expired. Ask for a new one.")
    user.password_hash = hash_password(body.password)
    # Retire any other outstanding reset links for this account.
    from datetime import datetime, timezone
    for row in db.scalars(select(EmailToken).where(EmailToken.user_id == user_id, EmailToken.kind == "reset", EmailToken.used_at.is_(None))).all():
        row.used_at = datetime.now(timezone.utc)
    db.commit()
    return {"status": "password_updated"}
