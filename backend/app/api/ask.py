"""Ask the network a question, or offer help. (Skill swaps live in the Engage workspace.)"""
import json
from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.orm import Session
from app.api.deps import get_current_user, get_optional_user
from app.core import ratelimit
from app.db import get_db
from app.models import AskPost, AskReply, Notification, Profile, User
from app.services.visibility import blocked_ids

router = APIRouter(prefix="/ask", tags=["ask the network"])


class PostIn(BaseModel):
    kind: str = Field(pattern="^(ask|offer)$")
    title: str = Field(min_length=6, max_length=160)
    body: str = Field(default="", max_length=2000)
    tags: list[str] = Field(default_factory=list, max_length=8)


class ReplyIn(BaseModel):
    body: str = Field(min_length=5, max_length=1500)


def _list(raw) -> list[str]:
    try:
        v = json.loads(raw or "[]")
        return [str(x) for x in v] if isinstance(v, list) else []
    except (TypeError, ValueError):
        return []


def _clean(items: list[str]) -> list[str]:
    return list(dict.fromkeys(x.strip()[:40] for x in items if x.strip()))[:8]


def _card(db: Session, p: AskPost, viewer: User | None) -> dict:
    prof = db.scalar(select(Profile).where(Profile.user_id == p.user_id))
    my_skills = {s.lower() for s in _list(viewer.profile.skills)} if viewer and viewer.profile else set()
    tags = _list(p.tags)
    can_help = [t for t in tags if t.lower() in my_skills] if p.kind == "ask" else []
    return {"id": p.id, "kind": p.kind, "title": p.title, "body": p.body, "tags": tags, "status": p.status, "created_at": p.created_at,
            "author": {"user_id": p.user_id, "profile_id": prof.id if prof else None, "name": prof.display_name if prof else "Member", "headline": prof.headline if prof else ""},
            "is_mine": bool(viewer and viewer.id == p.user_id), "replies": int(db.scalar(select(func.count(AskReply.id)).where(AskReply.post_id == p.id)) or 0), "you_can_help": can_help[:3]}


@router.get("")
def feed(kind: str = Query(default="", max_length=8), q: str = Query(default="", max_length=80), viewer: User | None = Depends(get_optional_user), db: Session = Depends(get_db)):
    stmt = select(AskPost).where(AskPost.status == "open").order_by(AskPost.created_at.desc()).limit(150)
    if kind in {"ask", "offer"}:
        stmt = stmt.where(AskPost.kind == kind)
    hidden = blocked_ids(db, viewer.id) if viewer else set()
    out = []
    for p in db.scalars(stmt).all():
        if p.user_id in hidden or (q and q.lower() not in f"{p.title} {p.body} {p.tags}".lower()):
            continue
        out.append(_card(db, p, viewer))
    out.sort(key=lambda c: -len(c["you_can_help"]))
    return out


@router.post("", status_code=201)
def create(payload: PostIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    ratelimit.check(f"ask-post:{user.id}", 10, 86400)
    p = AskPost(user_id=user.id, kind=payload.kind, title=payload.title.strip(), body=payload.body.strip(), tags=json.dumps(_clean(payload.tags)))
    db.add(p)
    db.commit()
    db.refresh(p)
    return _card(db, p, user)


@router.get("/mine")
def mine(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return [_card(db, p, user) for p in db.scalars(select(AskPost).where(AskPost.user_id == user.id).order_by(AskPost.created_at.desc())).all()]


@router.get("/{post_id}/replies")
def replies(post_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    p = db.get(AskPost, post_id)
    if not p or p.user_id in blocked_ids(db, user.id):
        raise HTTPException(404, "Post not found.")
    out = []
    for r in db.scalars(select(AskReply).where(AskReply.post_id == post_id).order_by(AskReply.id.asc())).all():
        prof = db.scalar(select(Profile).where(Profile.user_id == r.user_id))
        out.append({"id": r.id, "body": r.body, "created_at": r.created_at, "user_id": r.user_id, "profile_id": prof.id if prof else None, "name": prof.display_name if prof else "Member", "mine": r.user_id == user.id})
    return out


@router.post("/{post_id}/replies", status_code=201)
def reply(post_id: int, payload: ReplyIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    p = db.get(AskPost, post_id)
    if not p or p.user_id in blocked_ids(db, user.id):
        raise HTTPException(404, "Post not found.")
    if p.status != "open":
        raise HTTPException(409, "This post is closed.")
    ratelimit.check(f"ask-reply:{user.id}", 60, 86400)
    db.add(AskReply(post_id=post_id, user_id=user.id, body=payload.body.strip()))
    if p.user_id != user.id:
        me = db.scalar(select(Profile).where(Profile.user_id == user.id))
        db.add(Notification(user_id=p.user_id, kind="ask_reply", message=f"{me.display_name if me else 'Someone'} replied to: {p.title[:80]}"))
    db.commit()
    return {"ok": True}


@router.patch("/{post_id}")
def set_status(post_id: int, status: str = Query(pattern="^(open|closed)$"), user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    p = db.get(AskPost, post_id)
    if not p or p.user_id != user.id:
        raise HTTPException(404, "Post not found.")
    p.status = status
    db.commit()
    return {"id": p.id, "status": p.status}
