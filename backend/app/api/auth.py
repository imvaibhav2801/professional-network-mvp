import logging
from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.api.deps import get_current_user
from app.core import ratelimit
from app.core.config import settings
from app.core.security import create_access_token, hash_password, verify_password
from app.db import get_db
from app.models import TwoFactor, Invite, Notification, Profile, ProfileMeta, Referral, User
from app.schemas.auth import LoginInput, RegisterInput, TokenOutput, UserOutput
from app.services.email import send_email
from app.services.extras import issue_token
from app.services.reputation import award_points
from app.api.security import issue_session

log = logging.getLogger("crosslore.auth")
router = APIRouter(prefix="/auth", tags=["authentication"])

def send_verification_email(db: Session, user: User) -> bool:
    token = issue_token(db, user.id, "verify", hours=48)
    link = f"{settings.frontend_url.rstrip('/')}/verify?token={token}"
    return send_email(user.email, "Confirm your Crosslore email", f"Welcome to Crosslore.\n\nConfirm your email address to show a verified badge on your profile:\n{link}\n\nThe link works for 48 hours. If you did not create this account, ignore this email.")

@router.post("/register", response_model=TokenOutput, status_code=status.HTTP_201_CREATED)
def register(payload: RegisterInput, request: Request, db: Session = Depends(get_db)):
    ratelimit.check("register:" + ratelimit.client_ip(request), 20, 3600)
    if db.scalar(select(User).where(User.email == payload.email)):
        raise HTTPException(status_code=409, detail="An account with this email already exists")
    user = User(email=payload.email, password_hash=hash_password(payload.password))
    user.profile = Profile(display_name=payload.display_name, industry="", skills="[]", interests="[]", collaboration_goals="[]")
    db.add(user)
    db.flush()
    db.add(ProfileMeta(user_id=user.id, member_type=payload.member_type))
    if payload.ref:
        invite = db.scalar(select(Invite).where(Invite.code == payload.ref.strip().lower()))
        if invite and invite.user_id != user.id:
            db.add(Referral(inviter_id=invite.user_id, invitee_id=user.id))
            db.add(Notification(user_id=invite.user_id, kind="referral", message=f"{payload.display_name[:80]} joined Crosslore with your invite link."))
            award_points(db, invite.user_id, f"referral:{user.id}", 5, "A member you invited joined Crosslore")
    send_verification_email(db, user)
    db.commit()
    db.refresh(user)
    token = issue_session(db, user.id, request)
    db.commit()
    return TokenOutput(access_token=token)

@router.post("/login", response_model=TokenOutput)
def login(payload: LoginInput, request: Request, db: Session = Depends(get_db)):
    email = payload.email.strip().lower()
    ratelimit.check(f"login:{ratelimit.client_ip(request)}:{email}", 10, 300)
    user = db.scalar(select(User).where(User.email == email))
    if not user or not verify_password(payload.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Incorrect email or password")
    if not user.is_active:
        raise HTTPException(status_code=403, detail="This account has been suspended. Contact support if you think this is a mistake.")
    tf = db.get(TwoFactor, user.id)
    if tf and tf.enabled:
        if not payload.otp:
            raise HTTPException(status_code=401, detail="two_factor_required")
        from app.api.twofa import check_second_factor
        if not check_second_factor(db, tf, payload.otp):
            raise HTTPException(status_code=401, detail="That authentication code is not right.")
    token = issue_session(db, user.id, request)
    db.commit()
    return TokenOutput(access_token=token)

@router.get("/me", response_model=UserOutput)
def me(user: User = Depends(get_current_user)):
    return user
