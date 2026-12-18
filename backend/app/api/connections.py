from datetime import datetime, timedelta, timezone
from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, Field
from sqlalchemy import or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from app.api.deps import get_current_user
from app.db import get_db
from app.models import Block, ConnectionRequest, Notification, Profile, User
from app.services.reputation import award_points

router = APIRouter(prefix="/connections", tags=["connections"])

DAILY_REQUEST_LIMIT = 20          # requests a member can send per rolling 24 hours
RETRY_AFTER_DECLINE_DAYS = 14     # wait before asking someone who declined again


class ConnectionCreate(BaseModel):
    receiver_id: int
    message: str = Field(default="", max_length=500)


class ConnectionDecision(BaseModel):
    status: str  # accepted | declined (receiver) or withdrawn (sender)


def _aware(value: datetime) -> datetime:
    return value if value.tzinfo else value.replace(tzinfo=timezone.utc)


def _blocked(db: Session, a: int, b: int) -> bool:
    return db.scalar(select(Block.id).where(or_(
        (Block.blocker_id == a) & (Block.blocked_id == b),
        (Block.blocker_id == b) & (Block.blocked_id == a),
    )).limit(1)) is not None


def _pair_row(db: Session, a: int, b: int) -> ConnectionRequest | None:
    return db.scalar(select(ConnectionRequest).where(or_(
        (ConnectionRequest.sender_id == a) & (ConnectionRequest.receiver_id == b),
        (ConnectionRequest.sender_id == b) & (ConnectionRequest.receiver_id == a),
    )))


def _display_name(db: Session, user_id: int) -> str:
    profile = db.scalar(select(Profile).where(Profile.user_id == user_id))
    return profile.display_name if profile and profile.display_name else "A Crosslore member"


def _people(db: Session, user_ids: list[int]) -> dict[int, dict]:
    if not user_ids:
        return {}
    rows = db.scalars(select(Profile).where(Profile.user_id.in_(list(set(user_ids))))).all()
    return {p.user_id: {"user_id": p.user_id, "profile_id": p.id, "display_name": p.display_name, "headline": p.headline, "role": p.role, "industry": p.industry, "location": p.location} for p in rows}


def item(row: ConnectionRequest, me_id: int | None = None, people: dict | None = None) -> dict:
    data = {"id": row.id, "sender_id": row.sender_id, "receiver_id": row.receiver_id, "status": row.status, "message": row.message, "created_at": row.created_at}
    if me_id is not None:
        other = row.receiver_id if row.sender_id == me_id else row.sender_id
        data["direction"] = "outgoing" if row.sender_id == me_id else "incoming"
        data["person"] = (people or {}).get(other) or {"user_id": other, "profile_id": None, "display_name": "Crosslore member", "headline": "", "role": "", "industry": "", "location": ""}
    return data


def _state(me_id: int, other_id: int, row: ConnectionRequest | None, blocked: bool, now: datetime) -> dict:
    """What the connect button should show for this pair."""
    if blocked:
        return {"state": "blocked", "request_id": None, "retry_after": None}
    if row is None or row.status == "withdrawn":
        return {"state": "none", "request_id": None, "retry_after": None}
    if row.status == "accepted":
        return {"state": "connected", "request_id": row.id, "retry_after": None}
    if row.status == "pending":
        return {"state": "pending_out" if row.sender_id == me_id else "pending_in", "request_id": row.id, "retry_after": None}
    # declined: only the person who asked has to wait
    if row.sender_id == me_id:
        retry = _aware(row.created_at) + timedelta(days=RETRY_AFTER_DECLINE_DAYS)
        if now < retry:
            return {"state": "cooldown", "request_id": row.id, "retry_after": retry.isoformat()}
    return {"state": "none", "request_id": None, "retry_after": None}


@router.post("/", status_code=status.HTTP_201_CREATED)
def send_request(payload: ConnectionCreate, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    target = payload.receiver_id
    if target == user.id:
        raise HTTPException(status_code=400, detail="You cannot connect with yourself")
    if not db.get(User, target):
        raise HTTPException(status_code=404, detail="Person not found")
    if _blocked(db, user.id, target):
        raise HTTPException(status_code=403, detail="You can't send a request to this person.")
    message = payload.message.strip()
    me_name = _display_name(db, user.id)
    now = datetime.now(timezone.utc)
    existing = _pair_row(db, user.id, target)
    auto_accepted = False

    def check_daily_limit():
        since = now - timedelta(hours=24)
        sent = db.scalars(select(ConnectionRequest.id).where(ConnectionRequest.sender_id == user.id, ConnectionRequest.created_at >= since)).all()
        if len(sent) >= DAILY_REQUEST_LIMIT:
            raise HTTPException(status_code=429, detail=f"You've sent {DAILY_REQUEST_LIMIT} requests in the last 24 hours. Try again tomorrow, or wait for replies first.")

    if existing:
        if existing.status == "accepted":
            raise HTTPException(status_code=409, detail="You're already connected.")
        if existing.status == "pending":
            if existing.sender_id == user.id:
                raise HTTPException(status_code=409, detail="You already sent this person a request.")
            # They asked first, so asking back means yes.
            existing.status = "accepted"
            auto_accepted = True
            row = existing
            db.add(Notification(user_id=target, kind="connection", message=f"{me_name} accepted your connection request."))
            award_points(db, user.id, f"connection:{row.id}", 3, "Made a new connection")
            award_points(db, target, f"connection:{row.id}", 3, "Made a new connection")
        else:
            if existing.status == "declined" and existing.sender_id == user.id:
                retry = _aware(existing.created_at) + timedelta(days=RETRY_AFTER_DECLINE_DAYS)
                if now < retry:
                    raise HTTPException(status_code=409, detail=f"They haven't accepted your earlier request. You can try again after {retry.date().isoformat()}.")
            check_daily_limit()
            existing.sender_id, existing.receiver_id = user.id, target
            existing.status, existing.message, existing.created_at = "pending", message, now
            row = existing
            db.add(Notification(user_id=target, kind="connection", message=(f"{me_name} wants to connect: {message[:150]}" if message else f"{me_name} wants to connect.")))
    else:
        check_daily_limit()
        row = ConnectionRequest(sender_id=user.id, receiver_id=target, message=message)
        db.add(row)
        db.add(Notification(user_id=target, kind="connection", message=(f"{me_name} wants to connect: {message[:150]}" if message else f"{me_name} wants to connect.")))
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="A connection request already exists")
    db.refresh(row)
    return {**item(row), "auto_accepted": auto_accepted}


@router.get("/")
def list_requests(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = db.scalars(select(ConnectionRequest).where(or_(ConnectionRequest.sender_id == user.id, ConnectionRequest.receiver_id == user.id)).order_by(ConnectionRequest.created_at.desc())).all()
    hidden = set(db.scalars(select(Block.blocked_id).where(Block.blocker_id == user.id)).all()) | set(db.scalars(select(Block.blocker_id).where(Block.blocked_id == user.id)).all())
    rows = [r for r in rows if (r.receiver_id if r.sender_id == user.id else r.sender_id) not in hidden]
    people = _people(db, [r.receiver_id if r.sender_id == user.id else r.sender_id for r in rows])
    return [item(r, user.id, people) for r in rows]


@router.get("/summary")
def summary(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = db.scalars(select(ConnectionRequest).where(or_(ConnectionRequest.sender_id == user.id, ConnectionRequest.receiver_id == user.id))).all()
    return {
        "incoming_pending": sum(1 for r in rows if r.status == "pending" and r.receiver_id == user.id),
        "outgoing_pending": sum(1 for r in rows if r.status == "pending" and r.sender_id == user.id),
        "connections": sum(1 for r in rows if r.status == "accepted"),
    }


@router.get("/statuses")
def statuses(ids: str = Query(..., max_length=1000), user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Connection state for many people at once, so result lists can show the right button."""
    wanted: list[int] = []
    for part in ids.split(","):
        part = part.strip()
        if part.isdigit() and int(part) != user.id:
            wanted.append(int(part))
    wanted = list(dict.fromkeys(wanted))[:100]
    now = datetime.now(timezone.utc)
    result = {}
    for other in wanted:
        result[str(other)] = _state(user.id, other, _pair_row(db, user.id, other), _blocked(db, user.id, other), now)
    return result


@router.patch("/{request_id}")
def decide_request(request_id: int, payload: ConnectionDecision, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    if payload.status not in {"accepted", "declined", "withdrawn"}:
        raise HTTPException(status_code=400, detail="Status must be accepted, declined or withdrawn")
    row = db.get(ConnectionRequest, request_id)
    if not row or user.id not in (row.sender_id, row.receiver_id):
        raise HTTPException(status_code=404, detail="Request not found")
    if payload.status == "withdrawn":
        if row.sender_id != user.id:
            raise HTTPException(status_code=403, detail="Only the person who sent a request can withdraw it")
    elif row.receiver_id != user.id:
        raise HTTPException(status_code=404, detail="Request not found")
    if row.status != "pending":
        raise HTTPException(status_code=409, detail="This request has already been handled")
    if payload.status == "accepted":
        if _blocked(db, row.sender_id, row.receiver_id):
            raise HTTPException(status_code=403, detail="This request can no longer be accepted.")
        db.add(Notification(user_id=row.sender_id, kind="connection", message=f"{_display_name(db, user.id)} accepted your connection request."))
        award_points(db, row.sender_id, f"connection:{row.id}", 3, "Made a new connection")
        award_points(db, row.receiver_id, f"connection:{row.id}", 3, "Made a new connection")
    row.status = payload.status
    db.commit()
    db.refresh(row)
    return item(row)


@router.delete("/{request_id}")
def remove_connection(request_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Remove an existing connection. Either person can do it, and either can reconnect later."""
    row = db.get(ConnectionRequest, request_id)
    if not row or user.id not in (row.sender_id, row.receiver_id) or row.status != "accepted":
        raise HTTPException(status_code=404, detail="Connection not found")
    db.delete(row)
    db.commit()
    return {"status": "removed"}
