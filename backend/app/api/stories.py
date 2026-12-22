import json
from urllib.parse import urlparse
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field, field_validator
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session
from app.api.deps import get_current_user, get_optional_user
from app.db import get_db
from app.models import Notification, Profile, ProfileFollow, ProgressStory, ProgressStoryReaction, User
from app.services.visibility import blocked_ids

router = APIRouter(prefix="/stories", tags=["member progress stories"])
MILESTONES = {"learning", "project", "career", "community", "creator", "personal_growth"}
REACTIONS = {"celebrate", "support", "insightful"}


class StoryInput(BaseModel):
    title: str = Field(min_length=4, max_length=180)
    body: str = Field(min_length=20, max_length=3000)
    milestone: str = Field(default="learning", max_length=40)
    skills: list[str] = Field(default_factory=list, max_length=12)
    evidence_url: str = Field(default="", max_length=1000)
    visibility: str = Field(default="public", pattern="^(public|followers)$")

    @field_validator("milestone")
    @classmethod
    def valid_milestone(cls, value: str):
        value = value.strip().lower()
        if value not in MILESTONES:
            raise ValueError("Choose a valid progress category.")
        return value

    @field_validator("evidence_url")
    @classmethod
    def valid_evidence_url(cls, value: str):
        value = value.strip()
        if value:
            parsed = urlparse(value)
            if parsed.scheme not in {"http", "https"} or not parsed.netloc:
                raise ValueError("Evidence link must be a valid https:// or http:// URL.")
        return value


def story_json(row: ProgressStory, db: Session, viewer_id: int | None):
    author = db.scalar(select(Profile).where(Profile.user_id == row.author_id))
    counts = {key: 0 for key in REACTIONS}
    for reaction, count in db.execute(select(ProgressStoryReaction.reaction, func.count()).where(
        ProgressStoryReaction.story_id == row.id).group_by(ProgressStoryReaction.reaction)).all():
        if reaction in counts:
            counts[reaction] = count
    mine = db.scalar(select(ProgressStoryReaction).where(
        ProgressStoryReaction.story_id == row.id, ProgressStoryReaction.user_id == viewer_id)) if viewer_id else None
    return {
        "id": row.id, "author_id": row.author_id, "author_profile_id": author.id if author else None,
        "author_name": author.display_name if author else "Crosslore member",
        "author_headline": author.headline if author else "",
        "title": row.title, "body": row.body, "milestone": row.milestone,
        "skills": json.loads(row.skills or "[]"), "evidence_url": row.evidence_url,
        "visibility": row.visibility, "created_at": row.created_at.isoformat(),
        "reactions": counts, "my_reaction": mine.reaction if mine else None,
    }


@router.get("/feed")
def story_feed(limit: int = 40, user: User | None = Depends(get_optional_user), db: Session = Depends(get_db)):
    limit = max(1, min(limit, 80))
    stmt = select(ProgressStory)
    if user:
        following = select(ProfileFollow.followed_id).where(ProfileFollow.follower_id == user.id)
        stmt = stmt.where(or_(ProgressStory.visibility == "public", ProgressStory.author_id == user.id,
                              ProgressStory.author_id.in_(following)))
        hidden = blocked_ids(db, user.id)
        if hidden:
            stmt = stmt.where(ProgressStory.author_id.not_in(hidden))
    else:
        stmt = stmt.where(ProgressStory.visibility == "public")
    rows = db.scalars(stmt.order_by(ProgressStory.created_at.desc()).limit(limit)).all()
    return [story_json(row, db, user.id if user else None) for row in rows]


@router.get("/mine")
def my_stories(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = db.scalars(select(ProgressStory).where(ProgressStory.author_id == user.id)
                      .order_by(ProgressStory.created_at.desc()).limit(80)).all()
    return [story_json(row, db, user.id) for row in rows]


@router.post("", status_code=201)
def create_story(payload: StoryInput, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    if not user.profile:
        raise HTTPException(409, "Complete your profile before publishing a progress story.")
    skills = list(dict.fromkeys(" ".join(str(x).strip().split())[:60] for x in payload.skills if str(x).strip()))[:12]
    row = ProgressStory(author_id=user.id, title=payload.title.strip(), body=payload.body.strip(),
                        milestone=payload.milestone, skills=json.dumps(skills, ensure_ascii=False),
                        evidence_url=payload.evidence_url, visibility=payload.visibility)
    db.add(row)
    followers = db.scalars(select(ProfileFollow.follower_id).where(ProfileFollow.followed_id == user.id).limit(500)).all()
    hidden = blocked_ids(db, user.id)
    for follower_id in followers:
        if follower_id != user.id and follower_id not in hidden:
            db.add(Notification(user_id=follower_id, kind="progress_story",
                                message=f"{user.profile.display_name} shared a professional progress update."[:300]))
    db.commit()
    db.refresh(row)
    return story_json(row, db, user.id)


@router.post("/{story_id}/react")
def react_to_story(story_id: int, payload: dict, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    row = db.get(ProgressStory, story_id)
    if not row or row.author_id in blocked_ids(db, user.id):
        raise HTTPException(404, "Progress story not found.")
    if row.visibility == "followers" and not db.scalar(select(ProfileFollow.id).where(
        ProfileFollow.follower_id == user.id, ProfileFollow.followed_id == row.author_id)):
        if row.author_id != user.id:
            raise HTTPException(404, "Progress story not found.")
    reaction = str(payload.get("reaction", "celebrate")).strip().lower()
    if reaction not in REACTIONS:
        raise HTTPException(422, "Choose celebrate, support or insightful.")
    existing = db.scalar(select(ProgressStoryReaction).where(
        ProgressStoryReaction.story_id == story_id, ProgressStoryReaction.user_id == user.id))
    if existing and existing.reaction == reaction:
        db.delete(existing)
    elif existing:
        existing.reaction = reaction
    else:
        db.add(ProgressStoryReaction(story_id=story_id, user_id=user.id, reaction=reaction))
        if row.author_id != user.id:
            db.add(Notification(user_id=row.author_id, kind="progress_story_reaction",
                                message=f"{user.profile.display_name if user.profile else 'A member'} celebrated your progress story."))
    db.commit()
    return story_json(row, db, user.id)


@router.delete("/{story_id}")
def delete_story(story_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    row = db.get(ProgressStory, story_id)
    if not row or row.author_id != user.id:
        raise HTTPException(404, "Progress story not found.")
    db.delete(row)
    db.commit()
    return {"deleted": True}
