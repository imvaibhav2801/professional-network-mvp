"""Public, unauthenticated endpoints: live platform numbers and investor enquiries."""
import hmac
import time
from fastapi import APIRouter, Depends, Header, HTTPException, Request
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.orm import Session
from app.core import ratelimit
from app.core.config import settings
from app.db import get_db
from app.models import CollaborationRoom, Event, GigRequest, Group, InvestorInquiry, JobPosting, Opportunity, Post, Profile, User

router = APIRouter(prefix="/public", tags=["public"])
_cache: dict = {"at": 0.0, "data": None}


@router.get("/stats")
def stats(db: Session = Depends(get_db)):
    """Real counts only, cached for five minutes. Nothing here is estimated or rounded up."""
    if _cache["data"] and time.time() - _cache["at"] < 300:
        return _cache["data"]

    def n(col) -> int:
        return int(db.scalar(select(func.count(col))) or 0)

    industries = db.scalars(select(Profile.industry).where(Profile.industry != "").distinct()).all()
    data = {
        "members": n(User.id), "profiles": n(Profile.id), "industries": len({i.strip().lower() for i in industries if i and i.strip()}),
        "posts": n(Post.id), "opportunities": n(Opportunity.id) + n(JobPosting.id), "gigs": n(GigRequest.id),
        "groups": n(Group.id), "events": n(Event.id), "rooms": n(CollaborationRoom.id),
    }
    _cache.update(at=time.time(), data=data)
    return data


@router.get("/profiles")
def public_profiles(db: Session = Depends(get_db)):
    """IDs of profiles that are visible to logged-out visitors and have enough content to be worth indexing (for the sitemap)."""
    from app.services.visibility import members_only_ids
    hidden = members_only_ids(db)
    rows = db.scalars(select(Profile).where((Profile.headline != "") | (Profile.about != "")).order_by(Profile.id).limit(5000)).all()
    return [{"id": p.id} for p in rows if p.user_id not in hidden]


class InquiryIn(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    email: str = Field(pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$", max_length=255)
    organisation: str = Field(default="", max_length=160)
    message: str = Field(default="", max_length=2000)


@router.post("/investor-interest", status_code=201)
def investor_interest(body: InquiryIn, request: Request, db: Session = Depends(get_db)):
    ratelimit.check("investor:" + ratelimit.client_ip(request), 3, 3600)
    db.add(InvestorInquiry(name=body.name.strip(), email=str(body.email).lower(), organisation=body.organisation.strip(), message=body.message.strip()))
    db.commit()
    return {"ok": True}


@router.get("/investor-interest")
def list_inquiries(x_admin_secret: str = Header(default=""), db: Session = Depends(get_db)):
    if not settings.admin_secret or not hmac.compare_digest(x_admin_secret, settings.admin_secret):
        raise HTTPException(403, "Not allowed.")
    rows = db.scalars(select(InvestorInquiry).order_by(InvestorInquiry.id.desc()).limit(200)).all()
    return [{"id": r.id, "name": r.name, "email": r.email, "organisation": r.organisation, "message": r.message, "created_at": r.created_at} for r in rows]
