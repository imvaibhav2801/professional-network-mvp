import json
from datetime import datetime, timedelta, timezone
from urllib.parse import urlparse
from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy import or_, select, func
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from app.api.deps import get_current_user
from app.db import get_db
from app.services import plans
from app.models import (
    Block, ConnectionRequest, JobPosting, Notification, Post, Profile,
    ProfileFollow, ProfileRecommendation, ProfileView, SavedPost, SkillEndorsement, User,
)

from app.services.textsearch import sql_match
router = APIRouter(prefix="/professional", tags=["professional tools"])


def _connected(db: Session, a: int, b: int) -> bool:
    return db.scalar(select(ConnectionRequest.id).where(
        ConnectionRequest.status == "accepted",
        or_(
            (ConnectionRequest.sender_id == a) & (ConnectionRequest.receiver_id == b),
            (ConnectionRequest.sender_id == b) & (ConnectionRequest.receiver_id == a),
        ),
    )) is not None


def _blocked(db: Session, a: int, b: int) -> bool:
    return db.scalar(select(Block.id).where(or_(
        (Block.blocker_id == a) & (Block.blocked_id == b),
        (Block.blocker_id == b) & (Block.blocked_id == a),
    ))) is not None


@router.post("/follow/{target_id}")
def follow_profile(target_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    if target_id == user.id or not db.get(User, target_id):
        raise HTTPException(404, "Profile not found.")
    if _blocked(db, user.id, target_id):
        raise HTTPException(403, "This action is unavailable.")
    row = db.scalar(select(ProfileFollow).where(ProfileFollow.follower_id == user.id, ProfileFollow.followed_id == target_id))
    if row:
        return {"following": True}
    db.add(ProfileFollow(follower_id=user.id, followed_id=target_id))
    db.add(Notification(user_id=target_id, kind="follow", message="Someone started following your professional updates."))
    db.commit()
    return {"following": True}


@router.delete("/follow/{target_id}")
def unfollow_profile(target_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    row = db.scalar(select(ProfileFollow).where(ProfileFollow.follower_id == user.id, ProfileFollow.followed_id == target_id))
    if row:
        db.delete(row)
        db.commit()
    return {"following": False}


@router.get("/follow/{target_id}/status")
def follow_status(target_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    following = db.scalar(select(ProfileFollow.id).where(ProfileFollow.follower_id == user.id, ProfileFollow.followed_id == target_id)) is not None
    followers = db.scalar(select(func.count(ProfileFollow.id)).where(ProfileFollow.followed_id == target_id)) or 0
    following_count = db.scalar(select(func.count(ProfileFollow.id)).where(ProfileFollow.follower_id == target_id)) or 0
    return {"following": following, "followers": followers, "following_count": following_count}


class EndorseInput(BaseModel):
    skill: str = Field(min_length=2, max_length=100)


@router.post("/endorse/{target_id}")
def endorse_skill(target_id: int, payload: EndorseInput, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    skill = payload.skill.strip()
    if target_id == user.id or not db.get(User, target_id):
        raise HTTPException(404, "Profile not found.")
    if not _connected(db, user.id, target_id):
        raise HTTPException(403, "Skill endorsements are available between accepted connections.")
    profile = db.scalar(select(Profile).where(Profile.user_id == target_id))
    if not profile:
        raise HTTPException(404, "Profile not found.")
    skills = [s.strip() for s in json.loads(profile.skills or "[]")]
    if not any(s.casefold() == skill.casefold() for s in skills):
        raise HTTPException(400, "You can only endorse a skill listed on this profile.")
    row = db.scalar(select(SkillEndorsement).where(SkillEndorsement.endorser_id == user.id, SkillEndorsement.profile_user_id == target_id, SkillEndorsement.skill == skill))
    if not row:
        db.add(SkillEndorsement(endorser_id=user.id, profile_user_id=target_id, skill=skill))
        db.add(Notification(user_id=target_id, kind="endorsement", message=f"Someone endorsed your skill: {skill}."))
        db.commit()
    return {"endorsed": True, "skill": skill}


@router.get("/endorsements/{target_id}")
def list_endorsements(target_id: int, db: Session = Depends(get_db)):
    rows = db.scalars(select(SkillEndorsement).where(SkillEndorsement.profile_user_id == target_id).order_by(SkillEndorsement.created_at.desc())).all()
    counts = {}
    for row in rows:
        counts[row.skill] = counts.get(row.skill, 0) + 1
    return [{"skill": skill, "count": count} for skill, count in sorted(counts.items(), key=lambda x: (-x[1], x[0].lower()))]


class RecommendationInput(BaseModel):
    relationship: str = Field(default="Professional connection", max_length=100)
    body: str = Field(min_length=30, max_length=1500)


@router.post("/recommendations/{target_id}", status_code=201)
def recommend_profile(target_id: int, payload: RecommendationInput, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    if target_id == user.id or not db.get(User, target_id):
        raise HTTPException(404, "Profile not found.")
    if not _connected(db, user.id, target_id):
        raise HTTPException(403, "Written recommendations are available between accepted connections.")
    existing = db.scalar(select(ProfileRecommendation).where(ProfileRecommendation.author_id == user.id, ProfileRecommendation.recipient_id == target_id))
    if existing:
        raise HTTPException(409, "You have already written a recommendation for this member.")
    row = ProfileRecommendation(author_id=user.id, recipient_id=target_id, relationship=payload.relationship.strip(), body=payload.body.strip())
    db.add(row)
    db.add(Notification(user_id=target_id, kind="recommendation", message="You received a professional recommendation."))
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "A recommendation already exists.")
    db.refresh(row)
    return {"id": row.id, "relationship": row.relationship, "body": row.body, "created_at": row.created_at}


@router.get("/recommendations/{target_id}")
def list_recommendations(target_id: int, db: Session = Depends(get_db)):
    rows = db.scalars(select(ProfileRecommendation).where(ProfileRecommendation.recipient_id == target_id, ProfileRecommendation.is_public.is_(True)).order_by(ProfileRecommendation.created_at.desc())).all()
    result = []
    for row in rows:
        author = db.get(User, row.author_id)
        profile = author.profile if author else None
        result.append({"id": row.id, "author_id": row.author_id, "author_name": profile.display_name if profile else "Crosslore member", "author_headline": profile.headline if profile else "", "relationship": row.relationship, "body": row.body, "created_at": row.created_at})
    return result


@router.post("/save-post/{post_id}")
def save_post(post_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    if not db.get(Post, post_id):
        raise HTTPException(404, "Post not found.")
    exists = db.scalar(select(SavedPost.id).where(SavedPost.user_id == user.id, SavedPost.post_id == post_id))
    if not exists:
        db.add(SavedPost(user_id=user.id, post_id=post_id))
        db.commit()
    return {"saved": True}


@router.delete("/save-post/{post_id}")
def unsave_post(post_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    row = db.scalar(select(SavedPost).where(SavedPost.user_id == user.id, SavedPost.post_id == post_id))
    if row:
        db.delete(row)
        db.commit()
    return {"saved": False}


@router.get("/saved-posts")
def saved_posts(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = db.scalars(select(SavedPost).where(SavedPost.user_id == user.id).order_by(SavedPost.created_at.desc())).all()
    output = []
    for saved in rows:
        post = db.get(Post, saved.post_id)
        if not post:
            continue
        author = db.get(User, post.author_id)
        profile = author.profile if author else None
        output.append({"id": post.id, "body": post.body, "topic": post.topic, "created_at": post.created_at, "author": {"id": post.author_id, "name": profile.display_name if profile else "Crosslore member", "headline": profile.headline if profile else ""}})
    return output


class JobInput(BaseModel):
    title: str = Field(min_length=3, max_length=180)
    company: str = Field(min_length=2, max_length=160)
    location: str = Field(default="Remote", max_length=160)
    employment_type: str = Field(default="Full-time", max_length=60)
    workplace_type: str = Field(default="Hybrid", max_length=40)
    description: str = Field(min_length=30, max_length=8000)
    skills: list[str] = Field(default_factory=list, max_length=20)
    apply_url: str = Field(default="", max_length=1000)


@router.get("/jobs")
def list_jobs(q: str | None = Query(default=None, max_length=120), location: str | None = Query(default=None, max_length=120), employment_type: str | None = Query(default=None, max_length=60), limit: int = Query(default=50, ge=1, le=100), db: Session = Depends(get_db)):
    statement = select(JobPosting).where(JobPosting.is_active.is_(True))
    cond = sql_match(q, JobPosting.title, JobPosting.company, JobPosting.description, JobPosting.skills, JobPosting.location)
    if cond is not None:
        statement = statement.where(cond)
    if location:
        statement = statement.where(JobPosting.location.ilike(f"%{location.strip()}%"))
    if employment_type:
        statement = statement.where(JobPosting.employment_type.ilike(f"%{employment_type.strip()}%"))
    rows = db.scalars(statement.order_by(JobPosting.created_at.desc()).limit(limit)).all()
    return [{"id": x.id, "title": x.title, "company": x.company, "location": x.location, "employment_type": x.employment_type, "workplace_type": x.workplace_type, "description": x.description, "skills": json.loads(x.skills or "[]"), "apply_url": x.apply_url, "created_at": x.created_at} for x in rows]


@router.post("/jobs", status_code=201)
def create_job(payload: JobInput, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    apply_url = payload.apply_url.strip()
    if apply_url:
        parsed = urlparse(apply_url)
        if parsed.scheme not in {"http", "https"} or not parsed.netloc:
            raise HTTPException(422, "Application link must be a valid HTTP(S) URL.")
    row = JobPosting(poster_id=user.id, title=payload.title.strip(), company=payload.company.strip(), location=payload.location.strip(), employment_type=payload.employment_type.strip(), workplace_type=payload.workplace_type.strip(), description=payload.description.strip(), skills=json.dumps([s.strip() for s in payload.skills if s.strip()][:20]), apply_url=apply_url)
    db.add(row)
    db.commit()
    db.refresh(row)
    return {"id": row.id, "title": row.title, "company": row.company, "location": row.location, "employment_type": row.employment_type, "workplace_type": row.workplace_type, "description": row.description, "skills": json.loads(row.skills), "apply_url": row.apply_url, "created_at": row.created_at}


@router.get("/jobs/mine")
def my_jobs(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = db.scalars(select(JobPosting).where(JobPosting.poster_id == user.id).order_by(JobPosting.created_at.desc())).all()
    return [{"id": x.id, "title": x.title, "company": x.company, "is_active": x.is_active, "created_at": x.created_at} for x in rows]


@router.post("/profile-view/{target_id}")
def record_profile_view(target_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    if target_id == user.id or not db.get(User, target_id):
        return {"recorded": False}
    if _blocked(db, user.id, target_id):
        return {"recorded": False}
    cutoff = datetime.now(timezone.utc) - timedelta(hours=24)
    recent = db.scalar(select(ProfileView.id).where(
        ProfileView.profile_user_id == target_id,
        ProfileView.viewer_id == user.id,
        ProfileView.created_at >= cutoff,
    ))
    if not recent:
        db.add(ProfileView(profile_user_id=target_id, viewer_id=user.id))
        db.add(Notification(user_id=target_id, kind="profile_view", message="A professional viewed your profile."))
        db.commit()
    return {"recorded": True}


@router.get("/jobs/{job_id}")
def get_job(job_id: int, db: Session = Depends(get_db)):
    """One open job, readable without signing in so search engines can index it."""
    x = db.get(JobPosting, job_id)
    if not x or not x.is_active:
        raise HTTPException(404, "This job is no longer open.")
    return {"id": x.id, "title": x.title, "company": x.company, "location": x.location, "employment_type": x.employment_type, "workplace_type": x.workplace_type,
            "description": x.description, "skills": json.loads(x.skills or "[]"), "apply_url": x.apply_url, "created_at": x.created_at}


@router.get("/analytics/me")
def profile_analytics(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    since = datetime.now(timezone.utc) - timedelta(days=30)
    total = db.scalar(select(func.count(ProfileView.id)).where(ProfileView.profile_user_id == user.id)) or 0
    recent_rows = db.scalars(select(ProfileView).where(
        ProfileView.profile_user_id == user.id,
        ProfileView.created_at >= since,
    ).order_by(ProfileView.created_at.desc()).limit(100)).all()
    viewers = []
    for row in recent_rows:
        viewer = db.get(User, row.viewer_id)
        profile = viewer.profile if viewer else None
        viewers.append({
            "viewer_id": row.viewer_id,
            "name": profile.display_name if profile else "Crosslore member",
            "headline": profile.headline if profile else "",
            "viewed_at": row.created_at,
        })
    shown = plans.limit(db, user.id, "viewers_shown")
    return {"total_views": total, "last_30_days": len(recent_rows), "recent_viewers": viewers[:shown], "hidden_viewers": max(0, len(viewers) - shown)}
