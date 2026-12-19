from datetime import datetime, timezone
from urllib.parse import urlparse
from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field, field_validator
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.api.deps import get_current_user
from app.core.config import settings
from app.db import get_db
from app.models import Profile, TrustVerification, User

router = APIRouter(prefix="/trust", tags=["Trust and verification"])

class VerificationCreate(BaseModel):
    verification_type: str = Field(min_length=3, max_length=40)
    claim: str = Field(min_length=5, max_length=240)
    evidence_url: str = Field(default="", max_length=1000)
    evidence_note: str = Field(default="", max_length=2000)

    @field_validator("verification_type")
    @classmethod
    def valid_type(cls, value):
        allowed = {"identity", "education", "employment", "certification", "organisation", "portfolio"}
        if value.strip().lower() not in allowed:
            raise ValueError("Choose a supported verification category.")
        return value.strip().lower()

    @field_validator("evidence_url")
    @classmethod
    def valid_url(cls, value):
        value = value.strip()
        if value:
            parsed = urlparse(value)
            if parsed.scheme not in {"http", "https"} or not parsed.netloc:
                raise ValueError("Evidence link must be a valid HTTPS or HTTP URL.")
        return value

def is_reviewer(user: User) -> bool:
    allowed = {x.strip().lower() for x in settings.verification_admin_emails.split(",") if x.strip()}
    return user.email.lower() in allowed

def serialize(item: TrustVerification):
    return {
        "id": item.id, "user_id": item.user_id, "verification_type": item.verification_type,
        "claim": item.claim, "evidence_url": item.evidence_url, "evidence_note": item.evidence_note,
        "status": item.status, "reviewer_note": item.reviewer_note,
        "created_at": item.created_at.isoformat() if item.created_at else None,
        "reviewed_at": item.reviewed_at.isoformat() if item.reviewed_at else None,
    }

@router.post("/requests")
def submit_verification(payload: VerificationCreate, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    existing = db.scalar(select(TrustVerification).where(
        TrustVerification.user_id == user.id,
        TrustVerification.verification_type == payload.verification_type,
        TrustVerification.status.in_(["pending", "approved"])
    ))
    if existing:
        raise HTTPException(409, "A pending or approved request already exists for this category.")
    item = TrustVerification(user_id=user.id, **payload.model_dump())
    db.add(item)
    db.commit()
    db.refresh(item)
    return serialize(item)

@router.get("/mine")
def my_verifications(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = db.scalars(select(TrustVerification).where(TrustVerification.user_id == user.id).order_by(TrustVerification.created_at.desc())).all()
    return [serialize(x) for x in rows]

@router.get("/profiles/{profile_id}")
def public_verifications(profile_id: int, db: Session = Depends(get_db)):
    profile = db.get(Profile, profile_id)
    if not profile:
        raise HTTPException(404, "Profile not found.")
    rows = db.scalars(select(TrustVerification).where(TrustVerification.user_id == profile.user_id, TrustVerification.status == "approved").order_by(TrustVerification.reviewed_at.desc())).all()
    return [{"verification_type": x.verification_type, "claim": x.claim, "reviewed_at": x.reviewed_at.isoformat() if x.reviewed_at else None} for x in rows]

@router.get("/admin/requests")
def review_queue(status: str = Query(default="pending", pattern="^(pending|approved|rejected)$"), user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    if not is_reviewer(user):
        raise HTTPException(403, "Verification reviewer access is not configured for this account.")
    rows = db.scalars(select(TrustVerification).where(TrustVerification.status == status).order_by(TrustVerification.created_at.asc()).limit(200)).all()
    return [serialize(x) for x in rows]

class ReviewDecision(BaseModel):
    status: str = Field(pattern="^(approved|rejected)$")
    reviewer_note: str = Field(default="", max_length=1000)

@router.patch("/admin/requests/{request_id}")
def decide_verification(request_id: int, payload: ReviewDecision, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    if not is_reviewer(user):
        raise HTTPException(403, "Verification reviewer access is not configured for this account.")
    item = db.get(TrustVerification, request_id)
    if not item:
        raise HTTPException(404, "Verification request not found.")
    if item.status != "pending":
        raise HTTPException(409, "This request has already been reviewed.")
    item.status = payload.status
    item.reviewer_note = payload.reviewer_note.strip()
    item.reviewer_id = user.id
    item.reviewed_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(item)
    return serialize(item)
