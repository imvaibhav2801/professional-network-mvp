import re
from sqlalchemy import func, select
from sqlalchemy.orm import Session
from app.models import Block, Post, PostComment, PostReaction, Profile, SavedPost, User

def author_names(db: Session, user_ids: list[int]) -> dict[int, dict]:
    ids = list({int(i) for i in user_ids})
    if not ids:
        return {}
    rows = db.scalars(select(Profile).where(Profile.user_id.in_(ids))).all()
    return {p.user_id: {"id": p.user_id, "profile_id": p.id, "name": p.display_name or "Crosslore member", "headline": p.headline or ""} for p in rows}

def serialize_posts(db: Session, rows: list[Post], user: User | None) -> list[dict]:
    """Posts with author, reaction and comment counts, and the viewer's own state."""
    ids = [p.id for p in rows]
    authors = author_names(db, [p.author_id for p in rows])
    likes = dict(db.execute(select(PostReaction.post_id, func.count()).where(PostReaction.post_id.in_(ids)).group_by(PostReaction.post_id)).all()) if ids else {}
    comments = dict(db.execute(select(PostComment.post_id, func.count()).where(PostComment.post_id.in_(ids)).group_by(PostComment.post_id)).all()) if ids else {}
    liked = set(db.scalars(select(PostReaction.post_id).where(PostReaction.user_id == user.id, PostReaction.post_id.in_(ids))).all()) if user and ids else set()
    saved = set(db.scalars(select(SavedPost.post_id).where(SavedPost.user_id == user.id, SavedPost.post_id.in_(ids))).all()) if user and ids else set()
    hidden: set[int] = set()
    if user:
        hidden = set(db.scalars(select(Block.blocked_id).where(Block.blocker_id == user.id)).all()) | set(db.scalars(select(Block.blocker_id).where(Block.blocked_id == user.id)).all())
    out = []
    for post in rows:
        if post.author_id in hidden:
            continue
        out.append({
            "id": post.id, "body": post.body, "topic": post.topic, "created_at": post.created_at,
            "author": authors.get(post.author_id) or {"id": post.author_id, "name": "Crosslore member", "headline": ""},
            "likes": likes.get(post.id, 0), "comments": comments.get(post.id, 0),
            "liked": post.id in liked, "saved": post.id in saved,
            "tags": list(dict.fromkeys(t.lower() for t in re.findall(r"#([A-Za-z0-9_]{2,40})", post.body)))[:8],
        })
    return out
