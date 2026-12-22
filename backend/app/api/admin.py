"""Founder/admin tools: launch readiness, usage metrics, report review and content removal.
Access is limited to the account emails listed in ADMIN_EMAILS."""
from datetime import datetime, timedelta, timezone
from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.orm import Session
from app.api.deps import get_current_user
from app.core.config import settings
from app.db import get_db
from app.models import (AskPost, AskReply, ConnectionRequest, InvestorInquiry, Message, ModerationLog, Notification, Post, Profile, Report,
                        ReportAction, RoomMessage, User, ProgressStory)
from app.services.email import send_email

router = APIRouter(prefix="/admin", tags=["admin"])


def is_admin(user: User) -> bool:
    return user.email.lower() in {x.strip().lower() for x in settings.admin_emails.split(",") if x.strip()}


def require_admin(user: User = Depends(get_current_user)) -> User:
    if not is_admin(user):
        raise HTTPException(403, "Admin access only.")
    return user


def _name(db: Session, uid: int | None) -> str:
    p = db.scalar(select(Profile).where(Profile.user_id == uid)) if uid else None
    return p.display_name if p else "Member"


def _log(db: Session, admin: User, action: str, ttype: str, tid: int, note: str = ""):
    db.add(ModerationLog(admin_id=admin.id, action=action, target_type=ttype, target_id=tid, note=note[:500]))


@router.get("/me")
def me(user: User = Depends(get_current_user)):
    return {"is_admin": is_admin(user)}


@router.get("/overview")
def overview(_: User = Depends(require_admin), db: Session = Depends(get_db)):
    now = datetime.now(timezone.utc)
    week, month = now - timedelta(days=7), now - timedelta(days=30)

    def count(stmt) -> int:
        return int(db.scalar(stmt) or 0)

    signups = db.scalars(select(User.created_at).where(User.created_at >= now - timedelta(days=14))).all()
    per_day: dict[str, int] = {}
    for i in range(13, -1, -1):
        per_day[(now - timedelta(days=i)).strftime("%d %b")] = 0
    for c in signups:
        key = (c if c.tzinfo else c.replace(tzinfo=timezone.utc)).strftime("%d %b")
        if key in per_day:
            per_day[key] += 1

    active: set[int] = set()
    for col, ts in ((Post.author_id, Post.created_at), (Message.sender_id, Message.created_at), (ConnectionRequest.sender_id, ConnectionRequest.created_at),
                    (AskPost.user_id, AskPost.created_at), (AskReply.user_id, AskReply.created_at), (RoomMessage.user_id, RoomMessage.created_at)):
        active.update(db.scalars(select(col).where(ts >= week)).all())
    ever = set(db.scalars(select(Post.author_id)).all()) | set(db.scalars(select(Message.sender_id)).all()) | set(db.scalars(select(ConnectionRequest.sender_id)).all())
    total = count(select(func.count(User.id)))
    handled = select(ReportAction.report_id)
    db_url = settings.database_url
    checks = [
        {"key": "database", "ok": not db_url.startswith("sqlite"), "label": "Database is Postgres (data survives restarts)", "detail": "Currently SQLite: data on a host like Render is lost on redeploy. Set DATABASE_URL to a Postgres database." if db_url.startswith("sqlite") else "Postgres in use."},
        {"key": "jwt", "ok": settings.jwt_secret != "change-this-development-secret-before-deploying" and len(settings.jwt_secret) >= 32, "label": "Strong JWT secret set", "detail": "Set JWT_SECRET to a random string of 32+ characters."},
        {"key": "smtp", "ok": bool(settings.smtp_host), "label": "Email (SMTP) configured", "detail": "Needed for verification, password reset, alerts and digests. Set SMTP_HOST, SMTP_USER, SMTP_PASSWORD, SMTP_FROM."},
        {"key": "google", "ok": bool(settings.google_client_id), "label": "Google sign-in configured", "detail": "Set GOOGLE_CLIENT_ID to show Continue with Google."},
        {"key": "digest", "ok": bool(settings.digest_secret), "label": "Scheduled digests enabled", "detail": "Set DIGEST_SECRET and call POST /engage/digest/run daily from a scheduler."},
        {"key": "frontend", "ok": settings.frontend_url.startswith("https://"), "label": "FRONTEND_URL uses https", "detail": "Set FRONTEND_URL to your live site so emailed links and CORS work."},
        {"key": "ai", "ok": bool(settings.gemini_api_key), "label": "AI assistant key set", "detail": "Set GEMINI_API_KEY for AI matching and drafting."},
        {"key": "admin", "ok": bool(settings.admin_secret), "label": "Investor enquiry read key set", "detail": "Optional. Set ADMIN_SECRET to read investor enquiries by API; the Admin page already shows them."},
    ]
    return {
        "metrics": {"members": total, "new_7d": count(select(func.count(User.id)).where(User.created_at >= week)), "new_30d": count(select(func.count(User.id)).where(User.created_at >= month)),
                    "active_7d": len(active), "active_share": round(100 * len(active) / total) if total else 0, "ever_active": len(ever),
                    "connections": count(select(func.count(ConnectionRequest.id)).where(ConnectionRequest.status == "accepted")),
                    "messages_7d": count(select(func.count(Message.id)).where(Message.created_at >= week)), "posts_7d": count(select(func.count(Post.id)).where(Post.created_at >= week)),
                    "open_reports": count(select(func.count(Report.id)).where(Report.id.not_in(handled))), "inquiries": count(select(func.count(InvestorInquiry.id)))},
        "signups_14d": [{"day": k, "count": v} for k, v in per_day.items()],
        "definitions": {"active_7d": "Members who posted, messaged, sent a connection request, or asked/replied/chatted in a room in the last 7 days."},
        "checks": checks,
    }


@router.post("/test-email")
def test_email(admin: User = Depends(require_admin)):
    ok = send_email(admin.email, "Crosslore test email", "If you can read this, email delivery from Crosslore is working.")
    return {"sent": ok, "to": admin.email, "message": "Test email sent. Check your inbox." if ok else "Email was not sent. SMTP is not configured or the provider rejected the login."}


@router.get("/reports")
def reports(status: str = Query("open", pattern="^(open|handled|all)$"), _: User = Depends(require_admin), db: Session = Depends(get_db)):
    stmt = select(Report).order_by(Report.id.desc()).limit(200)
    out = []
    for r in db.scalars(stmt).all():
        act = db.get(ReportAction, r.id)
        if (status == "open" and act) or (status == "handled" and not act):
            continue
        target = db.get(User, r.reported_user_id)
        out.append({"id": r.id, "reason": r.reason, "details": r.details, "created_at": r.created_at, "reporter": _name(db, r.reporter_id),
                    "reported": {"user_id": r.reported_user_id, "name": _name(db, r.reported_user_id), "suspended": bool(target and not target.is_active),
                                 "other_reports": int(db.scalar(select(func.count(Report.id)).where(Report.reported_user_id == r.reported_user_id)) or 0)},
                    "action": {"status": act.status, "note": act.note, "at": act.handled_at} if act else None})
    return out


class Resolve(BaseModel):
    action: str = Field(pattern="^(dismiss|warn|suspend)$")
    note: str = Field(default="", max_length=500)


@router.post("/reports/{report_id}/resolve")
def resolve(report_id: int, body: Resolve, admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    r = db.get(Report, report_id)
    if not r:
        raise HTTPException(404, "Report not found.")
    if db.get(ReportAction, report_id):
        raise HTTPException(409, "This report has already been handled.")
    target = db.get(User, r.reported_user_id)
    if body.action == "suspend":
        if not target:
            raise HTTPException(404, "User no longer exists.")
        if is_admin(target):
            raise HTTPException(422, "Admin accounts cannot be suspended here.")
        target.is_active = False
    if body.action == "warn" and target:
        db.add(Notification(user_id=target.id, kind="safety", message="A report about your conduct was reviewed. Please follow the Crosslore community guidelines."))
    status = {"dismiss": "dismissed", "warn": "warned", "suspend": "suspended"}[body.action]
    db.add(ReportAction(report_id=report_id, status=status, note=body.note.strip(), handled_by=admin.id))
    _log(db, admin, body.action, "report", report_id, body.note)
    db.commit()
    return {"id": report_id, "status": status}


@router.get("/users")
def users(q: str = Query("", max_length=80), _: User = Depends(require_admin), db: Session = Depends(get_db)):
    stmt = select(User, Profile).join(Profile, Profile.user_id == User.id, isouter=True).order_by(User.id.desc()).limit(50)
    if q.strip():
        t = f"%{q.strip()}%"
        stmt = stmt.where((User.email.ilike(t)) | (Profile.display_name.ilike(t)))
    return [{"user_id": u.id, "email": u.email, "name": p.display_name if p else "", "joined": u.created_at, "suspended": not u.is_active} for u, p in db.execute(stmt).all()]


@router.post("/users/{user_id}/status")
def set_user_status(user_id: int, active: bool = Query(...), admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    u = db.get(User, user_id)
    if not u:
        raise HTTPException(404, "User not found.")
    if not active and is_admin(u):
        raise HTTPException(422, "Admin accounts cannot be suspended here.")
    u.is_active = active
    _log(db, admin, "reinstate" if active else "suspend", "user", user_id)
    db.commit()
    return {"user_id": user_id, "suspended": not active}


@router.get("/posts")
def posts(q: str = Query("", max_length=80), _: User = Depends(require_admin), db: Session = Depends(get_db)):
    stmt = select(Post).order_by(Post.id.desc()).limit(40)
    if q.strip():
        stmt = stmt.where(Post.body.ilike(f"%{q.strip()}%"))
    return [{"id": p.id, "author": _name(db, p.author_id), "author_id": p.author_id, "body": p.body[:400], "created_at": p.created_at} for p in db.scalars(stmt).all()]


@router.delete("/posts/{post_id}")
def remove_post(post_id: int, note: str = Query("", max_length=500), admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    p = db.get(Post, post_id)
    if not p:
        raise HTTPException(404, "Post not found.")
    _log(db, admin, "remove_post", "post", post_id, note or p.body[:120])
    db.delete(p)
    db.commit()
    return {"removed": post_id}


@router.get("/stories")
def progress_stories(q: str = Query("", max_length=80), _: User = Depends(require_admin), db: Session = Depends(get_db)):
    stmt = select(ProgressStory).order_by(ProgressStory.id.desc()).limit(100)
    if q.strip():
        term = f"%{q.strip()}%"
        stmt = stmt.where(or_(ProgressStory.title.ilike(term), ProgressStory.body.ilike(term)))
    rows = db.scalars(stmt).all()
    return [{"id": row.id, "author": _name(db, row.author_id), "author_id": row.author_id,
             "title": row.title, "body": row.body[:600], "milestone": row.milestone,
             "visibility": row.visibility, "created_at": row.created_at} for row in rows]


@router.delete("/stories/{story_id}")
def remove_progress_story(story_id: int, note: str = Query("", max_length=500), admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    row = db.get(ProgressStory, story_id)
    if not row:
        raise HTTPException(404, "Progress story not found.")
    _log(db, admin, "remove_story", "progress_story", story_id, note or row.title[:120])
    db.delete(row)
    db.commit()
    return {"status": "removed", "message": "Progress story removed."}


@router.get("/inquiries")
def inquiries(_: User = Depends(require_admin), db: Session = Depends(get_db)):
    return [{"id": r.id, "name": r.name, "email": r.email, "organisation": r.organisation, "message": r.message, "created_at": r.created_at}
            for r in db.scalars(select(InvestorInquiry).order_by(InvestorInquiry.id.desc()).limit(200)).all()]


@router.get("/log")
def log(_: User = Depends(require_admin), db: Session = Depends(get_db)):
    return [{"id": l.id, "admin": _name(db, l.admin_id), "action": l.action, "target": f"{l.target_type} {l.target_id}", "note": l.note, "at": l.created_at}
            for l in db.scalars(select(ModerationLog).order_by(ModerationLog.id.desc()).limit(100)).all()]


# ---------------------------------------------------------------- retention

def _activity_days(db: Session, since: datetime) -> dict[int, set]:
    """user_id -> set of UTC dates on which they did something. Time spent in the app counts, and so does posting, messaging or connecting."""
    from app.models import ProfessionalActivityMetric
    days: dict[int, set] = {}
    sources = ((ProfessionalActivityMetric.user_id, ProfessionalActivityMetric.created_at), (Post.author_id, Post.created_at),
               (Message.sender_id, Message.created_at), (ConnectionRequest.sender_id, ConnectionRequest.created_at))
    for col, ts in sources:
        for uid, at in db.execute(select(col, ts).where(ts >= since)).all():
            days.setdefault(uid, set()).add((at if at.tzinfo else at.replace(tzinfo=timezone.utc)).astimezone(timezone.utc).date())
    return days


@router.get("/retention")
def retention(weeks: int = Query(8, ge=2, le=12), _: User = Depends(require_admin), db: Session = Depends(get_db)):
    now = datetime.now(timezone.utc)
    today = now.date()
    this_monday = today - timedelta(days=today.weekday())
    first_monday = this_monday - timedelta(weeks=weeks - 1)
    since = datetime.combine(first_monday, datetime.min.time(), tzinfo=timezone.utc)
    days = _activity_days(db, since - timedelta(days=1))

    def active_between(uid: int, start, end) -> bool:
        return any(start <= d <= end for d in days.get(uid, ()))

    cohorts = []
    users = db.execute(select(User.id, User.created_at).where(User.created_at >= since)).all()
    by_week: dict = {}
    for uid, created in users:
        c = (created if created.tzinfo else created.replace(tzinfo=timezone.utc)).astimezone(timezone.utc).date()
        by_week.setdefault(c - timedelta(days=c.weekday()), []).append(uid)
    for i in range(weeks):
        start = first_monday + timedelta(weeks=i)
        members = by_week.get(start, [])
        elapsed = (this_monday - start).days // 7  # whole weeks since the cohort week
        row = []
        for k in range(elapsed + 1):
            ws, we = start + timedelta(weeks=k), start + timedelta(weeks=k, days=6)
            n = sum(1 for uid in members if active_between(uid, ws, we))
            row.append({"week": k, "active": n, "pct": round(100 * n / len(members)) if members else None, "partial": ws == this_monday})
        cohorts.append({"start": start.isoformat(), "label": start.strftime("%d %b"), "size": len(members), "weeks": row})

    def distinct_active(span: int) -> int:
        lo = today - timedelta(days=span - 1)
        return sum(1 for ds in days.values() if any(d >= lo for d in ds))

    total = int(db.scalar(select(func.count(User.id))) or 0)
    dau, wau, mau = distinct_active(1), distinct_active(7), distinct_active(30)
    return {"as_of": now.isoformat(), "total_members": total, "dau": dau, "wau": wau, "mau": mau, "stickiness": round(100 * dau / mau) if mau else None,
            "cohorts": cohorts,
            "definition": "A member counts as active on a day if they spent time in the app, posted, sent a message or sent a connection request. Retention is the share of each sign-up week's cohort that was active in each later week. The current week is partial."}
