"""Bookable mentor availability: mentors publish time slots, mentees book one, both get a calendar file."""
from datetime import datetime, timedelta, timezone
from fastapi import APIRouter, Depends, HTTPException, Response
from pydantic import BaseModel, Field
from sqlalchemy import select, update
from sqlalchemy.orm import Session
from app.api.deps import get_current_user
from app.db import get_db
from app.models import MentorProfile, MentorRate, MentorSession, MentorSlot, Notification, Profile, User
from app.services.visibility import blocked_ids

router = APIRouter(prefix="/engage", tags=["scheduling"])


def _aware(dt: datetime) -> datetime:
    return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)


def _name(db: Session, uid: int) -> str:
    p = db.scalar(select(Profile).where(Profile.user_id == uid))
    return p.display_name if p else "Member"


def _slot(s: MentorSlot) -> dict:
    return {"id": s.id, "starts_at": _aware(s.starts_at).isoformat(), "duration_minutes": s.duration_minutes, "booked": s.session_id is not None}


class SlotIn(BaseModel):
    starts_at: datetime
    duration_minutes: int = Field(default=30, ge=15, le=120)


@router.get("/my-slots")
def my_slots(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    now = datetime.now(timezone.utc) - timedelta(hours=1)
    rows = [s for s in db.scalars(select(MentorSlot).where(MentorSlot.mentor_id == user.id).order_by(MentorSlot.starts_at)).all() if _aware(s.starts_at) >= now]
    return [_slot(s) for s in rows]


@router.post("/my-slots", status_code=201)
def add_slot(body: SlotIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    mp = db.scalar(select(MentorProfile).where(MentorProfile.user_id == user.id))
    if not mp or not mp.active:
        raise HTTPException(409, "List yourself as a mentor first, then add times.")
    start = _aware(body.starts_at).astimezone(timezone.utc)
    if start < datetime.now(timezone.utc) + timedelta(minutes=30):
        raise HTTPException(422, "Choose a time at least 30 minutes from now.")
    if start > datetime.now(timezone.utc) + timedelta(days=120):
        raise HTTPException(422, "Choose a time within the next 120 days.")
    mine = [s for s in db.scalars(select(MentorSlot).where(MentorSlot.mentor_id == user.id)).all() if _aware(s.starts_at) >= datetime.now(timezone.utc)]
    if len(mine) >= 60:
        raise HTTPException(422, "You can have up to 60 open times. Remove some first.")
    for s in mine:
        a, b = _aware(s.starts_at), _aware(s.starts_at) + timedelta(minutes=s.duration_minutes)
        if start < b and start + timedelta(minutes=body.duration_minutes) > a:
            raise HTTPException(409, "That overlaps a time you already added.")
    slot = MentorSlot(mentor_id=user.id, starts_at=start, duration_minutes=body.duration_minutes)
    db.add(slot)
    db.commit()
    return _slot(slot)


@router.delete("/my-slots/{slot_id}", status_code=204)
def delete_slot(slot_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    s = db.get(MentorSlot, slot_id)
    if not s or s.mentor_id != user.id:
        raise HTTPException(404, "Time not found.")
    if s.session_id:
        raise HTTPException(409, "This time is booked. Cancel the session instead.")
    db.delete(s)
    db.commit()


@router.get("/mentors/{mentor_id}/slots")
def open_slots(mentor_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    if mentor_id in blocked_ids(db, user.id):
        raise HTTPException(404, "Mentor not found.")
    now = datetime.now(timezone.utc)
    rows = db.scalars(select(MentorSlot).where(MentorSlot.mentor_id == mentor_id, MentorSlot.session_id.is_(None)).order_by(MentorSlot.starts_at)).all()
    rate = db.get(MentorRate, mentor_id)
    price = rate.price_inr if rate else 0
    return [{**_slot(s), "price_inr": price} for s in rows if _aware(s.starts_at) > now][:40]


class BookIn(BaseModel):
    topic: str = Field(min_length=3, max_length=180)
    message: str = Field(default="", max_length=1000)


def create_booking(db: Session, user: User, slot_id: int, topic: str, message: str = "") -> dict:
    """Book a slot for `user`. Raises HTTPException when it can't be done; commits on success."""
    s = db.get(MentorSlot, slot_id)
    if not s or _aware(s.starts_at) <= datetime.now(timezone.utc):
        raise HTTPException(404, "That time is no longer available.")
    if s.mentor_id == user.id:
        raise HTTPException(422, "You can't book your own time.")
    if s.mentor_id in blocked_ids(db, user.id):
        raise HTTPException(404, "That time is no longer available.")
    session = MentorSession(mentor_id=s.mentor_id, requester_id=user.id, topic=topic.strip(), message=message.strip(),
                            proposed_at=_aware(s.starts_at).isoformat(), duration_minutes=s.duration_minutes, status="accepted")
    db.add(session)
    db.flush()
    # Claim the slot only if nobody else has: guards against two people booking at once.
    claimed = db.execute(update(MentorSlot).where(MentorSlot.id == slot_id, MentorSlot.session_id.is_(None)).values(session_id=session.id)).rowcount
    if not claimed:
        db.rollback()
        raise HTTPException(409, "Someone just booked that time. Pick another.")
    db.add(Notification(user_id=s.mentor_id, kind="mentor", message=f"{_name(db, user.id)} booked a session with you: “{topic[:60]}”."))
    db.commit()
    return {"session_id": session.id, "starts_at": _aware(s.starts_at).isoformat()}


@router.post("/slots/{slot_id}/book", status_code=201)
def book(slot_id: int, body: BookIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    s = db.get(MentorSlot, slot_id)
    if s:
        rate = db.get(MentorRate, s.mentor_id)
        if rate and rate.price_inr > 0:
            raise HTTPException(402, "This mentor charges for sessions. Pay to book this time.")
    return create_booking(db, user, slot_id, body.topic, body.message)


def _ics_escape(t: str) -> str:
    return t.replace("\\", "\\\\").replace(";", "\\;").replace(",", "\\,").replace("\n", "\\n")


@router.get("/mentor-sessions/{session_id}/ics")
def ics(session_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    s = db.get(MentorSession, session_id)
    if not s or user.id not in (s.mentor_id, s.requester_id):
        raise HTTPException(404, "Session not found.")
    try:
        start = _aware(datetime.fromisoformat(s.proposed_at))
    except ValueError:
        raise HTTPException(409, "This session has no fixed time yet.")
    end = start + timedelta(minutes=s.duration_minutes)
    f = lambda d: d.astimezone(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    other = _name(db, s.requester_id if user.id == s.mentor_id else s.mentor_id)
    body = "\r\n".join(["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//Crosslore//Mentoring//EN", "BEGIN:VEVENT", f"UID:session-{s.id}@crosslore",
                        f"DTSTAMP:{f(datetime.now(timezone.utc))}", f"DTSTART:{f(start)}", f"DTEND:{f(end)}", f"SUMMARY:{_ics_escape('Crosslore mentoring: ' + s.topic)}",
                        f"DESCRIPTION:{_ics_escape('With ' + other + '. Open Crosslore > Rooms, mentors & alerts to join the video call.')}", "END:VEVENT", "END:VCALENDAR", ""])
    return Response(body, media_type="text/calendar", headers={"Content-Disposition": f'attachment; filename="crosslore-session-{s.id}.ics"'})
