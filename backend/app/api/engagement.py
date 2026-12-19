import json
from fastapi import APIRouter, Body, Depends, HTTPException, Request
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session
from app.api.deps import get_current_user
from app.core import ratelimit
from app.core.config import settings
from app.db import get_db
from app.models import (Block, MatchFeedback, Notification, Post, PostComment, PostReaction, Profile, ProfileMeta,
                        Project, ProjectJoinRequest, PostReactionChoice, Referral, SavedPost, User)
from app.services.extras import MEMBER_TYPES, extras_for, invite_code_for
from app.services.feed import author_names, serialize_posts
from app.services.reputation import award_points

router = APIRouter(tags=["engagement"])


def _name(db: Session, user_id: int) -> str:
    profile = db.scalar(select(Profile).where(Profile.user_id == user_id))
    return profile.display_name if profile and profile.display_name else "A Crosslore member"


def _clean_list(value, limit: int = 20, size: int = 60) -> list[str]:
    if not isinstance(value, list):
        raise HTTPException(422, "Expected a list")
    out: list[str] = []
    for entry in value[:limit]:
        text = str(entry).strip()[:size]
        if text and text.lower() not in {x.lower() for x in out}:
            out.append(text)
    return out


# ---------- posts: reactions, comments, saves ----------

POST_REACTIONS = {"like": "Like", "celebrate": "Celebrate", "support": "Support", "love": "Love", "insightful": "Insightful", "curious": "Curious"}

@router.post("/posts/{post_id}/react")
def toggle_reaction(post_id: int, payload: dict = Body(default={}), user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    post = db.get(Post, post_id)
    if not post:
        raise HTTPException(404, "Post not found")
    reaction = str(payload.get("reaction", "like")).lower().strip()
    if reaction not in POST_REACTIONS:
        raise HTTPException(422, "Choose a valid reaction.")
    ratelimit.check(f"post-reaction:{user.id}", 120, 3600)
    existing = db.scalar(select(PostReactionChoice).where(PostReactionChoice.post_id == post_id, PostReactionChoice.user_id == user.id))
    legacy = db.scalar(select(PostReaction).where(PostReaction.post_id == post_id, PostReaction.user_id == user.id))
    if existing and existing.reaction == reaction:
        db.delete(existing)
        if legacy: db.delete(legacy)
        my_reaction = None
    else:
        if existing:
            existing.reaction = reaction
        else:
            db.add(PostReactionChoice(post_id=post_id, user_id=user.id, reaction=reaction))
        if legacy: db.delete(legacy)
        my_reaction = reaction
        if post.author_id != user.id:
            db.add(Notification(user_id=post.author_id, kind="reaction", message=f"{_name(db, user.id)} reacted {POST_REACTIONS[reaction].lower()} to your post."))
    db.commit()
    counts = {key: 0 for key in POST_REACTIONS}
    for key, count in db.execute(select(PostReactionChoice.reaction, func.count()).where(PostReactionChoice.post_id == post_id).group_by(PostReactionChoice.reaction)).all():
        if key in counts: counts[key] = count
    legacy_count = db.scalar(select(func.count()).select_from(PostReaction).where(PostReaction.post_id == post_id)) or 0
    counts["like"] += legacy_count
    return {"my_reaction": my_reaction, "reactions": counts, "likes": sum(counts.values()), "liked": my_reaction is not None}


@router.post("/posts/{post_id}/save")
def toggle_save(post_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    if not db.get(Post, post_id):
        raise HTTPException(404, "Post not found")
    existing = db.scalar(select(SavedPost).where(SavedPost.post_id == post_id, SavedPost.user_id == user.id))
    if existing:
        db.delete(existing)
        saved = False
    else:
        db.add(SavedPost(post_id=post_id, user_id=user.id))
        saved = True
    db.commit()
    return {"saved": saved}


@router.get("/posts/saved")
def saved_posts(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = db.scalars(select(Post).join(SavedPost, SavedPost.post_id == Post.id).where(SavedPost.user_id == user.id).order_by(SavedPost.created_at.desc()).limit(100)).all()
    return serialize_posts(db, list(rows), user)


@router.get("/posts/{post_id}/comments")
def list_comments(post_id: int, db: Session = Depends(get_db)):
    if not db.get(Post, post_id):
        raise HTTPException(404, "Post not found")
    rows = db.scalars(select(PostComment).where(PostComment.post_id == post_id).order_by(PostComment.created_at.asc()).limit(200)).all()
    authors = author_names(db, [c.author_id for c in rows])
    return [{"id": c.id, "body": c.body, "created_at": c.created_at, "author": authors.get(c.author_id) or {"id": c.author_id, "name": "Crosslore member", "headline": ""}} for c in rows]


@router.post("/posts/{post_id}/comments", status_code=201)
def add_comment(post_id: int, payload: dict = Body(...), user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    post = db.get(Post, post_id)
    if not post:
        raise HTTPException(404, "Post not found")
    ratelimit.check(f"comment:{user.id}", 30, 3600)
    body = str(payload.get("body", "")).strip()
    if not body or len(body) > 1000:
        raise HTTPException(422, "Comment must contain 1–1000 characters")
    comment = PostComment(post_id=post_id, author_id=user.id, body=body)
    db.add(comment)
    if post.author_id != user.id:
        db.add(Notification(user_id=post.author_id, kind="comment", message=f"{_name(db, user.id)} commented on your post."))
    db.commit()
    db.refresh(comment)
    return {"id": comment.id, "body": comment.body, "created_at": comment.created_at, "author": {"id": user.id, "name": _name(db, user.id), "headline": ""}}


# ---------- learner / professional profile data ----------

def _meta_payload(meta: ProfileMeta | None) -> dict:
    if not meta:
        return {"member_type": "professional", "offers": [], "learning": [], "onboarded": False}
    return {"member_type": meta.member_type or "professional", "offers": json.loads(meta.offers or "[]"), "learning": json.loads(meta.learning or "[]"), "onboarded": bool(meta.onboarded)}


@router.get("/profiles/me/meta")
def get_my_meta(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return _meta_payload(db.scalar(select(ProfileMeta).where(ProfileMeta.user_id == user.id)))


@router.put("/profiles/me/meta")
def update_my_meta(payload: dict = Body(...), user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    meta = db.scalar(select(ProfileMeta).where(ProfileMeta.user_id == user.id))
    if not meta:
        meta = ProfileMeta(user_id=user.id)
        db.add(meta)
    if "member_type" in payload:
        member_type = str(payload["member_type"]).strip().lower()
        if member_type not in MEMBER_TYPES:
            raise HTTPException(422, "Choose professional, learner or both")
        meta.member_type = member_type
    if "offers" in payload:
        meta.offers = json.dumps(_clean_list(payload["offers"]), ensure_ascii=False)
    if "learning" in payload:
        meta.learning = json.dumps(_clean_list(payload["learning"]), ensure_ascii=False)
    if "onboarded" in payload:
        meta.onboarded = bool(payload["onboarded"])
    db.commit()
    db.refresh(meta)
    return _meta_payload(meta)


@router.get("/profiles/{profile_id}/extras")
def public_extras(profile_id: int, db: Session = Depends(get_db)):
    profile = db.get(Profile, profile_id)
    if not profile:
        raise HTTPException(404, "Profile not found")
    return extras_for(db, [profile.user_id])[profile.user_id]


@router.get("/profiles/{profile_id}/collaborations")
def public_collaborations(profile_id: int, db: Session = Depends(get_db)):
    """Finished projects a member led or contributed to."""
    profile = db.get(Profile, profile_id)
    if not profile:
        raise HTTPException(404, "Profile not found")
    uid = profile.user_id
    owned = db.scalars(select(Project).where(Project.owner_id == uid, Project.status == "completed")).all()
    joined = db.scalars(select(Project).join(ProjectJoinRequest, ProjectJoinRequest.project_id == Project.id).where(ProjectJoinRequest.user_id == uid, ProjectJoinRequest.status == "accepted", Project.status == "completed")).all()
    result = [{"id": p.id, "title": p.title, "description": p.description[:300], "role": "Led"} for p in owned]
    result += [{"id": p.id, "title": p.title, "description": p.description[:300], "role": "Contributed"} for p in joined]
    return result


# ---------- invites ----------

@router.get("/invites/me")
def my_invite(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    code = invite_code_for(db, user.id)
    db.commit()
    referred = db.scalar(select(func.count()).select_from(Referral).where(Referral.inviter_id == user.id)) or 0
    return {"code": code, "link": f"{settings.frontend_url.rstrip('/')}/login?ref={code}", "referred": referred}


# ---------- match feedback ----------

@router.post("/feedback/match", status_code=201)
def match_feedback(payload: dict = Body(...), user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    try:
        profile_id = int(payload.get("profile_id"))
    except (TypeError, ValueError):
        raise HTTPException(422, "profile_id is required")
    if "helpful" not in payload or not isinstance(payload["helpful"], bool):
        raise HTTPException(422, "helpful must be true or false")
    ratelimit.check(f"feedback:{user.id}", 120, 3600)
    db.add(MatchFeedback(user_id=user.id, profile_id=profile_id, query=str(payload.get("query", ""))[:300], helpful=payload["helpful"]))
    db.commit()
    return {"status": "recorded"}


# ---------- projects: join requests ----------

@router.post("/projects/{project_id}/join", status_code=201)
def request_to_join(project_id: int, payload: dict = Body(default={}), user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    project = db.get(Project, project_id)
    if not project:
        raise HTTPException(404, "Project not found")
    if project.owner_id == user.id:
        raise HTTPException(400, "You own this project")
    if project.status == "completed":
        raise HTTPException(409, "This project is finished and isn't taking new people")
    if db.scalar(select(ProjectJoinRequest.id).where(ProjectJoinRequest.project_id == project_id, ProjectJoinRequest.user_id == user.id)):
        raise HTTPException(409, "You already asked to join this project")
    ratelimit.check(f"join:{user.id}", 20, 3600)
    row = ProjectJoinRequest(project_id=project_id, user_id=user.id, message=str(payload.get("message", "")).strip()[:1000])
    db.add(row)
    db.add(Notification(user_id=project.owner_id, kind="project", message=f"{_name(db, user.id)} asked to join {project.title[:150]}."))
    db.commit()
    db.refresh(row)
    return {"id": row.id, "status": row.status}


@router.get("/projects/{project_id}/requests")
def project_requests(project_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    project = db.get(Project, project_id)
    if not project or project.owner_id != user.id:
        raise HTTPException(404, "Project not found")
    rows = db.scalars(select(ProjectJoinRequest).where(ProjectJoinRequest.project_id == project_id).order_by(ProjectJoinRequest.created_at.desc())).all()
    profiles = {p.user_id: p for p in db.scalars(select(Profile).where(Profile.user_id.in_([r.user_id for r in rows]))).all()} if rows else {}
    return [{"id": r.id, "user_id": r.user_id, "profile_id": profiles[r.user_id].id if r.user_id in profiles else None, "display_name": profiles[r.user_id].display_name if r.user_id in profiles else "Crosslore member", "headline": profiles[r.user_id].headline if r.user_id in profiles else "", "message": r.message, "status": r.status, "created_at": r.created_at} for r in rows]


@router.patch("/projects/requests/{request_id}")
def decide_join(request_id: int, payload: dict = Body(...), user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    row = db.get(ProjectJoinRequest, request_id)
    project = db.get(Project, row.project_id) if row else None
    if not row or not project or project.owner_id != user.id:
        raise HTTPException(404, "Request not found")
    decision = str(payload.get("status", "")).lower()
    if decision not in {"accepted", "declined"}:
        raise HTTPException(422, "Choose accepted or declined")
    if row.status != "pending":
        raise HTTPException(409, "This request has already been handled")
    row.status = decision
    db.add(Notification(user_id=row.user_id, kind="project", message=(f"You're in: {project.title[:200]}." if decision == "accepted" else f"Your request to join {project.title[:180]} wasn't accepted.")))
    db.commit()
    return {"id": row.id, "status": row.status}


@router.patch("/projects/{project_id}")
def update_project_status(project_id: int, payload: dict = Body(...), user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    project = db.get(Project, project_id)
    if not project or project.owner_id != user.id:
        raise HTTPException(404, "Project not found")
    new_status = str(payload.get("status", "")).lower()
    if new_status not in {"open", "in_progress", "completed"}:
        raise HTTPException(422, "Status must be open, in_progress or completed")
    project.status = new_status
    if new_status == "completed":
        award_points(db, user.id, f"project:complete:{project.id}", 10, "Finished a collaboration")
        for member_id in db.scalars(select(ProjectJoinRequest.user_id).where(ProjectJoinRequest.project_id == project_id, ProjectJoinRequest.status == "accepted")).all():
            award_points(db, member_id, f"project:complete:{project.id}", 10, "Finished a collaboration")
    db.commit()
    return {"id": project.id, "status": project.status}


# ---------- safety ----------

@router.delete("/safety/block/{target_id}")
def unblock_user(target_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    existing = db.scalar(select(Block).where(Block.blocker_id == user.id, Block.blocked_id == target_id))
    if existing:
        db.delete(existing)
        db.commit()
    return {"status": "unblocked"}


@router.get("/safety/blocks")
def list_blocks(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    ids = db.scalars(select(Block.blocked_id).where(Block.blocker_id == user.id)).all()
    names = author_names(db, list(ids))
    return [{"user_id": i, "display_name": names.get(i, {}).get("name", "Crosslore member")} for i in ids]
