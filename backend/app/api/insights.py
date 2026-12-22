"""Profile analytics and the Crosslore news feed. Everything here is computed from existing data."""
import json
from datetime import datetime, timedelta, timezone
from fastapi import APIRouter, Depends
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session
from pydantic import BaseModel, Field
from app.api.deps import get_current_user, get_optional_user
from app.db import get_db
from app.services import plans
from app.models import (
    ConnectionRequest, Endorsement, Event, JobPosting, LearningCourse, Opportunity, Post, PostComment,
    PostReaction, Profile, ProfileExtra, ProfileFollow, ProfileShowcase, ProfileView, Recommendation,
    ReputationEvent, SavedPost, User, ProfessionalActivityMetric,
)

router = APIRouter(prefix="/insights", tags=["insights"])


def _list(raw) -> list:
    try:
        value = json.loads(raw or "[]")
        return value if isinstance(value, list) else []
    except (TypeError, ValueError):
        return []


def _count(db: Session, statement) -> int:
    return int(db.scalar(statement) or 0)


def _aware(value: datetime) -> datetime:
    return value if value.tzinfo else value.replace(tzinfo=timezone.utc)


def completeness(db: Session, user: User) -> dict:
    """Weighted checklist; every missing item says where to fix it."""
    profile = user.profile
    show = db.scalar(select(ProfileShowcase).where(ProfileShowcase.user_id == user.id))
    extra = db.scalar(select(ProfileExtra).where(ProfileExtra.user_id == user.id))
    posts = _count(db, select(func.count(Post.id)).where(Post.author_id == user.id))
    links = _count(db, select(func.count(ConnectionRequest.id)).where(
        ConnectionRequest.status == "accepted", or_(ConnectionRequest.sender_id == user.id, ConnectionRequest.receiver_id == user.id)))
    p = profile
    checks = [
        ("Add a headline", 10, bool(p and len(p.headline.strip()) >= 10), "/profile/edit"),
        ("Write an About section (80+ characters)", 12, bool(p and len(p.about.strip()) >= 80), "/profile/edit"),
        ("Choose your industry and role", 8, bool(p and p.industry and p.role), "/profile/edit"),
        ("Add your location", 5, bool(p and p.location), "/profile/edit"),
        ("List at least 5 skills", 12, bool(p and len(_list(p.skills)) >= 5), "/profile/edit"),
        ("Add 3 or more interests", 6, bool(p and len(_list(p.interests)) >= 3), "/profile/edit"),
        ("Say what you want from Crosslore", 6, bool(p and _list(p.collaboration_goals)), "/profile/edit"),
        ("Add work experience", 12, bool(show and _list(show.experience)), "/profile/edit"),
        ("Add education", 7, bool(show and _list(show.education)), "/profile/edit"),
        ("Show a project or service", 8, bool(show and (_list(show.portfolio) or _list(show.services))), "/profile/edit"),
        ("Add a link or website", 4, bool((show and _list(show.links)) or (extra and extra.website)), "/profile/edit"),
        ("Make your first connection", 5, links > 0, "/discover"),
        ("Share your first post", 5, posts > 0, "/"),
    ]
    score = sum(w for _, w, done, _ in checks if done)
    level = "All-star" if score >= 90 else "Strong" if score >= 70 else "Growing" if score >= 40 else "Getting started"
    return {
        "score": score, "level": level,
        "items": [{"label": label, "weight": w, "done": done, "href": href} for label, w, done, href in checks],
    }


@router.get("/profile")
def profile_insights(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    now = datetime.now(timezone.utc)
    d7, d30, d60 = now - timedelta(days=7), now - timedelta(days=30), now - timedelta(days=60)
    views = db.scalars(select(ProfileView).where(ProfileView.profile_user_id == user.id, ProfileView.created_at >= d60)).all()
    in_30 = [v for v in views if _aware(v.created_at) >= d30]
    prev_30 = len(views) - len(in_30)
    series = {(now - timedelta(days=i)).date().isoformat(): 0 for i in range(29, -1, -1)}
    for v in in_30:
        key = _aware(v.created_at).date().isoformat()
        if key in series:
            series[key] += 1
    viewer_ids = {v.viewer_id for v in in_30}
    industries: dict[str, int] = {}
    roles: dict[str, int] = {}
    if viewer_ids:
        for prof in db.scalars(select(Profile).where(Profile.user_id.in_(viewer_ids))).all():
            if prof.industry:
                industries[prof.industry] = industries.get(prof.industry, 0) + 1
            if prof.role:
                roles[prof.role] = roles.get(prof.role, 0) + 1
    post_ids = list(db.scalars(select(Post.id).where(Post.author_id == user.id)).all())
    reactions = _count(db, select(func.count(PostReaction.id)).where(PostReaction.post_id.in_(post_ids))) if post_ids else 0
    comments = _count(db, select(func.count(PostComment.id)).where(PostComment.post_id.in_(post_ids), PostComment.author_id != user.id)) if post_ids else 0
    saves = _count(db, select(func.count(SavedPost.id)).where(SavedPost.post_id.in_(post_ids))) if post_ids else 0
    top_posts = []
    for pid in post_ids:
        r = _count(db, select(func.count(PostReaction.id)).where(PostReaction.post_id == pid))
        c = _count(db, select(func.count(PostComment.id)).where(PostComment.post_id == pid))
        post = db.get(Post, pid)
        top_posts.append({"id": pid, "excerpt": (post.body or "")[:110], "reactions": r, "comments": c, "score": r + 2 * c})
    top_posts = sorted(top_posts, key=lambda x: x["score"], reverse=True)[:3]
    accepted = ConnectionRequest.status == "accepted"
    mine = or_(ConnectionRequest.sender_id == user.id, ConnectionRequest.receiver_id == user.id)
    connections = _count(db, select(func.count(ConnectionRequest.id)).where(accepted, mine))
    new_connections = _count(db, select(func.count(ConnectionRequest.id)).where(accepted, mine, ConnectionRequest.created_at >= d30))
    pending = _count(db, select(func.count(ConnectionRequest.id)).where(ConnectionRequest.receiver_id == user.id, ConnectionRequest.status == "pending"))
    profile = user.profile
    skills = _list(profile.skills) if profile else []
    endorsed: dict[str, int] = {}
    for e in db.scalars(select(Endorsement).where(Endorsement.profile_user_id == user.id)).all():
        endorsed[e.skill] = endorsed.get(e.skill, 0) + 1
    recent_viewers = []
    for v in sorted(in_30, key=lambda x: x.created_at, reverse=True)[:8]:
        prof = db.scalar(select(Profile).where(Profile.user_id == v.viewer_id))
        recent_viewers.append({"viewer_id": v.viewer_id, "name": prof.display_name if prof else "Crosslore member", "headline": prof.headline if prof else "", "viewed_at": v.created_at})
    reputation = int(db.scalar(select(func.coalesce(func.sum(ReputationEvent.points), 0)).where(ReputationEvent.user_id == user.id)) or 0)
    comp = completeness(db, user)
    tips = [i["label"] for i in comp["items"] if not i["done"]][:3]
    return {
        "completeness": comp,
        "views": {"total": _count(db, select(func.count(ProfileView.id)).where(ProfileView.profile_user_id == user.id)),
                   "last_7_days": sum(1 for v in in_30 if _aware(v.created_at) >= d7), "last_30_days": len(in_30),
                   "previous_30_days": prev_30, "daily": [{"date": k, "views": n} for k, n in series.items()]},
        "audience": {"industries": sorted(({"name": k, "count": n} for k, n in industries.items()), key=lambda x: -x["count"])[:5],
                      "roles": sorted(({"name": k, "count": n} for k, n in roles.items()), key=lambda x: -x["count"])[:5]},
        "network": {"connections": connections, "new_this_month": new_connections, "pending_requests": pending,
                    "followers": _count(db, select(func.count(ProfileFollow.id)).where(ProfileFollow.followed_id == user.id)),
                    "following": _count(db, select(func.count(ProfileFollow.id)).where(ProfileFollow.follower_id == user.id))},
        "content": {"posts": len(post_ids), "reactions": reactions, "comments": comments, "saves": saves, "top_posts": top_posts},
        "credibility": {"skills": len(skills), "endorsements": sum(endorsed.values()),
                         "top_endorsed": sorted(({"skill": k, "count": n} for k, n in endorsed.items()), key=lambda x: -x["count"])[:5],
                         "recommendations": _count(db, select(func.count(Recommendation.id)).where(Recommendation.recipient_id == user.id, Recommendation.status == "approved")),
                         "reputation_points": reputation},
        "recent_viewers": recent_viewers[:plans.limit(db, user.id, "viewers_shown")],
        "hidden_viewers": max(0, len(recent_viewers) - plans.limit(db, user.id, "viewers_shown")),
        "next_steps": tips,
    }


# What other professional platforms offer, and where Crosslore stands. Written as general product trends.
FEATURE_TRACKER = [
    {"feature": "Skills-based profiles", "seen_on": "Most professional networks", "status": "live", "note": "Skills, endorsements and structured experience on every profile."},
    {"feature": "Verified credentials and trust badges", "seen_on": "Professional and freelance platforms", "status": "live", "note": "Trust & verification page with verified status on profiles."},
    {"feature": "Newsletters and long-form articles", "seen_on": "Professional networks", "status": "live", "note": "Articles and newsletters on company pages."},
    {"feature": "Company pages and job postings", "seen_on": "Professional networks and job boards", "status": "live", "note": "Company pages, Jobs page, applications and shortlists."},
    {"feature": "Learning marketplace", "seen_on": "Learning platforms and professional networks", "status": "live", "note": "Crosslore Learn with providers, courses and communities."},
    {"feature": "Profile analytics", "seen_on": "Most professional networks", "status": "live", "note": "Views, audience, engagement and completeness in one place."},
    {"feature": "AI-assisted introductions and matching", "seen_on": "Newer professional platforms", "status": "live", "note": "Connect finds people across fields and drafts the first message."},
    {"feature": "Cross-industry matching", "seen_on": "Rare on established platforms", "status": "live", "note": "Crosslore's focus: people outside your own industry."},
    {"feature": "Resume builder", "seen_on": "Job platforms", "status": "live", "note": "Build a resume from your profile."},
    {"feature": "Video and live events", "seen_on": "Professional networks", "status": "partial", "note": "Meetings and events exist; hosted live streams are not built yet."},
    {"feature": "Mentor matching with scheduling", "seen_on": "Mentoring platforms", "status": "partial", "note": "Mentorship requests exist; scheduled sessions are planned."},
    {"feature": "Shared project rooms", "seen_on": "Collaboration tools", "status": "partial", "note": "Project tasks and join requests exist; rooms with files and chat are planned."},
    {"feature": "Email digests and job alerts", "seen_on": "Most professional networks", "status": "planned", "note": "Weekly summaries and match alerts are on the roadmap."},
    {"feature": "Mobile apps", "seen_on": "All major networks", "status": "planned", "note": "The site works on phones; native apps are not planned yet."},
]

TRENDS = [
    {"title": "Skills over job titles", "body": "Employers and platforms increasingly match people by what they can do, not where they have worked. Crosslore's skills and portfolio sections are built for this."},
    {"title": "AI that helps you start the conversation", "body": "Drafting introductions, profile summaries and career plans is becoming standard. Use it as a first draft, then make it your own."},
    {"title": "Verified, portable credentials", "body": "Certificates and identity checks are moving onto profiles so claims can be trusted at a glance."},
    {"title": "Short video and newsletters", "body": "Creators and companies are mixing quick video, posts and email newsletters to build an audience beyond their network."},
    {"title": "Cross-field collaboration", "body": "Teams that mix design, technology, business and the arts keep appearing in new ventures. That is the gap Crosslore is built to close."},
]



class ActivityMetricIn(BaseModel):
    activity_type: str = Field(pattern="^(website|call|call_session)$")
    duration_seconds: int = Field(ge=1, le=120)
    section: str = Field(default="", max_length=60)


@router.post("/activity")
def record_activity(payload: ActivityMetricIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    row = ProfessionalActivityMetric(user_id=user.id, activity_type=payload.activity_type,
        duration_seconds=payload.duration_seconds, section=payload.section.strip().lower()[:60])
    db.add(row)
    db.commit()
    return {"recorded": True}


@router.get("/activity")
def activity_insights(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    now = datetime.now(timezone.utc)
    rows = db.scalars(select(ProfessionalActivityMetric).where(ProfessionalActivityMetric.user_id == user.id)).all()
    def totals(days):
        chosen = rows if days is None else [r for r in rows if _aware(r.created_at) >= now - timedelta(days=days)]
        web = sum(r.duration_seconds for r in chosen if r.activity_type == "website")
        calls = sum(r.duration_seconds for r in chosen if r.activity_type == "call")
        return web, calls, chosen
    web7, call7, _ = totals(7)
    web30, call30, recent = totals(30)
    weball, callall, _ = totals(None)
    sections = {}
    for row in recent:
        if row.activity_type == "website":
            key = row.section or "Other"
            sections[key] = sections.get(key, 0) + row.duration_seconds
    return {"website_seconds_7d": web7, "website_seconds_30d": web30, "website_seconds_total": weball,
        "call_seconds_7d": call7, "call_seconds_30d": call30, "call_seconds_total": callall,
        "call_sessions_30d": sum(1 for r in recent if r.activity_type == "call_session"),
        "sections_30d": [{"name": k, "seconds": v} for k, v in sorted(sections.items(), key=lambda x: -x[1])[:8]],
        "tracked_since": min((_aware(r.created_at) for r in rows), default=None)}


@router.get("/news")
def news(user: User | None = Depends(get_optional_user), db: Session = Depends(get_db)):
    now = datetime.now(timezone.utc)
    week = now - timedelta(days=7)
    items: list[dict] = []
    members = _count(db, select(func.count(User.id)))
    new_members = _count(db, select(func.count(User.id)).where(User.created_at >= week))
    if members:
        items.append({"kind": "community", "title": f"{members} people are on Crosslore" + (f", {new_members} joined this week" if new_members else ""),
                      "body": "Find someone outside your field and start a conversation.", "href": "/discover", "at": now.isoformat()})
    for job in db.scalars(select(JobPosting).where(JobPosting.is_active.is_(True)).order_by(JobPosting.created_at.desc()).limit(3)).all():
        items.append({"kind": "jobs", "title": f"{job.title} at {job.company}", "body": f"{job.employment_type} · {job.workplace_type} · {job.location}".strip(" ·"), "href": "/jobs", "at": job.created_at.isoformat()})
    for opp in db.scalars(select(Opportunity).order_by(Opportunity.created_at.desc()).limit(3)).all():
        items.append({"kind": "opportunities", "title": opp.title, "body": f"{opp.opportunity_type} · {opp.organizer or opp.category}", "href": "/opportunities", "at": opp.created_at.isoformat()})
    for course in db.scalars(select(LearningCourse).where(LearningCourse.status == "approved").order_by(LearningCourse.created_at.desc()).limit(3)).all():
        items.append({"kind": "learn", "title": f"New course: {course.title}", "body": f"{course.category} · {course.level}", "href": "/learn", "at": course.created_at.isoformat()})
    for ev in db.scalars(select(Event).order_by(Event.created_at.desc()).limit(3)).all():
        items.append({"kind": "events", "title": ev.title, "body": f"{ev.topic} · {ev.location} · {ev.starts_at}".strip(" ·"), "href": "/hub", "at": ev.created_at.isoformat()})
    popular = db.execute(select(Post.id, Post.body, Post.topic, Post.created_at, func.count(PostReaction.id).label("n"))
                         .outerjoin(PostReaction, PostReaction.post_id == Post.id).where(Post.created_at >= now - timedelta(days=14))
                         .group_by(Post.id).order_by(func.count(PostReaction.id).desc(), Post.created_at.desc()).limit(3)).all()
    for row in popular:
        items.append({"kind": "posts", "title": (row.body or "")[:90], "body": f"{row.topic or 'General'} · {row.n} appreciations", "href": "/", "at": row.created_at.isoformat()})
    items.sort(key=lambda x: x["at"], reverse=True)
    return {"updates": items, "trends": TRENDS, "tracker": FEATURE_TRACKER}


@router.get("/why")
def why_suggested(profile_ids: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Plain-language reasons Crosslore thinks two people should talk. Ids are profile ids, comma separated (max 30)."""
    me = user.profile
    ids = [int(x) for x in profile_ids.split(",") if x.strip().isdigit()][:30]
    mine_skills = {s.lower(): s for s in _list(me.skills)} if me else {}
    mine_interests = {s.lower(): s for s in _list(me.interests)} if me else {}
    out: dict[int, dict] = {}
    for p in db.scalars(select(Profile).where(Profile.id.in_(ids))).all() if ids else []:
        reasons: list[dict] = []
        theirs = {s.lower(): s for s in _list(p.skills)}
        shared = [theirs[k] for k in theirs if k in mine_skills]
        if shared:
            reasons.append({"kind": "skills", "text": "You both know " + ", ".join(shared[:3])})
        teach = [theirs[k] for k in theirs if k in mine_interests and k not in mine_skills]
        if teach:
            reasons.append({"kind": "learn", "text": "They know " + ", ".join(teach[:3]) + ", which is on your interests list"})
        learn = [mine_skills[k] for k in mine_skills if k in {s.lower() for s in _list(p.interests)} and k not in theirs]
        if learn:
            reasons.append({"kind": "teach", "text": "You could help with " + ", ".join(learn[:3]) + ", which they are interested in"})
        common = [mine_interests[k] for k in mine_interests if k in {s.lower() for s in _list(p.interests)}]
        if common:
            reasons.append({"kind": "interests", "text": "Shared interests: " + ", ".join(common[:3])})
        cross = bool(me and p.industry and me.industry and p.industry.lower() != me.industry.lower())
        if cross:
            reasons.append({"kind": "cross", "text": f"Different field: they work in {p.industry}, you work in {me.industry}. A fresh perspective."})
        if me and p.location and me.location and p.location.split(",")[0].strip().lower() == me.location.split(",")[0].strip().lower():
            reasons.append({"kind": "place", "text": f"You are both in {p.location.split(',')[0].strip()}"})
        goals = [g for g in _list(p.collaboration_goals)]
        if goals:
            reasons.append({"kind": "goals", "text": "Looking for: " + ", ".join(goals[:2])})
        out[p.id] = {"reasons": reasons[:4], "cross_industry": cross}
    return out
