"""Hire-a-pro board: one-off, often local jobs for creators, tradespeople, tutors and other professionals."""
import json
import re
from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.orm import Session
from app.api.deps import get_current_user, get_optional_user
from app.core import ratelimit
from app.db import get_db
from app.models import GigRequest, GigResponse, Notification, Profile, User
from app.services.visibility import blocked_ids

from app.services.textsearch import text_match
router = APIRouter(prefix="/gigs", tags=["hire a pro"])
CATEGORIES = ["Design & Creative", "Music & Performing Arts", "Photography & Video", "Events & Hospitality", "Home & Trades", "Business & Admin",
              "Tech & Digital", "Teaching & Coaching", "Health & Wellness", "Writing & Translation", "Other"]


class GigInput(BaseModel):
    title: str = Field(min_length=4, max_length=160)
    description: str = Field(min_length=20, max_length=3000)
    category: str = Field(default="Other", max_length=80)
    location: str = Field(default="", max_length=120)
    mode: str = Field(default="either", pattern="^(on_site|remote|either)$")
    budget: str = Field(default="", max_length=80)
    when_needed: str = Field(default="", max_length=80)


class RespondInput(BaseModel):
    message: str = Field(min_length=10, max_length=1500)
    quote: str = Field(default="", max_length=80)


def _profile(db: Session, user_id: int):
    return db.scalar(select(Profile).where(Profile.user_id == user_id))


def _skills(profile) -> list[str]:
    try:
        return [str(x) for x in json.loads(profile.skills or "[]")] if profile else []
    except ValueError:
        return []


def _card(db: Session, g: GigRequest, viewer: User | None, owner_view: bool = False) -> dict:
    poster = _profile(db, g.poster_id)
    responses = int(db.scalar(select(func.count(GigResponse.id)).where(GigResponse.gig_id == g.id)) or 0)
    mine = db.scalar(select(GigResponse).where(GigResponse.gig_id == g.id, GigResponse.pro_id == viewer.id)) if viewer else None
    text = f"{g.title} {g.description} {g.category}".lower()
    matched = [s for s in _skills(_profile(db, viewer.id) if viewer else None) if len(s) > 2 and re.search(r"(?<!\w)" + re.escape(s.lower()) + r"(?!\w)", text)]
    return {"id": g.id, "title": g.title, "description": g.description, "category": g.category, "location": g.location, "mode": g.mode,
            "budget": g.budget, "when_needed": g.when_needed, "status": g.status, "created_at": g.created_at,
            "poster": {"user_id": g.poster_id, "name": poster.display_name if poster else "Crosslore member", "headline": poster.headline if poster else "", "profile_id": poster.id if poster else None},
            "is_mine": bool(viewer and viewer.id == g.poster_id), "responses": responses,
            "my_response": {"status": mine.status, "quote": mine.quote} if mine else None, "matches_you": matched[:4]}


@router.get("/categories")
def categories():
    return CATEGORIES


@router.get("")
def list_gigs(q: str = Query(default="", max_length=100), category: str = Query(default="", max_length=80), mode: str = Query(default="", max_length=12),
              location: str = Query(default="", max_length=120), user: User | None = Depends(get_optional_user), db: Session = Depends(get_db)):
    stmt = select(GigRequest).where(GigRequest.status == "open").order_by(GigRequest.created_at.desc()).limit(200)
    if category and category != "All":
        stmt = stmt.where(GigRequest.category == category)
    if mode in {"on_site", "remote"}:
        stmt = stmt.where(GigRequest.mode.in_([mode, "either"]))
    rows = db.scalars(stmt).all()
    hidden = blocked_ids(db, user.id) if user else set()
    needle, place = q.strip().lower(), location.strip().lower()
    out = []
    for g in rows:
        if g.poster_id in hidden:
            continue
        if needle and not text_match(needle, f"{g.title} {g.description} {g.category} {g.location}"):
            continue
        if place and place not in g.location.lower():
            continue
        out.append(_card(db, g, user))
    out.sort(key=lambda c: -len(c["matches_you"]))  # stable: newest first within equal matches
    return out


@router.post("", status_code=201)
def create_gig(payload: GigInput, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    ratelimit.check(f"gig-post:{user.id}", 10, 86400)
    category = payload.category if payload.category in CATEGORIES else "Other"
    row = GigRequest(poster_id=user.id, title=payload.title.strip(), description=payload.description.strip(), category=category,
                     location=payload.location.strip(), mode=payload.mode, budget=payload.budget.strip(), when_needed=payload.when_needed.strip())
    db.add(row)
    db.commit()
    db.refresh(row)
    return _card(db, row, user)


@router.get("/mine")
def my_gigs(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = db.scalars(select(GigRequest).where(GigRequest.poster_id == user.id).order_by(GigRequest.created_at.desc())).all()
    return [_card(db, g, user) for g in rows]


@router.get("/responded")
def my_responses(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = db.scalars(select(GigResponse).where(GigResponse.pro_id == user.id).order_by(GigResponse.created_at.desc())).all()
    out = []
    for r in rows:
        g = db.get(GigRequest, r.gig_id)
        if g:
            out.append({**_card(db, g, user), "response": {"id": r.id, "status": r.status, "quote": r.quote, "message": r.message}})
    return out


@router.get("/{gig_id}/responses")
def gig_responses(gig_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    g = db.get(GigRequest, gig_id)
    if not g or g.poster_id != user.id:
        raise HTTPException(404, "Job not found.")
    out = []
    for r in db.scalars(select(GigResponse).where(GigResponse.gig_id == gig_id).order_by(GigResponse.created_at.desc())).all():
        p = _profile(db, r.pro_id)
        out.append({"id": r.id, "status": r.status, "message": r.message, "quote": r.quote, "created_at": r.created_at,
                    "pro": {"user_id": r.pro_id, "profile_id": p.id if p else None, "name": p.display_name if p else "Crosslore member", "headline": p.headline if p else "", "skills": _skills(p)[:6]}})
    return out


@router.post("/{gig_id}/respond", status_code=201)
def respond(gig_id: int, payload: RespondInput, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    g = db.get(GigRequest, gig_id)
    if not g or g.poster_id in blocked_ids(db, user.id):
        raise HTTPException(404, "Job not found.")
    if g.poster_id == user.id:
        raise HTTPException(409, "You can't respond to your own job.")
    if g.status != "open":
        raise HTTPException(409, "This job is no longer open.")
    ratelimit.check(f"gig-respond:{user.id}", 30, 86400)
    if db.scalar(select(GigResponse.id).where(GigResponse.gig_id == gig_id, GigResponse.pro_id == user.id)):
        raise HTTPException(409, "You've already responded to this job.")
    db.add(GigResponse(gig_id=gig_id, pro_id=user.id, message=payload.message.strip(), quote=payload.quote.strip()))
    me = _profile(db, user.id)
    db.add(Notification(user_id=g.poster_id, kind="gig_response", message=f"{me.display_name if me else 'Someone'} responded to your job: {g.title[:80]}"))
    db.commit()
    return {"ok": True}


@router.patch("/{gig_id}")
def set_status(gig_id: int, status: str = Query(..., pattern="^(open|closed|filled)$"), user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    g = db.get(GigRequest, gig_id)
    if not g or g.poster_id != user.id:
        raise HTTPException(404, "Job not found.")
    g.status = status
    db.commit()
    return {"id": g.id, "status": g.status}


@router.patch("/{gig_id}/responses/{response_id}")
def review_response(gig_id: int, response_id: int, status: str = Query(..., pattern="^(shortlisted|hired|declined)$"),
                    user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    g = db.get(GigRequest, gig_id)
    r = db.get(GigResponse, response_id)
    if not g or g.poster_id != user.id or not r or r.gig_id != gig_id:
        raise HTTPException(404, "Response not found.")
    r.status = status
    if status != "declined":
        db.add(Notification(user_id=r.pro_id, kind="gig_update", message=f"You were {status} for: {g.title[:80]}"))
    if status == "hired":
        g.status = "filled"
    db.commit()
    return {"id": r.id, "status": r.status}
