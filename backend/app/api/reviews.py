"""Ratings after real work: a poster rates the pro they hired (and the pro rates the poster back),
and a mentee rates the mentor after an accepted or completed session. One review per item."""
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.orm import Session
from app.api.deps import get_current_user
from app.db import get_db
from app.models import GigRequest, GigResponse, MentorSession, Notification, Profile, Review, User
from app.services.visibility import blocked_ids

router = APIRouter(prefix="/reviews", tags=["reviews"])


def _name(db: Session, uid: int) -> str:
    p = db.scalar(select(Profile).where(Profile.user_id == uid))
    return p.display_name if p else "Member"


def _context(db: Session, kind: str, ref_id: int, me: User) -> tuple[int, str]:
    """Returns (subject_id, what) if `me` may review this item, else raises."""
    if kind == "gig":
        resp = db.get(GigResponse, ref_id)
        gig = db.get(GigRequest, resp.gig_id) if resp else None
        if not resp or not gig or resp.status != "hired":
            raise HTTPException(404, "Only hired jobs can be reviewed.")
        if me.id == gig.poster_id:
            return resp.pro_id, gig.title
        if me.id == resp.pro_id:
            return gig.poster_id, gig.title
        raise HTTPException(403, "You were not part of this job.")
    s = db.get(MentorSession, ref_id)
    if not s or s.status not in ("accepted", "completed"):
        raise HTTPException(404, "Only accepted sessions can be reviewed.")
    if me.id != s.requester_id:
        raise HTTPException(403, "Only the person who booked the session can review it.")
    return s.mentor_id, s.topic


class ReviewIn(BaseModel):
    kind: str = Field(pattern="^(gig|mentor)$")
    ref_id: int
    rating: int = Field(ge=1, le=5)
    body: str = Field(default="", max_length=800)


@router.post("", status_code=201)
def create(body: ReviewIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    subject, what = _context(db, body.kind, body.ref_id, user)
    if subject in blocked_ids(db, user.id):
        raise HTTPException(403, "You can't review this member.")
    if db.scalar(select(Review).where(Review.reviewer_id == user.id, Review.kind == body.kind, Review.ref_id == body.ref_id)):
        raise HTTPException(409, "You have already reviewed this.")
    db.add(Review(reviewer_id=user.id, subject_id=subject, kind=body.kind, ref_id=body.ref_id, rating=body.rating, body=body.body.strip()))
    db.add(Notification(user_id=subject, kind="review", message=f"{_name(db, user.id)} left you a {body.rating}-star review for “{what[:60]}”."))
    db.commit()
    return {"ok": True}


@router.get("/pending")
def pending(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Things you can review and haven't yet."""
    done = {(r.kind, r.ref_id) for r in db.scalars(select(Review).where(Review.reviewer_id == user.id)).all()}
    out = []
    rows = db.execute(select(GigResponse, GigRequest).join(GigRequest, GigRequest.id == GigResponse.gig_id)
                      .where(GigResponse.status == "hired", (GigRequest.poster_id == user.id) | (GigResponse.pro_id == user.id))).all()
    for resp, gig in rows:
        if ("gig", resp.id) not in done:
            other = resp.pro_id if gig.poster_id == user.id else gig.poster_id
            out.append({"kind": "gig", "ref_id": resp.id, "title": gig.title, "who": _name(db, other)})
    for s in db.scalars(select(MentorSession).where(MentorSession.requester_id == user.id, MentorSession.status.in_(("accepted", "completed")))).all():
        if ("mentor", s.id) not in done:
            out.append({"kind": "mentor", "ref_id": s.id, "title": s.topic, "who": _name(db, s.mentor_id)})
    return out


def summary(db: Session, user_id: int) -> dict:
    avg, n = db.execute(select(func.avg(Review.rating), func.count(Review.id)).where(Review.subject_id == user_id)).one()
    return {"average": round(float(avg), 1) if n else None, "count": int(n or 0)}


@router.get("/user/{user_id}")
def for_user(user_id: int, db: Session = Depends(get_db)):
    rows = db.scalars(select(Review).where(Review.subject_id == user_id).order_by(Review.id.desc()).limit(30)).all()
    return {**summary(db, user_id), "reviews": [{"id": r.id, "rating": r.rating, "body": r.body, "kind": r.kind, "reviewer": _name(db, r.reviewer_id), "created_at": r.created_at} for r in rows]}
