from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session
from app.api.deps import get_current_user
from app.core.config import settings
from app.db import get_db
from app.models import PushSubscription, User
from app.services import push

router = APIRouter(prefix="/push", tags=["push"])


@router.get("/key")
def key():
    return {"enabled": push.enabled(), "public_key": settings.vapid_public_key if push.enabled() else ""}


class Keys(BaseModel):
    p256dh: str = Field(min_length=10, max_length=200)
    auth: str = Field(min_length=6, max_length=100)


class SubIn(BaseModel):
    endpoint: str = Field(min_length=10, max_length=600, pattern=r"^https://")
    keys: Keys


@router.post("/subscribe", status_code=201)
def subscribe(body: SubIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    if not push.enabled():
        raise HTTPException(503, "Push notifications are not switched on yet.")
    existing = db.scalar(select(PushSubscription).where(PushSubscription.endpoint == body.endpoint))
    if existing:
        existing.user_id, existing.p256dh, existing.auth = user.id, body.keys.p256dh, body.keys.auth  # the device now belongs to whoever signed in on it
    else:
        if (db.scalar(select(func.count(PushSubscription.id)).where(PushSubscription.user_id == user.id)) or 0) >= 10:
            raise HTTPException(422, "You have notifications on too many devices. Turn some off first.")
        db.add(PushSubscription(user_id=user.id, endpoint=body.endpoint, p256dh=body.keys.p256dh, auth=body.keys.auth))
    db.commit()
    return {"ok": True}


class UnsubIn(BaseModel):
    endpoint: str = Field(min_length=10, max_length=600)


@router.post("/unsubscribe")
def unsubscribe(body: UnsubIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    db.execute(delete(PushSubscription).where(PushSubscription.endpoint == body.endpoint, PushSubscription.user_id == user.id))
    db.commit()
    return {"ok": True}


@router.post("/test")
def test(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    n = db.scalar(select(func.count(PushSubscription.id)).where(PushSubscription.user_id == user.id)) or 0
    if not n:
        raise HTTPException(409, "No device on this account has notifications turned on.")
    push.send_to_user(user.id, "Crosslore", "Notifications are working on this device.", "/notifications")
    return {"devices": n}
