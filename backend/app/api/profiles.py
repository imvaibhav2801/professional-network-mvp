import json
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import or_, select
from sqlalchemy.orm import Session
from app.api.deps import get_current_user
from app.db import get_db
from app.models import Profile, User
from app.schemas.profile import ProfileCreate, ProfileRead

router = APIRouter(prefix="/profiles", tags=["profiles"])

def serialize(profile: Profile) -> dict:
    return {
        "id": profile.id, "user_id": profile.user_id, "display_name": profile.display_name,
        "headline": profile.headline, "industry": profile.industry, "role": profile.role,
        "location": profile.location, "skills": json.loads(profile.skills or "[]"),
        "interests": json.loads(profile.interests or "[]"),
        "collaboration_goals": json.loads(profile.collaboration_goals or "[]"), "about": profile.about,
    }

@router.get("/me", response_model=ProfileRead)
def my_profile(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    profile = db.scalar(select(Profile).where(Profile.user_id == user.id))
    if not profile:
        raise HTTPException(status_code=404, detail="Profile not found")
    return serialize(profile)

@router.put("/me", response_model=ProfileRead)
def update_my_profile(payload: ProfileCreate, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    profile = db.scalar(select(Profile).where(Profile.user_id == user.id))
    if not profile:
        profile = Profile(user_id=user.id, display_name=payload.display_name)
        db.add(profile)
    for key, value in payload.model_dump().items():
        setattr(profile, key, json.dumps(value) if isinstance(value, list) else value)
    db.commit()
    db.refresh(profile)
    return serialize(profile)

@router.get("/", response_model=list[ProfileRead])
def discover_profiles(q: str | None = Query(default=None, max_length=100), industry: str | None = Query(default=None, max_length=80), limit: int = Query(default=30, ge=1, le=100), db: Session = Depends(get_db)):
    statement = select(Profile)
    if q:
        term = f"%{q.strip()}%"
        statement = statement.where(or_(Profile.display_name.ilike(term), Profile.headline.ilike(term), Profile.industry.ilike(term), Profile.role.ilike(term), Profile.skills.ilike(term), Profile.interests.ilike(term), Profile.about.ilike(term)))
    if industry:
        statement = statement.where(Profile.industry.ilike(f"%{industry.strip()}%"))
    return [serialize(p) for p in db.scalars(statement.order_by(Profile.updated_at.desc()).limit(limit)).all()]
