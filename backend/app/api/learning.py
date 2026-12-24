import json
from datetime import datetime, timedelta, timezone
from urllib.parse import parse_qsl, urlencode, urlparse, urlunparse
from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field, ValidationError
from sqlalchemy import select, func
from sqlalchemy.orm import Session
from app.api.deps import get_current_user, get_optional_user
from app.core.config import settings
from app.db import get_db
from app.models import CourseProvider, LearningCourse, CourseCommunity, CourseClick, CoursePartnershipLead, Group, GroupMember, Profile, User

from app.services.textsearch import text_match
router = APIRouter(prefix="/learn", tags=["Crosslore Learn"])

def safe_url(value: str, required: bool = False) -> str:
    value = (value or "").strip()
    if not value and not required:
        return ""
    parsed = urlparse(value)
    if parsed.scheme not in {"http", "https"} or not parsed.netloc:
        raise HTTPException(422, "Please provide a valid http or https URL.")
    return value[:1200]

def with_utm(url: str, course_id: int) -> str:
    """Tag outbound links so providers can see Crosslore as a referral source in their own analytics."""
    parts = urlparse(url)
    query = dict(parse_qsl(parts.query, keep_blank_values=True))
    for key, value in {"utm_source": "crosslore", "utm_medium": "referral", "utm_campaign": "crosslore-learn", "utm_content": f"course-{course_id}"}.items():
        query.setdefault(key, value)
    return urlunparse(parts._replace(query=urlencode(query)))

def admin_allowed(user: User) -> bool:
    allowed = {x.strip().lower() for x in settings.learning_admin_emails.split(",") if x.strip()}
    return bool(user.email and user.email.lower() in allowed)

def provider_json(row):
    return {"id": row.id, "name": row.name, "provider_type": row.provider_type, "description": row.description,
            "website": row.website, "location": row.location, "status": row.status, "reviewer_note": row.reviewer_note}

def course_json(row, provider, db, viewer_id=None):
    links = db.scalars(select(CourseCommunity.group_id).where(CourseCommunity.course_id == row.id)).all()
    return {"id": row.id, "provider_id": provider.id, "provider_name": provider.name, "provider_type": provider.provider_type,
            "title": row.title, "summary": row.summary, "category": row.category, "level": row.level, "format": row.format,
            "price": row.price, "currency": row.currency, "duration": row.duration, "language": row.language,
            "certificate": row.certificate, "purchase_url": row.purchase_url, "image_url": row.image_url,
            "tags": json.loads(row.tags or "[]"), "community_ids": links, "status": row.status, "created_at": row.created_at}

class ProviderInput(BaseModel):
    provider_type: str = Field(pattern="^(independent_instructor|academy|institution|learning_platform|creator)$")
    name: str = Field(min_length=2, max_length=180)
    description: str = Field(min_length=30, max_length=4000)
    website: str = Field(default="", max_length=1000)
    contact_email: str = Field(default="", max_length=255)
    location: str = Field(default="", max_length=180)

class PartnershipInput(BaseModel):
    organisation: str = Field(min_length=2, max_length=180)
    contact_name: str = Field(min_length=2, max_length=160)
    work_email: str = Field(min_length=5, max_length=255, pattern=r"^[^\\s@]+@[^\\s@]+\\.[^\\s@]+$")
    website: str = Field(default="", max_length=1000)
    organisation_type: str = Field(default="learning_platform", max_length=60)
    catalogue_size: str = Field(default="", max_length=60)
    categories: str = Field(default="", max_length=500)
    partnership_goal: str = Field(min_length=20, max_length=3000)

class CourseInput(BaseModel):
    title: str = Field(min_length=4, max_length=220)
    summary: str = Field(min_length=30, max_length=5000)
    category: str = Field(min_length=2, max_length=100)
    level: str = Field(default="All levels", max_length=40)
    format: str = Field(default="online", pattern="^(online|in_person|hybrid)$")
    price: str = Field(default="Free", max_length=60)
    currency: str = Field(default="INR", max_length=8)
    duration: str = Field(default="", max_length=80)
    language: str = Field(default="English", max_length=60)
    certificate: bool = False
    purchase_url: str = Field(min_length=8, max_length=1200)
    image_url: str = Field(default="", max_length=1200)
    tags: list[str] = Field(default_factory=list, max_length=20)
    community_ids: list[int] = Field(default_factory=list, max_length=20)

@router.get("/categories")
def categories(db: Session = Depends(get_db)):
    rows = db.execute(select(LearningCourse.category, func.count(LearningCourse.id)).join(
        CourseProvider, CourseProvider.id == LearningCourse.provider_id
    ).where(LearningCourse.status == "approved", CourseProvider.status == "approved").group_by(LearningCourse.category)).all()
    return [{"name": name, "count": count} for name, count in rows]

@router.get("/communities")
def communities(user: User | None = Depends(get_optional_user), db: Session = Depends(get_db)):
    rows = db.scalars(select(Group).order_by(Group.name.asc()).limit(300)).all()
    eligible = set()
    if user:
        eligible.update(db.scalars(select(GroupMember.group_id).where(GroupMember.user_id == user.id)).all())
        eligible.update(row.id for row in rows if row.owner_id == user.id)
    return [{"id": row.id, "name": row.name, "category": row.category, "can_target": row.id in eligible} for row in rows]

@router.get("/courses")
def discover_courses(q: str | None = Query(default=None, max_length=120), category: str | None = Query(default=None, max_length=100),
                     community_id: int | None = None, user: User | None = Depends(get_optional_user), db: Session = Depends(get_db)):
    stmt = select(LearningCourse, CourseProvider).join(CourseProvider, LearningCourse.provider_id == CourseProvider.id).where(
        LearningCourse.status == "approved", CourseProvider.status == "approved")
    if category:
        stmt = stmt.where(LearningCourse.category == category)
    if community_id:
        stmt = stmt.join(CourseCommunity, CourseCommunity.course_id == LearningCourse.id).where(CourseCommunity.group_id == community_id)
    rows = db.execute(stmt.order_by(LearningCourse.created_at.desc()).limit(150)).all()
    result = [course_json(course, provider, db, user.id if user else None) for course, provider in rows]
    if q:
        result = [x for x in result if text_match(q, " ".join([x["title"], x["summary"], x["category"], x["provider_name"], *x["tags"]]))]
    return result

@router.post("/courses/{course_id}/click")
def track_course_click(course_id: int, source: str = Query(default="learn", max_length=80), user: User | None = Depends(get_optional_user), db: Session = Depends(get_db)):
    row = db.get(LearningCourse, course_id)
    provider = db.get(CourseProvider, row.provider_id) if row else None
    if not row or not provider or row.status != "approved" or provider.status != "approved":
        raise HTTPException(404, "Course not found.")
    db.add(CourseClick(course_id=row.id, user_id=user.id if user else None, source=source[:80]))
    db.commit()
    return {"redirect_url": with_utm(row.purchase_url, row.id)}

@router.get("/analytics/mine")
def provider_analytics(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    provider = db.scalar(select(CourseProvider).where(CourseProvider.owner_id == user.id))
    if not provider:
        return {"courses": 0, "pending": 0, "approved": 0, "external_clicks": 0, "clicks_30_days": 0, "daily": [], "per_course": [], "sources": []}
    rows = db.scalars(select(LearningCourse).where(LearningCourse.provider_id == provider.id)).all()
    ids = [x.id for x in rows]
    since = datetime.now(timezone.utc) - timedelta(days=30)
    clicks = db.scalars(select(CourseClick).where(CourseClick.course_id.in_(ids))).all() if ids else []
    def aware(v): return v if v.tzinfo else v.replace(tzinfo=timezone.utc)
    recent = [c for c in clicks if aware(c.created_at) >= since]
    daily = {(datetime.now(timezone.utc) - timedelta(days=i)).date().isoformat(): 0 for i in range(29, -1, -1)}
    for c in recent:
        k = aware(c.created_at).date().isoformat()
        if k in daily: daily[k] += 1
    per = {}
    for c in clicks: per[c.course_id] = per.get(c.course_id, 0) + 1
    sources = {}
    for c in recent: sources[c.source] = sources.get(c.source, 0) + 1
    return {"courses": len(rows), "pending": sum(x.status == "pending" for x in rows), "approved": sum(x.status == "approved" for x in rows),
            "external_clicks": len(clicks), "clicks_30_days": len(recent), "daily": [{"date": k, "clicks": v} for k, v in daily.items()],
            "per_course": sorted(({"id": x.id, "title": x.title, "status": x.status, "clicks": per.get(x.id, 0)} for x in rows), key=lambda r: -r["clicks"]),
            "sources": sorted(({"source": k, "clicks": v} for k, v in sources.items()), key=lambda r: -r["clicks"])[:5],
            "provider_id": provider.id, "provider_status": provider.status}

@router.get("/course/{course_id}")
def course_detail(course_id: int, user: User | None = Depends(get_optional_user), db: Session = Depends(get_db)):
    row = db.get(LearningCourse, course_id)
    provider = db.get(CourseProvider, row.provider_id) if row else None
    if not row or not provider or row.status != "approved" or provider.status != "approved":
        raise HTTPException(404, "Course not found.")
    return course_json(row, provider, db, user.id if user else None)

@router.post("/providers", status_code=201)
def apply_as_provider(payload: ProviderInput, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    existing = db.scalar(select(CourseProvider).where(CourseProvider.owner_id == user.id))
    values = {"provider_type": payload.provider_type, "name": payload.name.strip(), "description": payload.description.strip(),
              "website": safe_url(payload.website), "contact_email": payload.contact_email.strip() or user.email,
              "location": payload.location.strip()}
    if existing:
        for key, value in values.items():
            setattr(existing, key, value)
        if existing.status == "rejected":
            existing.status = "pending"
        row = existing
    else:
        row = CourseProvider(owner_id=user.id, **values)
        db.add(row)
    db.commit()
    db.refresh(row)
    return provider_json(row)

@router.get("/providers/mine")
def my_provider(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    row = db.scalar(select(CourseProvider).where(CourseProvider.owner_id == user.id))
    if not row:
        return None
    return provider_json(row)

@router.get("/provider/{provider_id}")
def provider_detail(provider_id: int, db: Session = Depends(get_db)):
    row = db.get(CourseProvider, provider_id)
    if not row or row.status != "approved":
        raise HTTPException(404, "Course provider not found.")
    return provider_json(row)

@router.post("/courses", status_code=201)
def create_course(payload: CourseInput, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    provider = db.scalar(select(CourseProvider).where(CourseProvider.owner_id == user.id))
    if not provider:
        raise HTTPException(403, "Apply as a course provider before listing a course.")
    group_ids = list(dict.fromkeys(payload.community_ids))
    if group_ids:
        owned = set(db.scalars(select(Group.id).join(GroupMember, GroupMember.group_id == Group.id).where(
            GroupMember.user_id == user.id, Group.id.in_(group_ids)).union(
            select(Group.id).where(Group.owner_id == user.id)
        )).all())
        if not set(group_ids).issubset(owned):
            raise HTTPException(403, "You can only target communities you belong to.")
    row = LearningCourse(provider_id=provider.id, title=payload.title.strip(), summary=payload.summary.strip(),
        category=payload.category.strip(), level=payload.level, format=payload.format, price=payload.price.strip(),
        currency=payload.currency.upper(), duration=payload.duration.strip(), language=payload.language.strip(),
        certificate=payload.certificate, purchase_url=safe_url(payload.purchase_url, True), image_url=safe_url(payload.image_url),
        tags=json.dumps([x.strip()[:60] for x in payload.tags if x.strip()][:20]), status="pending")
    db.add(row)
    db.flush()
    for group_id in group_ids:
        db.add(CourseCommunity(course_id=row.id, group_id=group_id))
    db.commit()
    db.refresh(row)
    return {"id": row.id, "status": row.status, "message": "Course submitted for review. It will appear in Learn after approval."}

@router.get("/courses/mine")
def my_courses(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    provider = db.scalar(select(CourseProvider).where(CourseProvider.owner_id == user.id))
    if not provider:
        return {"provider": None, "courses": []}
    rows = db.scalars(select(LearningCourse).where(LearningCourse.provider_id == provider.id).order_by(LearningCourse.created_at.desc())).all()
    return {"provider": provider_json(provider), "courses": [course_json(row, provider, db, user.id) for row in rows]}

@router.patch("/courses/{course_id}")
def update_course(course_id: int, payload: CourseInput, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    provider = db.scalar(select(CourseProvider).where(CourseProvider.owner_id == user.id))
    row = db.get(LearningCourse, course_id)
    if not provider or not row or row.provider_id != provider.id:
        raise HTTPException(404, "Course not found.")
    group_ids = list(dict.fromkeys(payload.community_ids))
    if group_ids:
        owned = set(db.scalars(select(Group.id).join(GroupMember, GroupMember.group_id == Group.id).where(
            GroupMember.user_id == user.id, Group.id.in_(group_ids)).union(
            select(Group.id).where(Group.owner_id == user.id)
        )).all())
        if not set(group_ids).issubset(owned):
            raise HTTPException(403, "You can only target communities you belong to.")
    for key, value in {"title":payload.title.strip(),"summary":payload.summary.strip(),"category":payload.category.strip(),
        "level":payload.level,"format":payload.format,"price":payload.price.strip(),"currency":payload.currency.upper(),
        "duration":payload.duration.strip(),"language":payload.language.strip(),"certificate":payload.certificate,
        "purchase_url":safe_url(payload.purchase_url, True),"image_url":safe_url(payload.image_url),
        "tags":json.dumps([x.strip()[:60] for x in payload.tags if x.strip()][:20])}.items():
        setattr(row, key, value)
    db.query(CourseCommunity).filter(CourseCommunity.course_id == row.id).delete()
    for group_id in group_ids:
        db.add(CourseCommunity(course_id=row.id, group_id=group_id))
    row.status = "pending"
    db.commit()
    return {"id": row.id, "status": row.status, "message": "Changes submitted for review."}

@router.get("/admin/queue")
def review_queue(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    if not admin_allowed(user):
        raise HTTPException(403, "Learning marketplace reviewer access is not configured for this account.")
    providers = db.scalars(select(CourseProvider).where(CourseProvider.status == "pending").order_by(CourseProvider.created_at.asc())).all()
    courses = db.execute(select(LearningCourse, CourseProvider).join(CourseProvider).where(LearningCourse.status == "pending").order_by(LearningCourse.created_at.asc())).all()
    return {"providers": [provider_json(x) for x in providers],
            "courses": [course_json(c, p, db) for c, p in courses]}

@router.patch("/admin/providers/{provider_id}")
def review_provider(provider_id: int, status: str = Query(..., pattern="^(approved|rejected)$"),
                    note: str = Query(default="", max_length=1000), user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    if not admin_allowed(user):
        raise HTTPException(403, "Learning marketplace reviewer access is not configured for this account.")
    row = db.get(CourseProvider, provider_id)
    if not row:
        raise HTTPException(404, "Provider application not found.")
    row.status = status
    row.reviewer_note = note.strip()
    db.commit()
    return {"id": row.id, "status": row.status, "reviewer_note": row.reviewer_note}

@router.patch("/admin/courses/{course_id}")
def review_course(course_id: int, status: str = Query(..., pattern="^(approved|rejected)$"),
                  user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    if not admin_allowed(user):
        raise HTTPException(403, "Learning marketplace reviewer access is not configured for this account.")
    row = db.get(LearningCourse, course_id)
    if not row:
        raise HTTPException(404, "Course submission not found.")
    provider = db.get(CourseProvider, row.provider_id)
    if status == "approved" and (not provider or provider.status != "approved"):
        raise HTTPException(409, "Approve the course provider before approving its listings.")
    row.status = status
    db.commit()
    return {"id": row.id, "status": row.status}


@router.post("/partnerships", status_code=201)
def submit_partnership(payload: PartnershipInput, db: Session = Depends(get_db)):
    website = safe_url(payload.website)
    row = CoursePartnershipLead(
        organisation=payload.organisation.strip(), contact_name=payload.contact_name.strip(),
        work_email=payload.work_email.strip().lower(), website=website,
        organisation_type=payload.organisation_type[:60], catalogue_size=payload.catalogue_size[:60],
        categories=payload.categories.strip(), partnership_goal=payload.partnership_goal.strip(), status="new"
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    return {"id": row.id, "status": row.status, "message": "Thanks — the Crosslore partnerships team has received your enquiry."}

@router.get("/admin/partnerships")
def partnership_queue(status: str | None = Query(default=None, pattern="^(new|contacted|in_discussion|signed|closed)$"),
                      user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    if not admin_allowed(user):
        raise HTTPException(403, "Learning marketplace reviewer access is not configured for this account.")
    stmt = select(CoursePartnershipLead).order_by(CoursePartnershipLead.created_at.desc())
    if status:
        stmt = stmt.where(CoursePartnershipLead.status == status)
    rows = db.scalars(stmt.limit(200)).all()
    return [{"id": x.id, "organisation": x.organisation, "contact_name": x.contact_name, "work_email": x.work_email,
             "website": x.website, "organisation_type": x.organisation_type, "catalogue_size": x.catalogue_size,
             "categories": x.categories, "partnership_goal": x.partnership_goal, "status": x.status,
             "internal_note": x.internal_note, "created_at": x.created_at} for x in rows]

@router.patch("/admin/partnerships/{lead_id}")
def update_partnership(lead_id: int, status: str = Query(..., pattern="^(new|contacted|in_discussion|signed|closed)$"),
                       note: str = Query(default="", max_length=1200),
                       user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    if not admin_allowed(user):
        raise HTTPException(403, "Learning marketplace reviewer access is not configured for this account.")
    row = db.get(CoursePartnershipLead, lead_id)
    if not row:
        raise HTTPException(404, "Partnership enquiry not found.")
    row.status = status
    row.internal_note = note.strip()
    db.commit()
    return {"id": row.id, "status": row.status}


@router.get("/provider/{provider_id}/courses")
def provider_courses(provider_id: int, db: Session = Depends(get_db)):
    provider = db.get(CourseProvider, provider_id)
    if not provider or provider.status != "approved":
        raise HTTPException(404, "Course provider not found.")
    rows = db.scalars(select(LearningCourse).where(LearningCourse.provider_id == provider.id, LearningCourse.status == "approved").order_by(LearningCourse.created_at.desc()).limit(200)).all()
    return {"provider": provider_json(provider), "courses": [course_json(r, provider, db) for r in rows]}

class ImportInput(BaseModel):
    courses: list[dict] = Field(min_length=1, max_length=200)

def _norm(url: str) -> str:
    return (url or "").strip().lower().rstrip("/")

@router.post("/courses/import")
def import_courses(payload: ImportInput, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Bulk-add a catalogue (up to 200 rows). Valid rows are queued for review; duplicates by link are skipped."""
    provider = db.scalar(select(CourseProvider).where(CourseProvider.owner_id == user.id))
    if not provider:
        raise HTTPException(403, "Apply as a course provider before importing courses.")
    seen = {_norm(u) for u in db.scalars(select(LearningCourse.purchase_url).where(LearningCourse.provider_id == provider.id)).all()}
    created, skipped, errors = 0, 0, []
    for index, raw in enumerate(payload.courses, start=1):
        try:
            data = dict(raw)
            if isinstance(data.get("tags"), str):
                data["tags"] = [t for t in data["tags"].replace(";", ",").split(",") if t.strip()]
            cert = data.get("certificate", False)
            data["certificate"] = str(cert).strip().lower() in {"1", "true", "yes", "y"} if not isinstance(cert, bool) else cert
            data = {k: v for k, v in data.items() if k in CourseInput.model_fields and v not in (None, "")}
            item = CourseInput(**data)
            url = safe_url(item.purchase_url, True)
        except ValidationError as exc:
            first = exc.errors()[0]
            errors.append({"row": index, "error": f"{'.'.join(str(x) for x in first['loc'])}: {first['msg']}"})
            continue
        except HTTPException as exc:
            errors.append({"row": index, "error": str(exc.detail)})
            continue
        if _norm(url) in seen:
            skipped += 1
            continue
        seen.add(_norm(url))
        db.add(LearningCourse(provider_id=provider.id, title=item.title.strip(), summary=item.summary.strip(), category=item.category.strip(),
            level=item.level, format=item.format, price=item.price.strip(), currency=item.currency.upper(), duration=item.duration.strip(),
            language=item.language.strip(), certificate=item.certificate, purchase_url=url, image_url=safe_url(item.image_url),
            tags=json.dumps([x.strip()[:60] for x in item.tags if x.strip()][:20]), status="pending"))
        created += 1
    db.commit()
    return {"created": created, "skipped_duplicates": skipped, "errors": errors[:50], "message": f"{created} course(s) submitted for review."}

@router.patch("/admin/providers/{provider_id}/approve-courses")
def approve_provider_courses(provider_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    if not admin_allowed(user):
        raise HTTPException(403, "Learning marketplace reviewer access is not configured for this account.")
    provider = db.get(CourseProvider, provider_id)
    if not provider or provider.status != "approved":
        raise HTTPException(409, "Approve the course provider first.")
    rows = db.scalars(select(LearningCourse).where(LearningCourse.provider_id == provider.id, LearningCourse.status == "pending")).all()
    for r in rows:
        r.status = "approved"
    db.commit()
    return {"approved": len(rows)}
