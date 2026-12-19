"""Extra profile details: pronouns, languages, certifications, volunteering, identity and experience level."""
import json
import re
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field, field_validator
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.api.deps import get_current_user, get_optional_user
from app.db import get_db
from app.models import Profile, ProfileExtra, User
from app.services.visibility import blocked_ids, can_view_profile

router = APIRouter(prefix="/profiles", tags=["profile details"])

LIST_FIELDS = ("secondary_industries", "languages", "certifications", "volunteering")

def _clean_items(items: list[dict], keys: tuple[str, ...], limit: int) -> list[dict]:
    out = []
    for item in items[:limit]:
        if not isinstance(item, dict):
            continue
        row = {k: str(item.get(k, "")).strip()[:300] for k in keys}
        if row.get(keys[0]):
            out.append(row)
    return out

class ExtraPayload(BaseModel):
    pronouns: str = Field(default="", max_length=30)
    identity_type: str = Field(default="", max_length=60)
    experience_stage: str = Field(default="", max_length=40)
    secondary_industries: list[str] = Field(default_factory=list, max_length=3)
    languages: list[dict] = Field(default_factory=list, max_length=15)
    certifications: list[dict] = Field(default_factory=list, max_length=20)
    volunteering: list[dict] = Field(default_factory=list, max_length=15)
    website: str = Field(default="", max_length=200)

    @field_validator("website")
    @classmethod
    def safe_website(cls, v: str) -> str:
        v = v.strip()
        if not v:
            return v
        if "://" not in v:
            if ":" in v.split("/")[0]:
                raise ValueError("Enter a valid website address")
            v = "https://" + v
        if not re.fullmatch(r"https?://[^\s/$.?#][^\s]*\.[^\s]{2,}", v, flags=re.I):
            raise ValueError("Enter a valid website address")
        return v

def serialize(item: ProfileExtra | None) -> dict:
    if not item:
        return {"pronouns": "", "identity_type": "", "experience_stage": "", "secondary_industries": [], "languages": [], "certifications": [], "volunteering": [], "website": ""}
    d = {c: getattr(item, c) for c in ("pronouns", "identity_type", "experience_stage", "website")}
    for k in LIST_FIELDS:
        d[k] = json.loads(getattr(item, k) or "[]")
    return d

@router.get("/me/extra")
def my_extra(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return serialize(db.scalar(select(ProfileExtra).where(ProfileExtra.user_id == user.id)))

@router.put("/me/extra")
def save_extra(payload: ExtraPayload, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    item = db.scalar(select(ProfileExtra).where(ProfileExtra.user_id == user.id))
    if not item:
        item = ProfileExtra(user_id=user.id)
        db.add(item)
    item.pronouns = payload.pronouns.strip()
    item.identity_type = payload.identity_type.strip()
    item.experience_stage = payload.experience_stage.strip()
    item.website = payload.website
    item.secondary_industries = json.dumps([s.strip()[:80] for s in payload.secondary_industries if s.strip()][:3], ensure_ascii=False)
    item.languages = json.dumps(_clean_items(payload.languages, ("name", "level"), 15), ensure_ascii=False)
    item.certifications = json.dumps(_clean_items(payload.certifications, ("name", "issuer", "year", "url"), 20), ensure_ascii=False)
    item.volunteering = json.dumps(_clean_items(payload.volunteering, ("role", "organization", "period", "description"), 15), ensure_ascii=False)
    db.commit()
    db.refresh(item)
    return serialize(item)

@router.get("/{profile_id}/extra")
def public_extra(profile_id: int, viewer: User | None = Depends(get_optional_user), db: Session = Depends(get_db)):
    profile = db.get(Profile, profile_id)
    if not profile or not can_view_profile(db, viewer, profile.user_id):
        raise HTTPException(status_code=404, detail="Profile not found")
    if viewer and profile.user_id in blocked_ids(db, viewer.id):
        raise HTTPException(status_code=404, detail="Profile not found")
    return serialize(db.scalar(select(ProfileExtra).where(ProfileExtra.user_id == profile.user_id)))
