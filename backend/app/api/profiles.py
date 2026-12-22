import json
from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field, field_validator
from sqlalchemy import or_, select
from sqlalchemy.orm import Session
from app.api.deps import get_current_user, get_optional_user
from app.db import get_db
from app.models import Profile, ProfileExtra, ProfileShowcase, User
from app.services.extras import extras_for
from app.services import plans
from app.services.visibility import members_only_ids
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


@router.get("/suggestions")
def profile_search_suggestions(q: str = Query(min_length=2, max_length=100), limit: int = Query(default=8, ge=1, le=12), viewer: User | None = Depends(get_optional_user), db: Session = Depends(get_db)):
    """Lightweight people autocomplete, respecting membership visibility and blocks."""
    term = q.strip()
    if len(term) < 2: return []
    statement = select(Profile).where(or_(Profile.display_name.ilike(f"{term}%"), Profile.display_name.ilike(f"% {term}%"), Profile.headline.ilike(f"%{term}%"), Profile.industry.ilike(f"%{term}%"), Profile.role.ilike(f"%{term}%")))
    if viewer is not None:
        statement = statement.where(Profile.user_id != viewer.id)
        from app.models import Block
        blocked = set(db.scalars(select(Block.blocked_id).where(Block.blocker_id == viewer.id)).all())
        blocked.update(db.scalars(select(Block.blocker_id).where(Block.blocked_id == viewer.id)).all())
        if blocked: statement = statement.where(Profile.user_id.not_in(blocked))
    else:
        hidden = members_only_ids(db)
        if hidden: statement = statement.where(Profile.user_id.not_in(hidden))
    rows = db.scalars(statement.order_by(Profile.updated_at.desc()).limit(limit)).all()
    return [{"id":p.id,"user_id":p.user_id,"display_name":p.display_name,"headline":p.headline,"industry":p.industry,"role":p.role,"location":p.location} for p in rows]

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
def discover_profiles(q: str | None = Query(default=None, max_length=100), industry: str | None = Query(default=None, max_length=80), limit: int = Query(default=30, ge=1, le=100), viewer: User | None = Depends(get_optional_user), db: Session = Depends(get_db)):
    statement = select(Profile)
    if viewer is None:
        hidden = members_only_ids(db)
        if hidden:
            statement = statement.where(Profile.user_id.not_in(hidden))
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
    extras = extras_for(db, [user.id] + [c.user_id for c in candidates])
    my_extra = extras[user.id]
    my_learning = {x.lower() for x in my_extra["learning"]}
    my_offers = {x.lower() for x in my_extra["offers"]}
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
        if mine.location and candidate.location and mine.location.lower() == candidate.location.lower():
            score += 1
        why = []
        if shared: why.append("shared interests: " + ", ".join(sorted(shared)[:3]))
        if complementary: why.append("similar collaboration goals")
        if cross_industry:
            why.append("brings a perspective from a different industry")
        their = extras[candidate.user_id]
        can_teach = my_learning & ({x.lower() for x in their["offers"]} | skills)
        wants_yours = my_offers & {x.lower() for x in their["learning"]}
        if can_teach:
            score += 6
            why.append("can help you learn: " + ", ".join(sorted(can_teach)[:3]))
        if wants_yours:
            score += 4
            why.append("wants to learn what you offer: " + ", ".join(sorted(wants_yours)[:3]))
        ranked.append((score, candidate, "; ".join(why) or "Explore a new professional perspective"))
    ranked.sort(key=lambda item: item[0], reverse=True)
    return [{"id": p.id, "user_id": p.user_id, "display_name": p.display_name, "headline": p.headline, "industry": p.industry, "role": p.role, "location": p.location, "skills": json.loads(p.skills or "[]"), "interests": json.loads(p.interests or "[]"), "match_score": score, "match_reason": why, "member_type": extras[p.user_id]["member_type"], "verified": extras[p.user_id]["verified"]} for score, p, why in ranked[:limit]]


class NearbyLocationPayload(BaseModel):
    latitude: float = Field(ge=-90, le=90)
    longitude: float = Field(ge=-180, le=180)
    share_location: bool = True

@router.get("/me/location")
def my_discovery_location(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    profile = db.scalar(select(Profile).where(Profile.user_id == user.id))
    if not profile: raise HTTPException(404, "Complete your profile first.")
    return {"location": profile.location, "nearby_discovery_enabled": bool(profile.nearby_discovery_enabled)}

@router.put("/me/location")
def update_discovery_location(payload: NearbyLocationPayload, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    profile = db.scalar(select(Profile).where(Profile.user_id == user.id))
    if not profile: raise HTTPException(404, "Complete your profile before enabling nearby discovery.")
    profile.latitude = round(payload.latitude, 3) if payload.share_location else None
    profile.longitude = round(payload.longitude, 3) if payload.share_location else None
    profile.nearby_discovery_enabled = payload.share_location
    db.commit()
    return {"nearby_discovery_enabled": bool(profile.nearby_discovery_enabled), "message": "Nearby discovery preference updated."}

@router.get("/nearby/me")
def nearby_profiles(latitude: float = Query(ge=-90, le=90), longitude: float = Query(ge=-180, le=180), radius_km: float = Query(default=25, ge=1, le=500), q: str | None = Query(default=None, max_length=100), industry: str | None = Query(default=None, max_length=80), user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Find opted-in members by great-circle distance without exposing their coordinates."""
    import math
    from app.models import Block
    blocked = set(db.scalars(select(Block.blocked_id).where(Block.blocker_id == user.id)).all())
    blocked.update(db.scalars(select(Block.blocker_id).where(Block.blocked_id == user.id)).all())
    candidates = db.scalars(select(Profile).where(Profile.user_id != user.id, Profile.nearby_discovery_enabled.is_(True), Profile.latitude.is_not(None), Profile.longitude.is_not(None))).all()
    needle = (q or "").strip().lower()
    selected_industry = (industry or "").strip().lower()
    result = []
    for profile in candidates:
        if profile.user_id in blocked: continue
        lat1, lon1 = math.radians(latitude), math.radians(longitude)
        lat2, lon2 = math.radians(profile.latitude), math.radians(profile.longitude)
        dlat, dlon = lat2-lat1, lon2-lon1
        a = math.sin(dlat/2)**2 + math.cos(lat1)*math.cos(lat2)*math.sin(dlon/2)**2
        distance = 6371.0088 * 2 * math.asin(math.sqrt(min(1.0, a)))
        if distance > radius_km: continue
        data = serialize(profile)
        searchable = " ".join([data["display_name"], data["headline"], data["industry"], data["role"], data["about"], " ".join(data["skills"]), " ".join(data["interests"])]).lower()
        if needle and needle not in searchable: continue
        if selected_industry and selected_industry not in (profile.industry or "").lower(): continue
        data["distance_km"] = round(distance, 1)
        data["match_score"] = 0
        data["match_reason"] = "Within " + str(round(distance, 1)) + " km of your search location"
        result.append(data)
    result.sort(key=lambda item: item["distance_km"])
    extras = extras_for(db, [item["user_id"] for item in result])
    for item in result:
        item["member_type"] = extras[item["user_id"]]["member_type"]
        item["verified"] = extras[item["user_id"]]["verified"]
    return result[:100]



@router.get("/connect/search")
def connect_search(
    q: str | None = Query(default=None, min_length=3, max_length=300),
    location: str | None = Query(default=None, max_length=120),
    industry: str | None = Query(default=None, max_length=80),
    availability: str | None = Query(default=None, max_length=80),
    experience_stage: str | None = Query(default=None, max_length=40),
    role: str | None = Query(default=None, max_length=100),
    limit: int = Query(default=30, ge=1, le=60),
    user: User | None = Depends(get_optional_user),
    db: Session = Depends(get_db),
):
    """Natural-language talent discovery across public professional profiles."""
    import re
    from app.models import Block
    words = [w for w in re.findall(r"[a-zA-Z0-9+#.]+", (q or "").lower()) if len(w) > 1]
    stop = {"i", "need", "find", "looking", "for", "someone", "who", "can", "help", "me", "with", "a", "an", "the", "to", "my", "in", "on", "and", "or", "that", "is", "are", "of", "人"}
    terms = [w for w in words if w not in stop]
    alias_groups = [
        {"website", "web", "websites", "web developer", "frontend", "front-end", "fullstack", "full-stack", "wordpress", "shopify"},
        {"designer", "design", "graphic", "ui", "ux", "visual"},
        {"singer", "vocalist", "musician", "music", "producer", "composer"},
        {"photographer", "photography", "camera", "videographer"},
        {"founder", "cofounder", "co-founder", "entrepreneur", "startup"},
        {"sales", "marketing", "growth", "business development"},
        {"mentor", "coach", "advisor", "consultant"},
        {"writer", "copywriter", "content", "editor"},
        {"actor", "actress", "performer", "filmmaker", "film"},
        {"developer", "programmer", "software", "coding", "engineer"},
    ]
    expanded = set(terms)
    for group in alias_groups:
        if expanded.intersection(group):
            expanded.update(group)
    blocked_ids = set(db.scalars(select(Block.blocked_id).where(Block.blocker_id == user.id)).all()) if user else set()
    if user:
        blocked_ids.update(db.scalars(select(Block.blocker_id).where(Block.blocked_id == user.id)).all())
    if not user:
        blocked_ids |= members_only_ids(db)
    candidates = db.scalars(select(Profile).where(Profile.user_id != (user.id if user else -1))).all()
    ranked = []
    extra_rows = db.scalars(select(ProfileExtra).where(ProfileExtra.user_id.in_([p.user_id for p in candidates]))).all() if candidates else []
    experience_by_user = {x.user_id: x.experience_stage for x in extra_rows}
    boost = plans.boosts(db)
    loc = (location or "").strip().lower()
    selected_industry = (industry or "").strip().lower()
    selected_role = (role or "").strip().lower()
    for profile in candidates:
        if profile.user_id in blocked_ids:
            continue
        skills = json.loads(profile.skills or "[]")
        interests = json.loads(profile.interests or "[]")
        goals = json.loads(profile.collaboration_goals or "[]")
        fields = {
            "skills": " ".join(skills).lower(),
            "headline": (profile.headline or "").lower(),
            "role": (profile.role or "").lower(),
            "industry": (profile.industry or "").lower(),
            "interests": " ".join(interests).lower(),
            "goals": " ".join(goals).lower(),
            "about": (profile.about or "").lower(),
            "name": (profile.display_name or "").lower(),
        }
        showcase = db.scalar(select(ProfileShowcase).where(ProfileShowcase.user_id == profile.user_id))
        services = json.loads(showcase.services or "[]") if showcase else []
        portfolio = json.loads(showcase.portfolio or "[]") if showcase else []
        available = (showcase.availability or "") if showcase else ""
        experience = experience_by_user.get(profile.user_id, "")
        if experience_stage and experience_stage.lower() not in experience.lower():
            continue
        if selected_role and selected_role not in (profile.role or "").lower():
            continue
        service_text = " ".join(str(v) for item in services for v in (item.values() if isinstance(item, dict) else [item])).lower()
        portfolio_text = " ".join(str(v) for item in portfolio for v in (item.values() if isinstance(item, dict) else [item])).lower()
        fields["services"] = service_text
        fields["portfolio"] = portfolio_text
        matched = []
        score = 0
        for term in sorted(expanded, key=len, reverse=True):
            # Give strongest weight to demonstrated capability, then stated goals and intent.
            weight = 0
            if term in fields["skills"]: weight = 12
            elif term in fields["services"]: weight = 11
            elif term in fields["goals"]: weight = 10
            elif term in fields["headline"] or term in fields["role"]: weight = 8
            elif term in fields["portfolio"]: weight = 7
            elif term in fields["industry"]: weight = 6
            elif term in fields["interests"]: weight = 5
            elif term in fields["about"]: weight = 2
            elif term in fields["name"]: weight = 1
            if weight:
                score += weight
                matched.append(term)
        if availability and availability.lower() not in available.lower():
            continue
        if selected_industry:
            if selected_industry not in (profile.industry or "").lower():
                continue
            score += 12
            matched.append(selected_industry)
        if loc:
            if loc not in (profile.location or "").lower():
                continue
            score += 5
        if score:
            # Keep the displayed match score tied to evidence, not to the best result in
            # the current batch. Paid-plan boosts may affect ordering slightly, never relevance.
            max_evidence = max(12, len(expanded) * 12 + (12 if selected_industry else 0) + (5 if loc else 0))
            relevance = min(99, max(1, round(score / max_evidence * 100)))
            ranking_score = score + min(boost.get(profile.user_id, 0), 5)
            ranked.append((ranking_score, relevance, profile, matched[:8], services, portfolio, available, experience))
    ranked.sort(key=lambda x: (x[0], x[2].updated_at or x[2].created_at), reverse=True)
    results = []
    for ranking_score, percent, p, matched, services, portfolio, available, experience in ranked[:limit]:
        reason = "Relevant experience or skills: " + ", ".join(matched[:4]) if matched else "Profile relevance"
        results.append({
            "id": p.id, "user_id": p.user_id, "display_name": p.display_name,
            "headline": p.headline, "industry": p.industry, "role": p.role,
            "location": p.location, "skills": json.loads(p.skills or "[]"),
            "interests": json.loads(p.interests or "[]"), "about": p.about,
            "services": services, "portfolio": portfolio, "availability": available, "experience_stage": experience,
            "match_score": percent, "match_reason": reason, "matched_terms": matched,
        })
    extras = extras_for(db, [r["user_id"] for r in results])
    for r in results:
        r["member_type"] = extras[r["user_id"]]["member_type"]
        r["verified"] = extras[r["user_id"]]["verified"]
    return results


class ShowcasePayload(BaseModel):
    experience: list[dict] = Field(default_factory=list, max_length=20)
    education: list[dict] = Field(default_factory=list, max_length=20)
    services: list[dict] = Field(default_factory=list, max_length=20)
    portfolio: list[dict] = Field(default_factory=list, max_length=30)
    achievements: list[dict] = Field(default_factory=list, max_length=30)
    links: list[dict] = Field(default_factory=list, max_length=20)
    availability: str = Field(default="", max_length=80)

    @field_validator("links")
    @classmethod
    def validate_profile_images(cls, links: list[dict]) -> list[dict]:
        for link in links:
            if not isinstance(link, dict):
                raise ValueError("Each profile link must be an object")
            if link.get("type") in ("__avatar__", "__cover__"):
                value = link.get("url", "")
                if not isinstance(value, str) or not value.startswith("data:image/webp;base64,"):
                    raise ValueError("Profile photos and cover images must be uploaded as WebP images")
                if len(value) > 2_800_000:
                    raise ValueError("Profile images must be smaller than 2 MB after processing")
        return links


def serialize_showcase(item: ProfileShowcase | None) -> dict:
    if not item:
        return {"experience": [], "education": [], "services": [], "portfolio": [], "achievements": [], "links": [], "languages": [], "career_preferences": [], "availability": ""}
    values = {key: json.loads(getattr(item, key) or "[]") for key in ("experience", "education", "services", "portfolio", "achievements", "links")}
    stored_links = values["links"]
    values["languages"] = [{"name": link.get("label", ""), "proficiency": link.get("description", "Conversational")} for link in stored_links if link.get("type") == "__language__" and link.get("label")]
    values["career_preferences"] = [link.get("label", "") for link in stored_links if link.get("type") == "__career__" and link.get("label")]
    values["links"] = [link for link in stored_links if link.get("type") not in ("__language__", "__career__")]
    return values | {"availability": item.availability or ""}


@router.get("/me/showcase")
def get_my_showcase(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    item = db.scalar(select(ProfileShowcase).where(ProfileShowcase.user_id == user.id))
    return serialize_showcase(item)


@router.put("/me/showcase")
def update_my_showcase(payload: ShowcasePayload, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    item = db.scalar(select(ProfileShowcase).where(ProfileShowcase.user_id == user.id))
    if not item:
        item = ProfileShowcase(user_id=user.id)
        db.add(item)
    for key, value in payload.model_dump().items():
        setattr(item, key, json.dumps(value, ensure_ascii=False) if isinstance(value, list) else value)
    db.commit()
    db.refresh(item)
    return serialize_showcase(item)


@router.get("/{profile_id}/showcase")
def get_public_showcase(profile_id: int, viewer: User | None = Depends(get_optional_user), db: Session = Depends(get_db)):
    profile = db.get(Profile, profile_id)
    if not profile or (viewer is None and profile.user_id in members_only_ids(db)):
        raise HTTPException(404, "Profile not found")
    item = db.scalar(select(ProfileShowcase).where(ProfileShowcase.user_id == profile.user_id))
    return serialize_showcase(item)


@router.get("/{profile_id}", response_model=ProfileRead)
def public_profile(profile_id: int, viewer: User | None = Depends(get_optional_user), db: Session = Depends(get_db)):
    profile = db.get(Profile, profile_id)
    if not profile or (viewer is None and profile.user_id in members_only_ids(db)): raise HTTPException(404, "Profile not found")
    return serialize(profile)
