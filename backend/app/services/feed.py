import re
from sqlalchemy import func, select
from sqlalchemy.orm import Session
from app.models import Block, Post, PostComment, PostReaction, PostReactionChoice, Profile, SavedPost, User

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
    legacy_liked = set(db.scalars(select(PostReaction.post_id).where(PostReaction.user_id == user.id, PostReaction.post_id.in_(ids))).all()) if user and ids else set()
    choices = db.scalars(select(PostReactionChoice).where(PostReactionChoice.post_id.in_(ids))).all() if ids else []
    reaction_counts: dict[int, dict[str, int]] = {}
    my_reactions: dict[int, str] = {}
    for choice in choices:
        bucket = reaction_counts.setdefault(choice.post_id, {k: 0 for k in ("like", "celebrate", "support", "love", "insightful", "curious")})
        if choice.reaction in bucket: bucket[choice.reaction] += 1
        if user and choice.user_id == user.id: my_reactions[choice.post_id] = choice.reaction
    for post_id in legacy_liked:
        if post_id not in my_reactions: my_reactions[post_id] = "like"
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
            "likes": likes.get(post.id, 0) + sum(reaction_counts.get(post.id, {}).values()), "comments": comments.get(post.id, 0),
            "liked": post.id in my_reactions, "my_reaction": my_reactions.get(post.id), "reactions": {**{k: 0 for k in ("like", "celebrate", "support", "love", "insightful", "curious")}, **reaction_counts.get(post.id, {})}, "saved": post.id in saved,
            "tags": list(dict.fromkeys(t.lower() for t in re.findall(r"#([A-Za-z0-9_]{2,40})", post.body)))[:8],
        })
    return out
