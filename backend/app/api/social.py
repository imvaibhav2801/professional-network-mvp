import asyncio
import base64
import binascii
import re
from collections import Counter
from datetime import datetime, timedelta, timezone
from fastapi import APIRouter, Body, Depends, HTTPException, Query, Request, Response, WebSocket, WebSocketDisconnect
from fastapi.encoders import jsonable_encoder
from fastapi.responses import JSONResponse, RedirectResponse
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session
from app.api.deps import get_current_user, get_optional_user
from app.api.profile_extra import serialize as serialize_extra
from app.core import ratelimit
from app.core.security import hash_password, verify_password
from app.db import get_db, SessionLocal
from app.services import plans
from app.core.config import settings
from app.core.security import jwt
from app.models import (Block, ConnectionRequest, Endorsement, Group, Message, Notification, Opportunity, Post, PostComment,
                        PostReaction, PostMedia, Profile, ProfileAvatar, ProfileShowcase, ProfileMeta, ProfileView, Project, Recommendation,
                        ReputationEvent, SavedOpportunity, SavedPost, User, UserSettings, GroupMember, ProfileExtra, SecuritySession)
from app.services.extras import extras_for
from app.services.visibility import blocked_ids, can_view_profile, connected_ids, display_names, members_only_ids
import json
import io
import uuid
from app.services.storage import upload_object, create_download_url, delete_object, StorageNotConfigured

router = APIRouter(tags=["social"])

OPEN_TO_CHOICES = ["Opportunities", "Collaborations", "Mentoring", "Learning partners", "Freelance work"]


def _profile_or_404(db: Session, profile_id: int, viewer: User | None) -> Profile:
    profile = db.get(Profile, profile_id)
    if not profile or not can_view_profile(db, viewer, profile.user_id):
        raise HTTPException(404, "Profile not found")
    if viewer and profile.user_id in blocked_ids(db, viewer.id):
        raise HTTPException(404, "Profile not found")
    return profile


def _name(db: Session, user_id: int) -> str:
    p = db.scalar(select(Profile).where(Profile.user_id == user_id))
    return p.display_name if p and p.display_name else "A Crosslore member"


def _settings(db: Session, user_id: int) -> UserSettings:
    row = db.scalar(select(UserSettings).where(UserSettings.user_id == user_id))
    if not row:
        row = UserSettings(user_id=user_id)
        db.add(row)
        db.flush()
    return row


def _like(text: str) -> str:
    return "%" + text.strip().replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_") + "%"


# ---------------------------------------------------------------- photos

MAX_PHOTO_BYTES = 150_000


def _sniff(data: bytes) -> str | None:
    if data.startswith(b"\xff\xd8\xff"):
        return "image/jpeg"
    if data.startswith(b"\x89PNG\r\n\x1a\n"):
        return "image/png"
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return "image/webp"
    return None


@router.put("/profiles/me/avatar")
def set_avatar(payload: dict = Body(...), user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    ratelimit.check(f"avatar:{user.id}", 10, 3600)
    raw = str(payload.get("data_url", ""))
    if len(raw) > MAX_PHOTO_BYTES * 2:
        raise HTTPException(413, "That photo is too large. Choose a smaller image.")
    match = re.fullmatch(r"data:image/(?:jpeg|png|webp);base64,([A-Za-z0-9+/=]+)", raw)
    if not match:
        raise HTTPException(422, "Choose a JPEG, PNG or WebP image.")
    try:
        data = base64.b64decode(match.group(1), validate=True)
    except binascii.Error:
        raise HTTPException(422, "That image could not be read.")
    if len(data) > MAX_PHOTO_BYTES:
        raise HTTPException(413, "That photo is too large. Choose a smaller image.")
    content_type = _sniff(data)  # trust the bytes, not the label the browser sent
    if not content_type:
        raise HTTPException(422, "Choose a JPEG, PNG or WebP image.")
    object_key = None
    try:
        object_key = upload_object(f"profiles/{user.id}/avatar/{uuid.uuid4().hex}", io.BytesIO(data), content_type)
    except StorageNotConfigured:
        pass
    row = db.scalar(select(ProfileAvatar).where(ProfileAvatar.user_id == user.id))
    if row:
        if row.object_key:
            try: delete_object(row.object_key)
            except Exception: pass
        row.content_type, row.data, row.object_key = content_type, (b"" if object_key else data), object_key
    else:
        db.add(ProfileAvatar(user_id=user.id, content_type=content_type, data=(b"" if object_key else data), object_key=object_key))
    db.commit()
    return {"status": "saved", "storage": "object" if object_key else "database"}


@router.delete("/profiles/me/avatar")
def delete_avatar(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    row = db.scalar(select(ProfileAvatar).where(ProfileAvatar.user_id == user.id))
    if row:
        db.delete(row)
        db.commit()
    return {"status": "removed"}


@router.get("/profiles/{profile_id}/avatar")
def get_avatar(profile_id: int, user: User | None = Depends(get_optional_user), db: Session = Depends(get_db)):
    profile = _profile_or_404(db, profile_id, user)
    row = db.scalar(select(ProfileAvatar).where(ProfileAvatar.user_id == profile.user_id))
    if not row:
        raise HTTPException(404, "No photo")
    members_only = profile.user_id in members_only_ids(db)
    if row.object_key:
        return RedirectResponse(create_download_url(row.object_key, 300), status_code=307)
    return Response(content=row.data, media_type=row.content_type, headers={
        "Cache-Control": "private, max-age=300" if members_only else "public, max-age=300",
        "X-Content-Type-Options": "nosniff",
    })


# ---------------------------------------------------------------- endorsements

@router.get("/profiles/{profile_id}/endorsements")
def list_endorsements(profile_id: int, user: User | None = Depends(get_optional_user), db: Session = Depends(get_db)):
    profile = _profile_or_404(db, profile_id, user)
    rows = db.scalars(select(Endorsement).where(Endorsement.profile_user_id == profile.user_id).order_by(Endorsement.created_at.desc()).limit(1000)).all()
    names = display_names(db, [r.endorser_id for r in rows])
    out = []
    for skill in json.loads(profile.skills or "[]"):
        mine = [r for r in rows if r.skill.lower() == skill.lower()]
        out.append({"skill": skill, "count": len(mine), "endorsed_by_me": bool(user and any(r.endorser_id == user.id for r in mine)),
                    "endorsers": [names[r.endorser_id].display_name for r in mine[:3] if r.endorser_id in names]})
    out.sort(key=lambda x: -x["count"])
    return out


@router.post("/profiles/{profile_id}/endorsements")
def toggle_endorsement(profile_id: int, payload: dict = Body(...), user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    profile = _profile_or_404(db, profile_id, user)
    if profile.user_id == user.id:
        raise HTTPException(400, "You can't endorse your own skills.")
    skill = str(payload.get("skill", "")).strip()
    listed = next((s for s in json.loads(profile.skills or "[]") if s.lower() == skill.lower()), None)
    if not listed:
        raise HTTPException(422, "That skill isn't listed on this profile.")
    if profile.user_id not in connected_ids(db, user.id):
        raise HTTPException(403, "Connect with this person before endorsing their skills.")
    ratelimit.check(f"endorse:{user.id}", 60, 3600)
    row = db.scalar(select(Endorsement).where(Endorsement.profile_user_id == profile.user_id, Endorsement.endorser_id == user.id, func.lower(Endorsement.skill) == listed.lower()))
    if row:
        db.delete(row)
        endorsed = False
    else:
        db.add(Endorsement(profile_user_id=profile.user_id, endorser_id=user.id, skill=listed[:60]))
        db.add(Notification(user_id=profile.user_id, kind="endorsement", message=f"{_name(db, user.id)} endorsed you for {listed[:60]}."))
        endorsed = True
    db.commit()
    count = db.scalar(select(func.count()).select_from(Endorsement).where(Endorsement.profile_user_id == profile.user_id, func.lower(Endorsement.skill) == listed.lower())) or 0
    return {"skill": listed, "endorsed_by_me": endorsed, "count": count}


# ---------------------------------------------------------------- recommendations

@router.get("/profiles/{profile_id}/recommendations")
def list_recommendations(profile_id: int, user: User | None = Depends(get_optional_user), db: Session = Depends(get_db)):
    profile = _profile_or_404(db, profile_id, user)
    is_owner = bool(user and user.id == profile.user_id)
    statement = select(Recommendation).where(Recommendation.recipient_id == profile.user_id).order_by(Recommendation.created_at.desc()).limit(50)
    rows = db.scalars(statement).all()
    names = display_names(db, [r.author_id for r in rows])
    out = []
    for r in rows:
        if r.status != "approved" and not is_owner and not (user and user.id == r.author_id):
            continue
        author = names.get(r.author_id)
        out.append({"id": r.id, "relationship": r.relationship_note, "body": r.body, "status": r.status, "created_at": r.created_at,
                    "author": {"user_id": r.author_id, "profile_id": author.id if author else None, "display_name": author.display_name if author else "Crosslore member", "headline": author.headline if author else ""}})
    return out


@router.post("/profiles/{profile_id}/recommendations", status_code=201)
def write_recommendation(profile_id: int, payload: dict = Body(...), user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    profile = _profile_or_404(db, profile_id, user)
    if profile.user_id == user.id:
        raise HTTPException(400, "You can't recommend yourself.")
    if profile.user_id not in connected_ids(db, user.id):
        raise HTTPException(403, "Connect with this person before writing a recommendation.")
    body = str(payload.get("body", "")).strip()
    if len(body) < 20 or len(body) > 1500:
        raise HTTPException(422, "Write 20 to 1500 characters about working with them.")
    ratelimit.check(f"recommend:{user.id}", 10, 3600)
    relationship = str(payload.get("relationship", "")).strip()[:80]
    row = db.scalar(select(Recommendation).where(Recommendation.author_id == user.id, Recommendation.recipient_id == profile.user_id))
    if row:
        row.body, row.relationship_note, row.status = body, relationship, "pending"
    else:
        row = Recommendation(author_id=user.id, recipient_id=profile.user_id, body=body, relationship_note=relationship)
        db.add(row)
    db.add(Notification(user_id=profile.user_id, kind="recommendation", message=f"{_name(db, user.id)} wrote you a recommendation. Review it to show it on your profile."))
    db.commit()
    db.refresh(row)
    return {"id": row.id, "status": row.status}


@router.patch("/recommendations/{recommendation_id}")
def review_recommendation(recommendation_id: int, payload: dict = Body(...), user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    row = db.get(Recommendation, recommendation_id)
    if not row or row.recipient_id != user.id:
        raise HTTPException(404, "Recommendation not found")
    status = str(payload.get("status", "")).lower()
    if status not in {"approved", "hidden"}:
        raise HTTPException(422, "Choose approved or hidden")
    row.status = status
    db.commit()
    return {"id": row.id, "status": row.status}


@router.delete("/recommendations/{recommendation_id}")
def delete_recommendation(recommendation_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    row = db.get(Recommendation, recommendation_id)
    if not row or user.id not in (row.author_id, row.recipient_id):
        raise HTTPException(404, "Recommendation not found")
    if row.object_key:
        try: delete_object(row.object_key)
        except Exception: pass
    db.delete(row)
    db.commit()
    return {"status": "deleted"}


# ---------------------------------------------------------------- profile views and network facts

@router.post("/profiles/{profile_id}/view")
def record_view(profile_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    profile = _profile_or_404(db, profile_id, user)
    if profile.user_id == user.id or _settings(db, user.id).private_mode:
        db.commit()
        return {"status": "skipped"}
    since = datetime.now(timezone.utc) - timedelta(hours=24)
    if not db.scalar(select(ProfileView.id).where(ProfileView.profile_user_id == profile.user_id, ProfileView.viewer_id == user.id, ProfileView.created_at >= since).limit(1)):
        db.add(ProfileView(profile_user_id=profile.user_id, viewer_id=user.id))
    db.commit()
    return {"status": "ok"}


@router.get("/profiles/me/views")
def my_views(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    since = datetime.now(timezone.utc) - timedelta(days=30)
    rows = db.scalars(select(ProfileView).where(ProfileView.profile_user_id == user.id, ProfileView.created_at >= since).order_by(ProfileView.created_at.desc()).limit(200)).all()
    total = len({r.viewer_id for r in rows})
    private = _settings(db, user.id).private_mode
    db.commit()
    if private:
        return {"private_mode": True, "total_30d": total, "recent": []}
    names = display_names(db, [r.viewer_id for r in rows])
    seen, recent = set(), []
    for r in rows:
        if r.viewer_id in seen or r.viewer_id not in names:
            continue
        seen.add(r.viewer_id)
        p = names[r.viewer_id]
        recent.append({"user_id": r.viewer_id, "profile_id": p.id, "display_name": p.display_name, "headline": p.headline, "viewed_at": r.created_at})
        if len(recent) >= 10:
            break
    shown = plans.limit(db, user.id, "viewers_shown")
    return {"private_mode": False, "total_30d": total, "recent": recent[:shown], "hidden": max(0, len(recent) - shown)}


@router.get("/profiles/{profile_id}/network")
def profile_network(profile_id: int, user: User | None = Depends(get_optional_user), db: Session = Depends(get_db)):
    profile = _profile_or_404(db, profile_id, user)
    theirs = connected_ids(db, profile.user_id)
    mutual_ids: list[int] = []
    if user and user.id != profile.user_id:
        mutual_ids = sorted(theirs & connected_ids(db, user.id))
    names = display_names(db, mutual_ids[:3])
    return {"connections": len(theirs), "mutual": len(mutual_ids), "mutual_people": [names[i].display_name for i in mutual_ids[:3] if i in names]}


@router.get("/network/suggestions")
def suggestions(limit: int = Query(default=12, ge=1, le=30), user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """People you may know: friends of friends first, then shared interests and industries."""
    mine = connected_ids(db, user.id)
    involved = db.scalars(select(ConnectionRequest).where(or_(ConnectionRequest.sender_id == user.id, ConnectionRequest.receiver_id == user.id))).all()
    excluded = {user.id} | blocked_ids(db, user.id) | {r.receiver_id if r.sender_id == user.id else r.sender_id for r in involved}
    mutual: Counter = Counter()
    if mine:
        edges = db.scalars(select(ConnectionRequest).where(ConnectionRequest.status == "accepted", or_(ConnectionRequest.sender_id.in_(mine), ConnectionRequest.receiver_id.in_(mine)))).all()
        for e in edges:
            for a, b in ((e.sender_id, e.receiver_id), (e.receiver_id, e.sender_id)):
                if a in mine and b not in excluded:
                    mutual[b] += 1
    me = db.scalar(select(Profile).where(Profile.user_id == user.id))
    my_interests = {x.lower() for x in json.loads(me.interests or "[]")} if me else set()
    my_industries = {x.strip().lower() for x in (me.industry or "").split(",") if x.strip()} if me else set()
    hidden_from_anon = set()
    candidates = db.scalars(select(Profile).where(Profile.user_id.not_in(excluded)).order_by(Profile.updated_at.desc()).limit(400)).all()
    ranked = []
    for p in candidates:
        shared = my_interests & {x.lower() for x in json.loads(p.interests or "[]")}
        same_industry = my_industries & {x.strip().lower() for x in (p.industry or "").split(",") if x.strip()}
        n = mutual.get(p.user_id, 0)
        score = n * 5 + len(shared) * 2 + len(same_industry)
        if score == 0 and (not p.headline and not p.about):
            continue  # an empty profile gives the viewer nothing to go on
        if n:
            why = f"{n} mutual connection" + ("s" if n != 1 else "")
        elif shared:
            why = "Shared interests: " + ", ".join(sorted(shared)[:3])
        elif same_industry:
            why = "Also works in " + sorted(same_industry)[0]
        else:
            why = "New on Crosslore"
        ranked.append((score, p, why, n))
    ranked.sort(key=lambda x: (x[0], x[1].updated_at or x[1].created_at), reverse=True)
    top = ranked[:limit]
    extras = extras_for(db, [p.user_id for _, p, _, _ in top])
    return [{"user_id": p.user_id, "profile_id": p.id, "display_name": p.display_name, "headline": p.headline, "role": p.role, "industry": p.industry,
             "reason": why, "mutual": n, "verified": extras[p.user_id]["verified"], "member_type": extras[p.user_id]["member_type"]} for _, p, why, n in top]


# ---------------------------------------------------------------- inbox and notifications

@router.get("/inbox/conversations")
def conversations(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = db.scalars(select(Message).where(or_(Message.sender_id == user.id, Message.receiver_id == user.id)).order_by(Message.created_at.desc()).limit(3000)).all()
    hidden = blocked_ids(db, user.id)
    threads: dict[int, dict] = {}
    for m in rows:
        other = m.receiver_id if m.sender_id == user.id else m.sender_id
        if other in hidden:
            continue
        t = threads.setdefault(other, {"user_id": other, "last_message": m.body[:140], "last_at": m.created_at, "unread": 0, "i_sent_last": m.sender_id == user.id})
        if m.receiver_id == user.id and not m.is_read:
            t["unread"] += 1
    names = display_names(db, list(threads))
    out = []
    for other, t in threads.items():
        p = names.get(other)
        out.append({**t, "profile_id": p.id if p else None, "display_name": p.display_name if p else "Crosslore member", "headline": p.headline if p else ""})
    out.sort(key=lambda x: x["last_at"], reverse=True)
    return out


@router.websocket("/inbox/ws")
async def inbox_websocket(websocket: WebSocket, token: str = Query(...)):
    """Authenticated inbox updates; database checks are scoped to this socket."""
    await websocket.accept()
    try:
        payload = jwt.decode(token, settings.jwt_secret, algorithms=[settings.jwt_algorithm])
        user_id = int(payload.get("sub", ""))
        session_id = payload.get("jti")
        if not session_id:
            await websocket.close(code=4401)
            return
        previous = None
        while True:
            with SessionLocal() as db:
                account = db.get(User, user_id)
                session = db.get(SecuritySession, session_id)
                if not account or not account.is_active or not session or session.user_id != user_id or session.revoked_at is not None:
                    await websocket.close(code=4401)
                    return
                session.last_seen_at = datetime.now(timezone.utc)
                db.commit()
                counts = {
                    "messages": db.scalar(select(func.count()).select_from(Message).where(Message.receiver_id == user_id, Message.is_read.is_(False))) or 0,
                    "notifications": db.scalar(select(func.count()).select_from(Notification).where(Notification.user_id == user_id, Notification.is_read.is_(False))) or 0,
                    "requests": db.scalar(select(func.count()).select_from(ConnectionRequest).where(ConnectionRequest.receiver_id == user_id, ConnectionRequest.status == "pending")) or 0,
                }
                latest = db.scalar(select(func.max(Notification.id)).where(Notification.user_id == user_id)) or 0
            state = {**counts, "latest_notification_id": latest}
            if state != previous:
                await websocket.send_json(state)
                previous = state
            await asyncio.sleep(15)
    except WebSocketDisconnect:
        return
    except Exception:
        try:
            await websocket.close(code=4401)
        except Exception:
            pass


@router.get("/inbox/unread")
def unread_counts(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return {
        "messages": db.scalar(select(func.count()).select_from(Message).where(Message.receiver_id == user.id, Message.is_read.is_(False))) or 0,
        "notifications": db.scalar(select(func.count()).select_from(Notification).where(Notification.user_id == user.id, Notification.is_read.is_(False))) or 0,
        "requests": db.scalar(select(func.count()).select_from(ConnectionRequest).where(ConnectionRequest.receiver_id == user.id, ConnectionRequest.status == "pending")) or 0,
    }


@router.get("/notifications")
def list_notifications(limit: int = Query(default=50, ge=1, le=100), user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = db.scalars(
        select(Notification)
        .where(Notification.user_id == user.id)
        .order_by(Notification.created_at.desc(), Notification.id.desc())
        .limit(limit)
    ).all()
    return [{"id": n.id, "kind": n.kind, "message": n.message, "is_read": n.is_read, "created_at": n.created_at} for n in rows]


@router.patch("/notifications/{notification_id}/read")
def mark_notification_read(notification_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    row = db.get(Notification, notification_id)
    if not row or row.user_id != user.id:
        raise HTTPException(404, "Notification not found")
    if not row.is_read:
        row.is_read = True
        db.commit()
    return {"id": row.id, "is_read": row.is_read}


@router.post("/notifications/read-all")
def read_all(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    db.query(Notification).filter(Notification.user_id == user.id, Notification.is_read.is_(False)).update({Notification.is_read: True}, synchronize_session=False)
    db.commit()
    return {"status": "ok"}


# ---------------------------------------------------------------- posts: edit and delete

@router.patch("/posts/{post_id}")
def edit_post(post_id: int, payload: dict = Body(...), user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    post = db.get(Post, post_id)
    if not post or post.author_id != user.id:
        raise HTTPException(404, "Post not found")
    body = str(payload.get("body", post.body)).strip()
    if not body or len(body) > 4000:
        raise HTTPException(422, "Post must contain 1–4000 characters")
    post.body = body
    if "topic" in payload:
        post.topic = str(payload["topic"])[:100]
    db.commit()
    return {"id": post.id, "body": post.body, "topic": post.topic}


@router.delete("/posts/{post_id}")
def delete_post(post_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    post = db.get(Post, post_id)
    if not post or post.author_id != user.id:
        raise HTTPException(404, "Post not found")
    db.delete(post)  # reactions, comments and saves cascade in the database
    db.commit()
    return {"status": "deleted"}


@router.delete("/posts/comments/{comment_id}")
def delete_comment(comment_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    comment = db.get(PostComment, comment_id)
    post = db.get(Post, comment.post_id) if comment else None
    if not comment or not post or user.id not in (comment.author_id, post.author_id):
        raise HTTPException(404, "Comment not found")
    db.delete(comment)
    db.commit()
    return {"status": "deleted"}


# ---------------------------------------------------------------- jobs and opportunities

def _opp_item(item: Opportunity, row: SavedOpportunity | None) -> dict:
    return {"id": item.id, "title": item.title, "category": item.category, "opportunity_type": item.opportunity_type, "organizer": item.organizer,
            "description": item.description, "eligibility": item.eligibility, "location": item.location, "deadline": item.deadline,
            "apply_url": item.apply_url, "is_verified": item.is_verified, "created_at": item.created_at,
            "saved": bool(row and row.saved), "applied": bool(row and row.applied)}


def _toggle_opp(db: Session, user: User, opportunity_id: int, field: str) -> dict:
    item = db.get(Opportunity, opportunity_id)
    if not item:
        raise HTTPException(404, "Opportunity not found")
    row = db.scalar(select(SavedOpportunity).where(SavedOpportunity.user_id == user.id, SavedOpportunity.opportunity_id == opportunity_id))
    if not row:
        row = SavedOpportunity(user_id=user.id, opportunity_id=opportunity_id, saved=False, applied=False)
        db.add(row)
    setattr(row, field, not getattr(row, field))
    if not row.saved and not row.applied:
        db.delete(row)
        row = None
    db.commit()
    return _opp_item(item, row)


@router.post("/opportunities/{opportunity_id}/save")
def save_opportunity(opportunity_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return _toggle_opp(db, user, opportunity_id, "saved")


@router.post("/opportunities/{opportunity_id}/applied")
def mark_applied(opportunity_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return _toggle_opp(db, user, opportunity_id, "applied")


@router.get("/opportunities/mine")
def my_opportunities(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = db.scalars(select(SavedOpportunity).where(SavedOpportunity.user_id == user.id).order_by(SavedOpportunity.id.desc())).all()
    items = {o.id: o for o in db.scalars(select(Opportunity).where(Opportunity.id.in_([r.opportunity_id for r in rows]))).all()} if rows else {}
    return [_opp_item(items[r.opportunity_id], r) for r in rows if r.opportunity_id in items]


@router.delete("/opportunities/{opportunity_id}")
def delete_opportunity(opportunity_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    item = db.get(Opportunity, opportunity_id)
    if not item or item.organizer_id != user.id:
        raise HTTPException(404, "Opportunity not found")
    db.delete(item)
    db.commit()
    return {"status": "deleted"}


# ---------------------------------------------------------------- search

@router.get("/search")
def search(request: Request, q: str = Query(..., min_length=2, max_length=100), user: User | None = Depends(get_optional_user), db: Session = Depends(get_db)):
    ratelimit.check("search:" + ratelimit.client_ip(request), 90, 60)
    term = _like(q)
    hidden = blocked_ids(db, user.id) if user else set()
    if not user:
        hidden |= members_only_ids(db)
    people = db.scalars(select(Profile).where(Profile.user_id.not_in(hidden) if hidden else True, or_(
        Profile.display_name.ilike(term, escape="\\"), Profile.headline.ilike(term, escape="\\"), Profile.role.ilike(term, escape="\\"),
        Profile.industry.ilike(term, escape="\\"), Profile.skills.ilike(term, escape="\\"))).limit(6)).all()
    posts = db.scalars(select(Post).where(Post.body.ilike(term, escape="\\"), Post.author_id.not_in(hidden) if hidden else True).order_by(Post.created_at.desc()).limit(6)).all()
    authors = display_names(db, [p.author_id for p in posts])
    groups = db.scalars(select(Group).where(or_(Group.name.ilike(term, escape="\\"), Group.description.ilike(term, escape="\\"))).limit(5)).all()
    opps = db.scalars(select(Opportunity).where(or_(Opportunity.title.ilike(term, escape="\\"), Opportunity.organizer.ilike(term, escape="\\"), Opportunity.description.ilike(term, escape="\\"))).limit(5)).all()
    projects = db.scalars(select(Project).where(or_(Project.title.ilike(term, escape="\\"), Project.description.ilike(term, escape="\\"))).limit(5)).all()
    return {
        "people": [{"user_id": p.user_id, "profile_id": p.id, "display_name": p.display_name, "headline": p.headline, "role": p.role, "industry": p.industry} for p in people],
        "posts": [{"id": p.id, "body": p.body[:200], "author": authors[p.author_id].display_name if p.author_id in authors else "Crosslore member", "created_at": p.created_at} for p in posts],
        "groups": [{"id": g.id, "name": g.name, "description": g.description[:140], "category": g.category} for g in groups],
        "opportunities": [{"id": o.id, "title": o.title, "organizer": o.organizer, "opportunity_type": o.opportunity_type, "apply_url": o.apply_url} for o in opps],
        "projects": [{"id": p.id, "title": p.title, "description": p.description[:140], "status": p.status} for p in projects],
    }


# ---------------------------------------------------------------- account settings, export, deletion

def _settings_payload(row: UserSettings) -> dict:
    return {"profile_visibility": row.profile_visibility, "private_mode": row.private_mode, "email_notifications": row.email_notifications,
            "open_to": json.loads(row.open_to or "[]"), "open_note": row.open_note or "", "open_to_choices": OPEN_TO_CHOICES}


@router.get("/account/settings")
def get_settings(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    row = _settings(db, user.id)
    db.commit()
    return _settings_payload(row)


@router.put("/account/settings")
def update_settings(payload: dict = Body(...), user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    row = _settings(db, user.id)
    if "profile_visibility" in payload:
        value = str(payload["profile_visibility"]).lower()
        if value not in {"public", "members"}:
            raise HTTPException(422, "Visibility must be public or members")
        row.profile_visibility = value
    for key in ("private_mode", "email_notifications"):
        if key in payload:
            if not isinstance(payload[key], bool):
                raise HTTPException(422, f"{key} must be true or false")
            setattr(row, key, payload[key])
    if "open_to" in payload:
        chosen = payload["open_to"]
        if not isinstance(chosen, list) or any(c not in OPEN_TO_CHOICES for c in chosen):
            raise HTTPException(422, "Choose from the listed options")
        row.open_to = json.dumps(list(dict.fromkeys(chosen)))
    if "open_note" in payload:
        row.open_note = str(payload["open_note"]).strip()[:160]
    db.commit()
    return _settings_payload(row)


@router.post("/account/password")
def change_password(request: Request, payload: dict = Body(...), user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    ratelimit.check(f"chgpw:{user.id}", 8, 3600)
    if not verify_password(str(payload.get("current_password", "")), user.password_hash):
        raise HTTPException(403, "Your current password is incorrect.")
    new = str(payload.get("new_password", ""))
    if len(new) < 8 or len(new) > 128:
        raise HTTPException(422, "Use 8 to 128 characters for your new password.")
    user.password_hash = hash_password(new)
    db.commit()
    return {"status": "password_updated"}


@router.get("/account/export")
def export_data(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    ratelimit.check(f"export:{user.id}", 5, 3600)
    profile = db.scalar(select(Profile).where(Profile.user_id == user.id))
    showcase = db.scalar(select(ProfileShowcase).where(ProfileShowcase.user_id == user.id))
    meta = db.scalar(select(ProfileMeta).where(ProfileMeta.user_id == user.id))
    data = {
        "exported_at": datetime.now(timezone.utc),
        "account": {"email": user.email, "created_at": user.created_at},
        "profile": {c.name: getattr(profile, c.name) for c in Profile.__table__.columns} if profile else None,
        "showcase": {c.name: getattr(showcase, c.name) for c in ProfileShowcase.__table__.columns} if showcase else None,
        "profile_details": serialize_extra(db.scalar(select(ProfileExtra).where(ProfileExtra.user_id == user.id))),
        "member_settings": {c.name: getattr(meta, c.name) for c in ProfileMeta.__table__.columns} if meta else None,
        "privacy_settings": _settings_payload(_settings(db, user.id)),
        "posts": [{"id": p.id, "body": p.body, "topic": p.topic, "created_at": p.created_at} for p in db.scalars(select(Post).where(Post.author_id == user.id)).all()],
        "comments": [{"post_id": c.post_id, "body": c.body, "created_at": c.created_at} for c in db.scalars(select(PostComment).where(PostComment.author_id == user.id)).all()],
        "connections": [{"with_user_id": r.receiver_id if r.sender_id == user.id else r.sender_id, "status": r.status, "message": r.message, "created_at": r.created_at}
                        for r in db.scalars(select(ConnectionRequest).where(or_(ConnectionRequest.sender_id == user.id, ConnectionRequest.receiver_id == user.id))).all()],
        "messages": [{"from": m.sender_id, "to": m.receiver_id, "body": m.body, "created_at": m.created_at} for m in db.scalars(select(Message).where(or_(Message.sender_id == user.id, Message.receiver_id == user.id)).order_by(Message.created_at)).all()],
        "endorsements_received": [{"skill": e.skill, "from_user_id": e.endorser_id} for e in db.scalars(select(Endorsement).where(Endorsement.profile_user_id == user.id)).all()],
        "recommendations_written": [{"to_user_id": r.recipient_id, "body": r.body, "status": r.status} for r in db.scalars(select(Recommendation).where(Recommendation.author_id == user.id)).all()],
        "recommendations_received": [{"from_user_id": r.author_id, "body": r.body, "status": r.status} for r in db.scalars(select(Recommendation).where(Recommendation.recipient_id == user.id)).all()],
        "reputation": [{"points": e.points, "reason": e.reason, "created_at": e.created_at} for e in db.scalars(select(ReputationEvent).where(ReputationEvent.user_id == user.id)).all()],
        "saved_posts": [s.post_id for s in db.scalars(select(SavedPost).where(SavedPost.user_id == user.id)).all()],
        "saved_opportunities": [{"opportunity_id": s.opportunity_id, "saved": s.saved, "applied": s.applied} for s in db.scalars(select(SavedOpportunity).where(SavedOpportunity.user_id == user.id)).all()],
        "groups": [g.group_id for g in db.scalars(select(GroupMember).where(GroupMember.user_id == user.id)).all()],
        "blocked_users": [b.blocked_id for b in db.scalars(select(Block).where(Block.blocker_id == user.id)).all()],
    }
    db.commit()
    return JSONResponse(jsonable_encoder(data), headers={"Content-Disposition": 'attachment; filename="crosslore-my-data.json"'})


@router.post("/account/delete")
def delete_account(payload: dict = Body(...), user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    ratelimit.check(f"delete:{user.id}", 5, 3600)
    if str(payload.get("confirm", "")) != "DELETE":
        raise HTTPException(422, "Type DELETE to confirm.")
    if not verify_password(str(payload.get("password", "")), user.password_hash):
        raise HTTPException(403, "Your password is incorrect.")
    db.delete(user)  # every table that references a user cascades, so nothing personal is left behind
    db.commit()
    return {"status": "deleted"}

# ---------------------------------------------------------------- post media

POST_MEDIA_LIMITS = {"image/jpeg": 8_000_000, "image/png": 8_000_000, "image/webp": 8_000_000, "video/mp4": 20_000_000, "video/webm": 20_000_000, "video/quicktime": 20_000_000}

def _post_media_type(data: bytes) -> str | None:
    if data.startswith(b"\xff\xd8\xff"): return "image/jpeg"
    if data.startswith(b"\x89PNG\r\n\x1a\n"): return "image/png"
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP": return "image/webp"
    if len(data) > 12 and data[4:8] == b"ftyp":
        return "video/quicktime" if data[8:12] == b"qt  " else "video/mp4"
    if data.startswith(b"\x1a\x45\xdf\xa3"): return "video/webm"
    return None

@router.post("/posts/{post_id}/media", status_code=201)
def upload_post_media(post_id: int, payload: dict = Body(...), user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    post = db.get(Post, post_id)
    if not post or post.author_id != user.id:
        raise HTTPException(404, "Post not found")
    ratelimit.check(f"post-media:{user.id}", 30, 3600)
    count = db.scalar(select(func.count()).select_from(PostMedia).where(PostMedia.post_id == post_id)) or 0
    if count >= 4:
        raise HTTPException(413, "A post can contain up to four photos or videos.")
    raw = str(payload.get("data_url", ""))
    if len(raw) > 27_000_000:
        raise HTTPException(413, "This file is too large. Choose a smaller file.")
    match = re.fullmatch(r"data:(image/(?:jpeg|png|webp)|video/(?:mp4|webm|quicktime));base64,([A-Za-z0-9+/=]+)", raw)
    if not match:
        raise HTTPException(422, "Choose a JPEG, PNG, WebP, MP4, WebM or MOV file.")
    try:
        data = base64.b64decode(match.group(2), validate=True)
    except binascii.Error:
        raise HTTPException(422, "The selected file could not be read.")
    content_type = _post_media_type(data)
    if not content_type or content_type not in POST_MEDIA_LIMITS or len(data) > POST_MEDIA_LIMITS.get(content_type, 0):
        raise HTTPException(413, "Unsupported file or size limit exceeded. Photos: 8 MB; videos: 20 MB.")
    object_key = None
    try:
        object_key = upload_object(f"posts/{post_id}/{uuid.uuid4().hex}", io.BytesIO(data), content_type)
    except StorageNotConfigured:
        pass
    row = PostMedia(post_id=post_id, content_type=content_type, filename=str(payload.get("filename", ""))[:180], alt_text=str(payload.get("alt_text", ""))[:300], data=(b"" if object_key else data), object_key=object_key)
    db.add(row)
    db.commit()
    db.refresh(row)
    return {"id": row.id, "kind": "video" if content_type.startswith("video/") else "image", "url": f"/api/v1/posts/{post_id}/media/{row.id}", "content_type": content_type, "alt_text": row.alt_text}

@router.get("/posts/{post_id}/media")
def list_post_media(post_id: int, db: Session = Depends(get_db)):
    if not db.get(Post, post_id):
        raise HTTPException(404, "Post not found")
    rows = db.scalars(select(PostMedia).where(PostMedia.post_id == post_id).order_by(PostMedia.id.asc())).all()
    return [{"id": row.id, "kind": "video" if row.content_type.startswith("video/") else "image", "url": f"/api/v1/posts/{post_id}/media/{row.id}", "content_type": row.content_type, "alt_text": row.alt_text} for row in rows]

@router.get("/posts/{post_id}/media/{media_id}")
def get_post_media(post_id: int, media_id: int, db: Session = Depends(get_db)):
    row = db.get(PostMedia, media_id)
    if not row or row.post_id != post_id:
        raise HTTPException(404, "Media not found")
    if row.object_key:
        return RedirectResponse(create_download_url(row.object_key, 300), status_code=307)
    return Response(content=row.data, media_type=row.content_type, headers={"Cache-Control": "public, max-age=86400", "X-Content-Type-Options": "nosniff", "Content-Disposition": "inline"})

@router.delete("/posts/{post_id}/media/{media_id}")
def delete_post_media(post_id: int, media_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    post, row = db.get(Post, post_id), db.get(PostMedia, media_id)
    if not post or post.author_id != user.id or not row or row.post_id != post_id:
        raise HTTPException(404, "Media not found")
    db.delete(row)
    db.commit()
    return {"status": "deleted"}
