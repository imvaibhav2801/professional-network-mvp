"""Optional two-step login with an authenticator app, plus one-time backup codes."""
import json
from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session
from app.api.deps import get_current_user
from app.core import ratelimit
from app.core.security import verify_password
from app.db import get_db
from app.models import TwoFactor, User
from app.services import totp

router = APIRouter(prefix="/security/2fa", tags=["two-factor"])


def check_second_factor(db: Session, tf: TwoFactor, code: str) -> bool:
    """Accepts a current authenticator code or an unused backup code (which is then spent)."""
    if totp.verify(tf.secret, code):
        return True
    hashes = json.loads(tf.backup_hashes or "[]")
    h = totp.hash_backup(code or "")
    if h in hashes:
        hashes.remove(h)
        tf.backup_hashes = json.dumps(hashes)
        return True
    return False


@router.get("/status")
def status(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    tf = db.get(TwoFactor, user.id)
    return {"enabled": bool(tf and tf.enabled), "backup_codes_left": len(json.loads(tf.backup_hashes or "[]")) if tf and tf.enabled else 0}


@router.post("/setup")
def setup(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    tf = db.get(TwoFactor, user.id)
    if tf and tf.enabled:
        raise HTTPException(409, "Two-step login is already on.")
    secret = totp.new_secret()
    if tf:
        tf.secret = secret
    else:
        db.add(TwoFactor(user_id=user.id, secret=secret))
    db.commit()
    return {"secret": secret, "otpauth_uri": totp.uri(secret, user.email)}


class CodeIn(BaseModel):
    code: str = Field(min_length=6, max_length=12)


@router.post("/enable")
def enable(body: CodeIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    ratelimit.check(f"2fa-enable:{user.id}", 10, 600)
    tf = db.get(TwoFactor, user.id)
    if not tf or tf.enabled:
        raise HTTPException(409, "Start setup first.")
    if not totp.verify(tf.secret, body.code):
        raise HTTPException(422, "That code didn't match. Check the time on your phone and try the newest code.")
    codes = totp.new_backup_codes()
    tf.backup_hashes = json.dumps([totp.hash_backup(c) for c in codes])
    tf.enabled = True
    tf.enabled_at = datetime.now(timezone.utc)
    db.commit()
    return {"enabled": True, "backup_codes": codes}


class DisableIn(BaseModel):
    password: str = Field(max_length=128)
    code: str = Field(min_length=6, max_length=12)


@router.post("/disable")
def disable(body: DisableIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    ratelimit.check(f"2fa-disable:{user.id}", 10, 600)
    tf = db.get(TwoFactor, user.id)
    if not tf or not tf.enabled:
        raise HTTPException(409, "Two-step login is not on.")
    if not verify_password(body.password, user.password_hash):
        raise HTTPException(403, "Incorrect password.")
    if not check_second_factor(db, tf, body.code):
        raise HTTPException(422, "Incorrect code.")
    db.delete(tf)
    db.commit()
    return {"enabled": False}
