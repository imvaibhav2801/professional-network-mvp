from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import or_, select
from sqlalchemy.orm import Session
from app.api.deps import get_current_user
from app.db import get_db
from app.models import Block, ConnectionRequest, Notification, Profile, WarmIntroduction, User

router = APIRouter(prefix="/introductions", tags=["warm introductions"])


class IntroductionCreate(BaseModel):
    target_id: int
    intermediary_id: int
    purpose: str = Field(min_length=8, max_length=1000)


def connected_ids(db: Session, user_id: int) -> set[int]:
    rows = db.scalars(select(ConnectionRequest).where(
        ConnectionRequest.status == "accepted",
        or_(ConnectionRequest.sender_id == user_id, ConnectionRequest.receiver_id == user_id)
    )).all()
    return {row.receiver_id if row.sender_id == user_id else row.sender_id for row in rows}


def is_blocked(db: Session, a: int, b: int) -> bool:
    return db.scalar(select(Block.id).where(or_(
        (Block.blocker_id == a) & (Block.blocked_id == b),
        (Block.blocker_id == b) & (Block.blocked_id == a)
    )).limit(1)) is not None


def person(db: Session, user_id: int) -> dict:
    profile = db.scalar(select(Profile).where(Profile.user_id == user_id))
    return {"user_id": user_id, "display_name": profile.display_name if profile else "Crosslore member",
            "headline": profile.headline if profile else "", "location": profile.location if profile else ""}


def serialize(row: WarmIntroduction, db: Session, viewer_id: int) -> dict:
    return {"id": row.id, "requester": person(db, row.requester_id),
            "intermediary": person(db, row.intermediary_id), "target": person(db, row.target_id),
            "purpose": row.purpose, "status": row.status, "created_at": row.created_at.isoformat(),
            "my_role": "requester" if viewer_id == row.requester_id else "intermediary" if viewer_id == row.intermediary_id else "target"}


@router.get("/suggested/{target_id}")
def suggested_intermediaries(target_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    if target_id == user.id or not db.get(User, target_id):
        raise HTTPException(404, "Member not found.")
    mutuals = connected_ids(db, user.id) & connected_ids(db, target_id)
    mutuals = {uid for uid in mutuals if uid not in {user.id, target_id}
               and not is_blocked(db, user.id, uid) and not is_blocked(db, target_id, uid)}
    rows = db.scalars(select(Profile).where(Profile.user_id.in_(mutuals)).order_by(Profile.display_name.asc())).all() if mutuals else []
    return [{"user_id": p.user_id, "display_name": p.display_name, "headline": p.headline} for p in rows]


@router.post("/", status_code=201)
def request_introduction(payload: IntroductionCreate, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    if payload.target_id == user.id or payload.intermediary_id in {user.id, payload.target_id}:
        raise HTTPException(422, "Choose two different members other than yourself.")
    if not db.get(User, payload.target_id) or not db.get(User, payload.intermediary_id):
        raise HTTPException(404, "A selected member could not be found.")
    if is_blocked(db, user.id, payload.target_id) or is_blocked(db, user.id, payload.intermediary_id) or is_blocked(db, payload.target_id, payload.intermediary_id):
        raise HTTPException(403, "This introduction is unavailable.")
    if payload.intermediary_id not in connected_ids(db, user.id) or payload.intermediary_id not in connected_ids(db, payload.target_id):
        raise HTTPException(403, "The selected member is no longer a mutual connection.")
    duplicate = db.scalar(select(WarmIntroduction.id).where(
        WarmIntroduction.requester_id == user.id, WarmIntroduction.intermediary_id == payload.intermediary_id,
        WarmIntroduction.target_id == payload.target_id, WarmIntroduction.status.in_(["pending_intermediary", "pending_target"])
    ))
    if duplicate:
        raise HTTPException(409, "You already have a pending introduction for this member.")
    row = WarmIntroduction(requester_id=user.id, intermediary_id=payload.intermediary_id,
                           target_id=payload.target_id, purpose=payload.purpose.strip())
    db.add(row)
    db.add(Notification(user_id=payload.intermediary_id, kind="warm_intro",
                        message="A connection asked you to make a warm introduction."))
    db.commit(); db.refresh(row)
    return serialize(row, db, user.id)


@router.get("/mine")
def my_introductions(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = db.scalars(select(WarmIntroduction).where(or_(
        WarmIntroduction.requester_id == user.id, WarmIntroduction.intermediary_id == user.id,
        WarmIntroduction.target_id == user.id
    )).order_by(WarmIntroduction.created_at.desc()).limit(100)).all()
    return [serialize(row, db, user.id) for row in rows]


@router.patch("/{intro_id}")
def decide_introduction(intro_id: int, payload: dict, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    action = str(payload.get("action", "")).lower()
    if action not in {"approve", "decline"}:
        raise HTTPException(422, "Choose approve or decline.")
    row = db.get(WarmIntroduction, intro_id)
    if not row:
        raise HTTPException(404, "Introduction not found.")
    if row.status == "pending_intermediary" and user.id == row.intermediary_id:
        if action == "approve":
            if row.intermediary_id not in connected_ids(db, row.requester_id) or row.intermediary_id not in connected_ids(db, row.target_id):
                raise HTTPException(409, "The mutual connections changed; this introduction can no longer proceed.")
            row.status = "pending_target"
            db.add(Notification(user_id=row.target_id, kind="warm_intro_consent",
                                message="A mutual connection would like to introduce you to another Crosslore member."))
        else:
            row.status = "declined"
            db.add(Notification(user_id=row.requester_id, kind="warm_intro_declined",
                                message="Your warm introduction request was declined by the mutual connection."))
    elif row.status == "pending_target" and user.id == row.target_id:
        if action == "approve":
            row.status = "accepted"
            db.add(Notification(user_id=row.requester_id, kind="warm_intro_accepted",
                                message="Both members consented to your warm introduction. You can now reach out."))
            db.add(Notification(user_id=row.intermediary_id, kind="warm_intro_accepted",
                                message="The warm introduction you facilitated was accepted."))
        else:
            row.status = "declined"
            db.add(Notification(user_id=row.requester_id, kind="warm_intro_declined",
                                message="The member chose not to accept the warm introduction."))
            db.add(Notification(user_id=row.intermediary_id, kind="warm_intro_declined",
                                message="The member chose not to accept the warm introduction."))
    else:
        raise HTTPException(403, "Only the invited intermediary or recipient can respond at this stage.")
    db.commit(); db.refresh(row)
    return serialize(row, db, user.id)
