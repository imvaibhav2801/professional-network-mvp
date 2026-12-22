from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import select, or_
from sqlalchemy.orm import Session
from app.api.deps import get_current_user
from app.db import get_db
from app.models import TopicFollow, Post, Event, Opportunity, Profile, User
from app.services.visibility import blocked_ids

router = APIRouter(prefix="/topics", tags=["topic discovery"])

class TopicInput(BaseModel):
    topic: str = Field(min_length=2, max_length=80)

def clean(value: str) -> str:
    return " ".join(value.strip().split())[:80]

@router.get("/followed")
def followed_topics(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = db.scalars(select(TopicFollow).where(TopicFollow.user_id == user.id).order_by(TopicFollow.topic.asc())).all()
    return [{"id": row.id, "topic": row.topic} for row in rows]

@router.post("/follow", status_code=201)
def follow_topic(payload: TopicInput, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    topic = clean(payload.topic)
    if len(topic) < 2:
        raise HTTPException(422, "Enter a topic with at least two characters.")
    existing = db.scalar(select(TopicFollow).where(TopicFollow.user_id == user.id, TopicFollow.topic.ilike(topic)))
    if existing:
        return {"id": existing.id, "topic": existing.topic, "following": True}
    count = len(db.scalars(select(TopicFollow.id).where(TopicFollow.user_id == user.id)).all())
    if count >= 30:
        raise HTTPException(409, "You can follow up to 30 topics. Unfollow one to add another.")
    row = TopicFollow(user_id=user.id, topic=topic)
    db.add(row)
    db.commit()
    db.refresh(row)
    return {"id": row.id, "topic": row.topic, "following": True}

@router.delete("/follow/{follow_id}")
def unfollow_topic(follow_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    row = db.scalar(select(TopicFollow).where(TopicFollow.id == follow_id, TopicFollow.user_id == user.id))
    if not row:
        raise HTTPException(404, "Followed topic not found.")
    db.delete(row)
    db.commit()
    return {"following": False}

@router.get("/feed")
def topic_feed(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    topics = [row.topic for row in db.scalars(select(TopicFollow).where(TopicFollow.user_id == user.id)).all()]
    if not topics:
        return {"topics": [], "posts": [], "events": [], "opportunities": []}
    hidden = blocked_ids(db, user.id)
    clauses = []
    for topic in topics:
        pattern = f"%{topic}%"
        clauses.append(or_(Post.topic.ilike(pattern), Post.body.ilike(pattern)))
    posts_stmt = select(Post).where(or_(*clauses))
    if hidden:
        posts_stmt = posts_stmt.where(Post.author_id.not_in(hidden))
    posts = db.scalars(posts_stmt.order_by(Post.created_at.desc()).limit(40)).all()
    post_items = []
    for post in posts:
        author = db.get(User, post.author_id)
        profile = author.profile if author else None
        post_items.append({"id": post.id, "topic": post.topic, "body": post.body, "created_at": post.created_at,
                           "author": profile.display_name if profile else "Crosslore member"})
    event_clauses = [or_(Event.topic.ilike(f"%{topic}%"), Event.title.ilike(f"%{topic}%"), Event.description.ilike(f"%{topic}%")) for topic in topics]
    events_stmt = select(Event).where(or_(*event_clauses))
    if hidden:
        events_stmt = events_stmt.where(Event.host_id.not_in(hidden))
    events = db.scalars(events_stmt.order_by(Event.created_at.desc()).limit(30)).all()
    event_items = [{"id": x.id, "title": x.title, "topic": x.topic, "location": x.location, "starts_at": x.starts_at} for x in events]
    opportunity_items = []
    for topic in topics:
        opp_stmt = select(Opportunity).where(or_(Opportunity.title.ilike(f"%{topic}%"), Opportunity.description.ilike(f"%{topic}%"),
            Opportunity.category.ilike(f"%{topic}%")))
        if hidden:
            opp_stmt = opp_stmt.where(Opportunity.organizer_id.not_in(hidden))
        rows = db.scalars(opp_stmt.order_by(Opportunity.created_at.desc()).limit(10)).all()
        for row in rows:
            item = {"id": row.id, "title": row.title, "description": row.description, "category": row.category,
                    "location": row.location, "created_at": row.created_at}
            if not any(existing["id"] == item["id"] for existing in opportunity_items):
                opportunity_items.append(item)
    opportunity_items.sort(key=lambda x: str(x["created_at"]), reverse=True)
    return {"topics": topics, "posts": post_items[:40], "events": event_items[:30], "opportunities": opportunity_items[:30]}
