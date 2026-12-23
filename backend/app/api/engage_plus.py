"""Builds on the Engage workspace: alert notifications, digest emails, room workspaces and mentor profiles."""
import hashlib
import hmac
import json
import re
import secrets
from datetime import datetime, timedelta, timezone
from fastapi import APIRouter, Depends, Header, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.orm import Session
from app.api.deps import get_current_user
from app.api.engage import matching_rows
from app.api.insights import completeness
from app.core import ratelimit
from app.core.config import settings
from app.db import get_db
from app.models import (CollaborationRoom, CollaborationRoomMember, ConnectionRequest, DigestLog, DigestPreference, GigRequest, JobPosting,
                        MentorProfile, MentorSession, Notification, Profile, ProfileView, RoomLink, RoomMessage, RoomTask, SavedSearch,
                        SavedSearchState, User)
from app.services.email import send_email
from app.services.visibility import blocked_ids


def _review_summary(db, user_id):
    from app.api.reviews import summary
    return summary(db, user_id)


router = APIRouter(prefix="/engage", tags=["Crosslore engagement"])


def _aware(v: datetime) -> datetime:
    return v if v.tzinfo else v.replace(tzinfo=timezone.utc)


def _list(raw) -> list:
    try:
        v = json.loads(raw or "[]")
        return v if isinstance(v, list) else []
    except (TypeError, ValueError):
        return []


def _name(db: Session, uid: int) -> str:
    p = db.scalar(select(Profile).where(Profile.user_id == uid))
    return p.display_name if p else "Member"


# ------------------------------------------------------------ saved-search alerts

@router.post("/saved-searches/refresh")
def refresh_alerts(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Turn new matches into notifications. The app calls this at most every half hour; repeated calls never repeat an alert."""
    created, now = 0, datetime.now(timezone.utc)
    for s in db.scalars(select(SavedSearch).where(SavedSearch.user_id == user.id, SavedSearch.alert_enabled.is_(True))).all():
        state = db.get(SavedSearchState, s.id)
        since = _aware(state.last_notified_at) if state else _aware(s.created_at)
        new = [r for r in matching_rows(db, s) if _aware(r.created_at) > since and getattr(r, "poster_id", getattr(r, "organizer_id", None)) != user.id]
        if new:
            noun = {"opportunities": "opportunit", "gigs": "job", "jobs": "job"}[s.search_type]
            noun = noun + ("y" if noun.endswith("t") and len(new) == 1 else "ies" if noun.endswith("t") else "s" if len(new) != 1 else "")
            db.add(Notification(user_id=user.id, kind="alert", message=f"{len(new)} new {noun} match your saved search: {s.label}"[:300]))
            created += 1
        if state:
            state.last_notified_at = now
        else:
            db.add(SavedSearchState(search_id=s.id, last_notified_at=now))
    db.commit()
    return {"notifications": created}


# ------------------------------------------------------------ digest

def _unsub_token(user_id: int) -> str:
    return hmac.new(settings.jwt_secret.encode(), f"digest-unsub:{user_id}".encode(), hashlib.sha256).hexdigest()[:32]


def unsubscribe_links(user: User) -> tuple[str, str]:
    """(page for people, API address for mail apps). The token only proves the link came from us; it can only switch the digest off."""
    q = f"u={user.id}&t={_unsub_token(user.id)}"
    return f"{settings.frontend_url.rstrip('/')}/unsubscribe?{q}", f"{settings.backend_url.rstrip('/')}{settings.api_v1_prefix}/engage/digest/unsubscribe?{q}"


def build_digest(db: Session, user: User) -> dict:
    now = datetime.now(timezone.utc)
    week = now - timedelta(days=7)
    name = user.profile.display_name if user.profile else "there"
    sections: list[dict] = []
    v7 = sum(1 for v in db.scalars(select(ProfileView).where(ProfileView.profile_user_id == user.id)).all() if _aware(v.created_at) >= week)
    pending = int(db.scalar(select(func.count(ConnectionRequest.id)).where(ConnectionRequest.receiver_id == user.id, ConnectionRequest.status == "pending")) or 0)
    unread = int(db.scalar(select(func.count(Notification.id)).where(Notification.user_id == user.id, Notification.is_read.is_(False))) or 0)
    lines = []
    if v7: lines.append(f"{v7} {'person' if v7 == 1 else 'people'} viewed your profile this week.")
    if pending: lines.append(f"{pending} connection request{'s are' if pending != 1 else ' is'} waiting for you.")
    if unread: lines.append(f"You have {unread} unread notification{'s' if unread != 1 else ''}.")
    if lines: sections.append({"title": "Your week", "lines": lines})
    found = []
    for s in db.scalars(select(SavedSearch).where(SavedSearch.user_id == user.id)).all():
        found += [f"{r.title} ({s.label})" for r in matching_rows(db, s) if _aware(r.created_at) >= week][:3]
    if found:
        sections.append({"title": "New matches for your saved searches", "lines": found[:6]})
    else:
        skills = [x.lower() for x in _list(user.profile.skills)] if user.profile else []
        picks = [f"{j.title} at {j.company}" for j in db.scalars(select(JobPosting).where(JobPosting.is_active.is_(True), JobPosting.poster_id != user.id, JobPosting.created_at >= week).limit(50)) if any(k in f"{j.title} {j.skills} {j.description}".lower() for k in skills)][:3]
        picks += [f"Job: {g.title}" for g in db.scalars(select(GigRequest).where(GigRequest.status == "open", GigRequest.poster_id != user.id, GigRequest.created_at >= week).limit(50)) if any(k in f"{g.title} {g.description} {g.category}".lower() for k in skills)][:3]
        if picks: sections.append({"title": "Work that fits your skills", "lines": picks})
    todo = [i for i in completeness(db, user)["items"] if not i["done"]][:2]
    if todo: sections.append({"title": "Strengthen your profile", "lines": [f"{i['label']} (+{i['weight']}%)" for i in todo]})
    body = "\n\n".join(s["title"] + "\n" + "\n".join("  - " + l for l in s["lines"]) for s in sections) if sections else "A quiet week. Share a post or reach out to someone new, and your next digest will have more."
    page, api_url = unsubscribe_links(user)
    return {"subject": "Your week on Crosslore", "sections": sections,
            "headers": {"List-Unsubscribe": f"<{api_url}>", "List-Unsubscribe-Post": "List-Unsubscribe=One-Click"},
            "text": f"Hi {name},\n\nHere is your week on Crosslore.\n\n{body}\n\nOpen Crosslore: {settings.frontend_url.rstrip('/')}\nChange or turn off these emails in the Engage page, under Email digest.\nUnsubscribe from these emails: {page}\n"}


@router.get("/digest/content")
def digest_content(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return build_digest(db, user)


@router.post("/digest/send-me")
def digest_send_me(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    ratelimit.check(f"digest:{user.id}", 3, 86400)
    d = build_digest(db, user)
    sent = send_email(user.email, d["subject"], d["text"], d["headers"])
    return {"sent": sent, "message": "Digest sent to your email." if sent else "Email isn't set up on this server yet, so nothing was sent. Here is what it would say.", "digest": d}


@router.post("/digest/unsubscribe")
def digest_unsubscribe(u: int = Query(...), t: str = Query(...), db: Session = Depends(get_db)):
    """Works without signing in, because it is opened from an email (and called by mail apps for one-click unsubscribe)."""
    ratelimit.check(f"unsub:{u}", 20, 3600)
    if not hmac.compare_digest(_unsub_token(u), t):
        raise HTTPException(400, "This unsubscribe link isn't valid. Open Engage and turn the email digest off there.")
    pref = db.get(DigestPreference, u)
    if pref:
        pref.email_enabled = False
    elif db.get(User, u):
        db.add(DigestPreference(user_id=u, cadence="weekly", email_enabled=False))
    db.commit()
    return {"ok": True}


@router.post("/digest/run")
def digest_run(x_digest_secret: str = Header(default=""), db: Session = Depends(get_db)):
    """For an external scheduler (daily). Emails members who turned the digest on and are due one."""
    if not settings.digest_secret or not secrets.compare_digest(x_digest_secret, settings.digest_secret):
        raise HTTPException(403, "Not allowed.")
    now = datetime.now(timezone.utc)
    sent = skipped = 0
    for pref in db.scalars(select(DigestPreference).where(DigestPreference.email_enabled.is_(True), DigestPreference.cadence != "off").limit(2000)).all():
        user = db.get(User, pref.user_id)
        if not user:
            continue
        last = db.scalar(select(func.max(DigestLog.sent_at)).where(DigestLog.user_id == user.id))
        gap = timedelta(hours=20) if pref.cadence == "daily" else timedelta(days=6, hours=20)
        if last and now - _aware(last) < gap:
            skipped += 1
            continue
        d = build_digest(db, user)
        if d["sections"] and send_email(user.email, d["subject"], d["text"], d["headers"]):
            db.add(DigestLog(user_id=user.id))
            sent += 1
        else:
            skipped += 1
    db.commit()
    return {"sent": sent, "skipped": skipped}


# ------------------------------------------------------------ room workspace

def _member_room(db: Session, room_id: int, user: User) -> CollaborationRoom:
    room = db.get(CollaborationRoom, room_id)
    if not room or not db.scalar(select(CollaborationRoomMember.id).where(CollaborationRoomMember.room_id == room_id, CollaborationRoomMember.user_id == user.id)):
        raise HTTPException(404, "Room not found. Join the room first to open its workspace.")
    return room


class MessageIn(BaseModel):
    body: str = Field(min_length=1, max_length=1500)


class TaskIn(BaseModel):
    title: str = Field(min_length=2, max_length=180)
    due_date: str = Field(default="", max_length=40)
    assignee_id: int | None = None


class LinkIn(BaseModel):
    title: str = Field(min_length=2, max_length=160)
    url: str = Field(max_length=1000)


@router.get("/rooms/{room_id}")
def room_detail(room_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    r = _member_room(db, room_id, user)
    ids = list(db.scalars(select(CollaborationRoomMember.user_id).where(CollaborationRoomMember.room_id == room_id)).all())
    return {"id": r.id, "title": r.title, "purpose": r.purpose, "topic": r.topic, "room_url": r.room_url, "is_owner": r.owner_id == user.id,
            "members": [{"user_id": i, "name": _name(db, i), "owner": i == r.owner_id} for i in ids]}


@router.get("/rooms/{room_id}/messages")
def room_messages(room_id: int, after: int = Query(default=0, ge=0), user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    _member_room(db, room_id, user)
    q = select(RoomMessage).where(RoomMessage.room_id == room_id, RoomMessage.id > after)
    rows = db.scalars((q.order_by(RoomMessage.id.desc()) if after == 0 else q.order_by(RoomMessage.id.asc())).limit(100)).all()
    if after == 0:
        rows = list(reversed(rows))
    return [{"id": m.id, "user_id": m.user_id, "name": _name(db, m.user_id), "body": m.body, "created_at": m.created_at, "mine": m.user_id == user.id} for m in rows]


@router.post("/rooms/{room_id}/messages", status_code=201)
def room_post(room_id: int, payload: MessageIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    _member_room(db, room_id, user)
    ratelimit.check(f"room-msg:{user.id}", 120, 3600)
    body = payload.body.strip()
    if not body:
        raise HTTPException(422, "Write a message first.")
    m = RoomMessage(room_id=room_id, user_id=user.id, body=body)
    db.add(m)
    db.commit()
    db.refresh(m)
    return {"id": m.id, "user_id": user.id, "name": _name(db, user.id), "body": m.body, "created_at": m.created_at, "mine": True}


def _task(db: Session, t: RoomTask, me: int) -> dict:
    return {"id": t.id, "title": t.title, "due_date": t.due_date, "status": t.status, "by": _name(db, t.creator_id),
            "assignee": {"user_id": t.assignee_id, "name": _name(db, t.assignee_id)} if t.assignee_id else None, "mine": t.creator_id == me}


@router.get("/rooms/{room_id}/tasks")
def room_tasks(room_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    _member_room(db, room_id, user)
    return [_task(db, t, user.id) for t in db.scalars(select(RoomTask).where(RoomTask.room_id == room_id).order_by(RoomTask.id.asc())).all()]


@router.post("/rooms/{room_id}/tasks", status_code=201)
def room_add_task(room_id: int, payload: TaskIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    _member_room(db, room_id, user)
    if payload.assignee_id and not db.scalar(select(CollaborationRoomMember.id).where(CollaborationRoomMember.room_id == room_id, CollaborationRoomMember.user_id == payload.assignee_id)):
        raise HTTPException(422, "You can only assign a task to a member of this room.")
    t = RoomTask(room_id=room_id, creator_id=user.id, assignee_id=payload.assignee_id, title=payload.title.strip(), due_date=payload.due_date.strip())
    db.add(t)
    if payload.assignee_id and payload.assignee_id != user.id:
        db.add(Notification(user_id=payload.assignee_id, kind="room_task", message=f"{_name(db, user.id)} assigned you a task: {t.title[:80]}"))
    db.commit()
    db.refresh(t)
    return _task(db, t, user.id)


@router.patch("/rooms/{room_id}/tasks/{task_id}")
def room_move_task(room_id: int, task_id: int, status: str = Query(pattern="^(todo|doing|done)$"), user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    _member_room(db, room_id, user)
    t = db.get(RoomTask, task_id)
    if not t or t.room_id != room_id:
        raise HTTPException(404, "Task not found.")
    t.status = status
    db.commit()
    return _task(db, t, user.id)


@router.delete("/rooms/{room_id}/tasks/{task_id}", status_code=204)
def room_delete_task(room_id: int, task_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    r = _member_room(db, room_id, user)
    t = db.get(RoomTask, task_id)
    if not t or t.room_id != room_id:
        raise HTTPException(404, "Task not found.")
    if user.id not in {t.creator_id, r.owner_id}:
        raise HTTPException(403, "Only the task creator or the room owner can delete this task.")
    db.delete(t)
    db.commit()


@router.get("/rooms/{room_id}/links")
def room_links(room_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    _member_room(db, room_id, user)
    return [{"id": l.id, "title": l.title, "url": l.url, "by": _name(db, l.user_id), "mine": l.user_id == user.id} for l in db.scalars(select(RoomLink).where(RoomLink.room_id == room_id).order_by(RoomLink.id.desc())).all()]


@router.post("/rooms/{room_id}/links", status_code=201)
def room_add_link(room_id: int, payload: LinkIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    _member_room(db, room_id, user)
    url = payload.url.strip()
    if not re.match(r"^https?://[^\s]+$", url, re.I):
        raise HTTPException(422, "Add a full link starting with http:// or https://")
    l = RoomLink(room_id=room_id, user_id=user.id, title=payload.title.strip(), url=url)
    db.add(l)
    db.commit()
    db.refresh(l)
    return {"id": l.id, "title": l.title, "url": l.url, "by": _name(db, user.id), "mine": True}


@router.delete("/rooms/{room_id}/links/{link_id}", status_code=204)
def room_delete_link(room_id: int, link_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    r = _member_room(db, room_id, user)
    l = db.get(RoomLink, link_id)
    if not l or l.room_id != room_id:
        raise HTTPException(404, "Link not found.")
    if user.id not in {l.user_id, r.owner_id}:
        raise HTTPException(403, "Only the person who added this link or the room owner can remove it.")
    db.delete(l)
    db.commit()


# ------------------------------------------------------------ mentor profiles and session links

class MentorIn(BaseModel):
    topics: list[str] = Field(min_length=1, max_length=10)
    bio: str = Field(default="", max_length=600)
    availability: str = Field(default="", max_length=160)
    active: bool = True


def _mentor_json(db: Session, m: MentorProfile, viewer: User | None) -> dict:
    p = db.scalar(select(Profile).where(Profile.user_id == m.user_id))
    topics = [str(t) for t in _list(m.topics)]
    wants = {x.lower() for x in (_list(viewer.profile.interests) + _list(viewer.profile.collaboration_goals) if viewer and viewer.profile else [])}
    overlap = [t for t in topics if t.lower() in wants or any(w in t.lower() for w in wants if len(w) > 3)]
    return {"user_id": m.user_id, "profile_id": p.id if p else None, "name": p.display_name if p else "Member", "headline": p.headline if p else "", "industry": p.industry if p else "",
            "topics": topics, "bio": m.bio, "availability": m.availability, "active": m.active, "matches_you": overlap[:3], "rating": _review_summary(db, m.user_id)}


@router.get("/mentor-profile")
def my_mentor_profile(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    m = db.scalar(select(MentorProfile).where(MentorProfile.user_id == user.id))
    return _mentor_json(db, m, user) if m else None


@router.put("/mentor-profile")
def save_mentor_profile(payload: MentorIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    if not user.profile:
        raise HTTPException(409, "Create your profile first.")
    topics = list(dict.fromkeys(t.strip()[:60] for t in payload.topics if t.strip()))[:10]
    if not topics:
        raise HTTPException(422, "Add at least one topic you can mentor on.")
    m = db.scalar(select(MentorProfile).where(MentorProfile.user_id == user.id)) or MentorProfile(user_id=user.id)
    m.topics, m.bio, m.availability, m.active = json.dumps(topics), payload.bio.strip(), payload.availability.strip(), payload.active
    db.add(m)
    db.commit()
    db.refresh(m)
    return _mentor_json(db, m, user)


@router.get("/mentors/listed")
def listed_mentors(q: str = Query(default="", max_length=80), user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    hidden = blocked_ids(db, user.id)
    out = []
    for m in db.scalars(select(MentorProfile).where(MentorProfile.active.is_(True), MentorProfile.user_id != user.id).order_by(MentorProfile.created_at.desc()).limit(300)).all():
        if m.user_id in hidden:
            continue
        j = _mentor_json(db, m, user)
        if q and q.lower() not in f"{j['name']} {j['headline']} {' '.join(j['topics'])} {m.bio}".lower():
            continue
        out.append(j)
    out.sort(key=lambda j: -len(j["matches_you"]))
    return out


@router.get("/mentor-sessions/{session_id}/join")
def session_join_link(session_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """A private video-call link, only for the two people in an accepted session."""
    s = db.get(MentorSession, session_id)
    if not s or user.id not in {s.mentor_id, s.requester_id}:
        raise HTTPException(404, "Session not found.")
    if s.status != "accepted":
        raise HTTPException(409, "The video link is available once the mentor accepts the session.")
    token = hmac.new(settings.jwt_secret.encode(), f"mentor-session:{s.id}".encode(), hashlib.sha256).hexdigest()[:20]
    return {"url": f"https://{settings.jitsi_domain}/Crosslore-Mentoring-{s.id}-{token}", "proposed_at": s.proposed_at}
