import json
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import or_, select
from sqlalchemy.orm import Session
from app.api.deps import get_current_user
from app.db import get_db
from app.models import Profile, User
from app.services.reputation import award_points, reputation_summary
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
    db.flush()
    if profile.headline and profile.about and json.loads(profile.skills or "[]") and json.loads(profile.interests or "[]"):
        award_points(db, user.id, "profile:complete", 20, "Completed your professional profile")
    db.commit()
    db.refresh(profile)
    return serialize(profile)

@router.get("/reputation/me")
def my_reputation(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return reputation_summary(db, user.id)

@router.get("/", response_model=list[ProfileRead])
def discover_profiles(q: str | None = Query(default=None, max_length=100), industry: str | None = Query(default=None, max_length=80), limit: int = Query(default=30, ge=1, le=100), db: Session = Depends(get_db)):
    statement = select(Profile)
    if q:
        term = f"%{q.strip()}%"
        statement = statement.where(or_(Profile.display_name.ilike(term), Profile.headline.ilike(term), Profile.industry.ilike(term), Profile.role.ilike(term), Profile.skills.ilike(term), Profile.interests.ilike(term), Profile.about.ilike(term)))
    if industry:
        statement = statement.where(Profile.industry.ilike(f"%{industry.strip()}%"))
    return [serialize(p) for p in db.scalars(statement.order_by(Profile.updated_at.desc()).limit(limit)).all()]

@router.get("/recommendations/me")
def recommended_people(user: User = Depends(get_current_user), db: Session = Depends(get_db), limit: int = Query(default=12, ge=1, le=50)):
    mine = db.scalar(select(Profile).where(Profile.user_id == user.id))
    if not mine:
        raise HTTPException(404, "Complete your profile to get recommendations")
    my_skills = {x.lower() for x in json.loads(mine.skills or "[]")}
    my_interests = {x.lower() for x in json.loads(mine.interests or "[]")}
    my_goals = {x.lower() for x in json.loads(mine.collaboration_goals or "[]")}
    blocked_ids = set()
    from app.models import Block
    blocked_ids.update(db.scalars(select(Block.blocked_id).where(Block.blocker_id == user.id)).all())
    blocked_ids.update(db.scalars(select(Block.blocker_id).where(Block.blocked_id == user.id)).all())
    candidates = db.scalars(select(Profile).where(Profile.user_id != user.id)).all()
    ranked = []
    for candidate in candidates:
        if candidate.user_id in blocked_ids: continue
        skills = {x.lower() for x in json.loads(candidate.skills or "[]")}
        interests = {x.lower() for x in json.loads(candidate.interests or "[]")}
        goals = {x.lower() for x in json.loads(candidate.collaboration_goals or "[]")}
        shared = my_interests & interests
        complementary = my_goals & goals
        overlap = my_skills & skills
        score = len(shared) * 3 + len(complementary) * 2 + len(overlap)
        mine_industries = {x.strip().lower() for x in (mine.industry or "").split(",") if x.strip()}
        candidate_industries = {x.strip().lower() for x in (candidate.industry or "").split(",") if x.strip()}
        cross_industry = bool(mine_industries and candidate_industries and mine_industries.isdisjoint(candidate_industries))
        if cross_industry:
            score += 5
        # Reward complementary capabilities: one person offers skills the other is seeking.
        complementary_skills = my_goals & skills
        candidate_offers_my_needs = my_goals & skills
        candidate_needs_my_offers = goals & my_skills
        score += len(candidate_offers_my_needs) * 4 + len(candidate_needs_my_offers) * 4
        if mine.location and candidate.location and mine.location.lower() == candidate.location.lower():
            score += 1
        why = []
        if shared: why.append("shared interests: " + ", ".join(sorted(shared)[:3]))
        if complementary: why.append("similar collaboration goals")
        if cross_industry:
            why.append("brings a perspective from a different industry")
        if candidate_offers_my_needs or candidate_needs_my_offers:
            why.append("skills and collaboration needs complement each other")
        ranked.append((score, candidate, "; ".join(why) or "Explore a new professional perspective"))
    ranked.sort(key=lambda item: item[0], reverse=True)
    return [{"id": p.id, "user_id": p.user_id, "display_name": p.display_name, "headline": p.headline, "industry": p.industry, "role": p.role, "location": p.location, "skills": json.loads(p.skills or "[]"), "interests": json.loads(p.interests or "[]"), "match_score": score, "match_reason": why} for score, p, why in ranked[:limit]]


@router.get("/nearby/me")
def nearby_profiles(
    location: str = Query(default="", max_length=120),
    q: str | None = Query(default=None, max_length=100),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    mine = db.scalar(select(Profile).where(Profile.user_id == user.id))
    search_location = location.strip() or (mine.location.strip() if mine else "")
    if len(search_location) < 2:
        raise HTTPException(400, "Add an approximate area or city to your profile, or enter a location to search.")
    blocked_ids = set()
    from app.models import Block
    blocked_ids.update(db.scalars(select(Block.blocked_id).where(Block.blocker_id == user.id)).all())
    blocked_ids.update(db.scalars(select(Block.blocker_id).where(Block.blocked_id == user.id)).all())
    statement = select(Profile).where(
        Profile.user_id != user.id,
        Profile.location.ilike(f"%{search_location}%"),
        Profile.location != "",
    )
    rows = db.scalars(statement.order_by(Profile.updated_at.desc()).limit(100)).all()
    needle = (q or "").strip().lower()
    result = []
    for profile in rows:
        if profile.user_id in blocked_ids:
            continue
        data = serialize(profile)
        if needle and needle not in " ".join([
            data["display_name"], data["headline"], data["industry"], data["role"],
            " ".join(data["skills"]), " ".join(data["interests"])
        ]).lower():
            continue
        data["match_score"] = 0
        data["match_reason"] = f"Has listed {profile.location} as their area"
        result.append(data)
    return result

@router.get("/{profile_id}", response_model=ProfileRead)
def public_profile(profile_id: int, db: Session = Depends(get_db)):
    profile = db.get(Profile, profile_id)
    if not profile: raise HTTPException(404, "Profile not found")
    return serialize(profile)
