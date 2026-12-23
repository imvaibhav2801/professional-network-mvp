"""Member controls and audit history for optional data-processing purposes."""
from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.api.deps import get_current_user
from app.core import ratelimit
from app.db import get_db
from app.models import PrivacyConsent, User

router = APIRouter(prefix="/privacy", tags=["privacy"])
POLICY_VERSION = "2026-12-22"
ALLOWED_PURPOSES = {"personalised_recommendations", "product_analytics", "marketing_email"}

class ConsentInput(BaseModel):
    purpose: str = Field(min_length=3, max_length=60)
    granted: bool

@router.get("/consents")
def get_consents(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = db.scalars(select(PrivacyConsent).where(PrivacyConsent.user_id == user.id).order_by(PrivacyConsent.created_at.desc(), PrivacyConsent.id.desc()).limit(250)).all()
    latest = {}
    for row in rows:
        latest.setdefault(row.purpose, {"granted": row.granted, "policy_version": row.policy_version, "updated_at": row.created_at})
    return {"policy_version": POLICY_VERSION, "choices": latest, "history": [{"purpose": r.purpose, "granted": r.granted, "policy_version": r.policy_version, "created_at": r.created_at} for r in rows]}

@router.put("/consents")
def update_consent(payload: ConsentInput, request: Request, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    ratelimit.check(f"privacy-consent:{user.id}", 30, 3600)
    if payload.purpose not in ALLOWED_PURPOSES:
        raise HTTPException(422, "Unknown optional-processing purpose.")
    row = PrivacyConsent(user_id=user.id, policy_version=POLICY_VERSION, purpose=payload.purpose, granted=payload.granted, source="settings")
    db.add(row)
    db.commit()
    return {"purpose": row.purpose, "granted": row.granted, "policy_version": row.policy_version, "recorded_at": row.created_at}
