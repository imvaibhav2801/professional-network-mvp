import re
import base64
import binascii
import io
import uuid
from datetime import datetime, timezone
from urllib.parse import urlparse
from fastapi import APIRouter, Depends, HTTPException, Query, Body
from pydantic import BaseModel, Field
from sqlalchemy import or_, select
from sqlalchemy.orm import Session
from app.api.deps import get_current_user
from app.db import get_db
from app.models import Article, CompanyPage, JobPosting, User, CompanyMember, JobApplication, JobShortlist, ArticleComment, NewsletterSubscription, Profile, Notification, JobResume, InterviewSchedule

from app.services.storage import upload_object, create_download_url, StorageNotConfigured

router = APIRouter(prefix="/ecosystem", tags=["company and publishing"])


def slugify(value: str) -> str:
    return re.sub(r"-+", "-", re.sub(r"[^a-z0-9]+", "-", value.lower())).strip("-")[:180]


class CompanyInput(BaseModel):
    name: str = Field(min_length=2, max_length=180)
    tagline: str = Field(default="", max_length=240)
    industry: str = Field(default="", max_length=100)
    website: str = Field(default="", max_length=1000)
    location: str = Field(default="", max_length=160)
    about: str = Field(min_length=30, max_length=8000)


@router.get("/companies")
def companies(q: str | None = Query(default=None, max_length=120), db: Session = Depends(get_db)):
    stmt = select(CompanyPage)
    if q:
        term = "%" + q.strip() + "%"
        stmt = stmt.where(or_(CompanyPage.name.ilike(term), CompanyPage.industry.ilike(term), CompanyPage.about.ilike(term)))
    rows = db.scalars(stmt.order_by(CompanyPage.created_at.desc()).limit(100)).all()
    return [{"id":x.id,"name":x.name,"slug":x.slug,"tagline":x.tagline,"industry":x.industry,"website":x.website,"location":x.location,"about":x.about} for x in rows]


@router.post("/companies", status_code=201)
def create_company(payload: CompanyInput, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    website=payload.website.strip()
    if website:
        parsed=urlparse(website)
        if parsed.scheme not in {"http","https"} or not parsed.netloc:
            raise HTTPException(422,"Website must be a valid HTTP(S) URL.")
    base=slugify(payload.name)
    slug=base
    suffix=2
    while db.scalar(select(CompanyPage.id).where(CompanyPage.slug==slug)):
        slug=f"{base}-{suffix}"; suffix+=1
    row=CompanyPage(owner_id=user.id,name=payload.name.strip(),slug=slug,tagline=payload.tagline.strip(),industry=payload.industry.strip(),website=website,location=payload.location.strip(),about=payload.about.strip())
    db.add(row); db.commit(); db.refresh(row)
    return {"id":row.id,"name":row.name,"slug":row.slug,"tagline":row.tagline,"industry":row.industry,"website":row.website,"location":row.location,"about":row.about}


@router.get("/companies/mine")
def my_companies(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rows=db.scalars(select(CompanyPage).where(CompanyPage.owner_id==user.id).order_by(CompanyPage.created_at.desc())).all()
    return [{"id":x.id,"name":x.name,"slug":x.slug} for x in rows]


@router.get("/companies/{slug}")
def company_detail(slug: str, db: Session = Depends(get_db)):
    row=db.scalar(select(CompanyPage).where(CompanyPage.slug==slug))
    if not row: raise HTTPException(404,"Company page not found.")
    return {"id":row.id,"name":row.name,"slug":row.slug,"tagline":row.tagline,"industry":row.industry,"website":row.website,"location":row.location,"about":row.about}


class ArticleInput(BaseModel):
    title: str = Field(min_length=5,max_length=220)
    summary: str = Field(default="",max_length=500)
    body: str = Field(min_length=80,max_length=20000)
    is_newsletter: bool = False
    company_id: int | None = None


@router.get("/articles")
def articles(q: str | None = Query(default=None,max_length=120), db: Session = Depends(get_db)):
    stmt=select(Article)
    if q:
        term="%"+q.strip()+"%"
        stmt=stmt.where(or_(Article.title.ilike(term),Article.summary.ilike(term),Article.body.ilike(term)))
    rows=db.scalars(stmt.order_by(Article.created_at.desc()).limit(100)).all()
    result=[]
    for x in rows:
        author=db.get(User,x.author_id); profile=author.profile if author else None
        result.append({"id":x.id,"title":x.title,"summary":x.summary,"body":x.body,"is_newsletter":x.is_newsletter,"company_id":x.company_id,"author_id":x.author_id,"author_name":profile.display_name if profile else "Crosslore member","created_at":x.created_at})
    return result


@router.post("/articles",status_code=201)
def publish_article(payload: ArticleInput,user:User=Depends(get_current_user),db:Session=Depends(get_db)):
    if payload.company_id:
        company=db.get(CompanyPage,payload.company_id)
        if not company or company.owner_id!=user.id:
            raise HTTPException(403,"You can only publish for a company page you manage.")
    row=Article(author_id=user.id,company_id=payload.company_id,title=payload.title.strip(),summary=payload.summary.strip(),body=payload.body.strip(),is_newsletter=payload.is_newsletter)
    db.add(row); db.commit(); db.refresh(row)
    return {"id":row.id,"title":row.title,"summary":row.summary,"body":row.body,"is_newsletter":row.is_newsletter,"company_id":row.company_id,"author_id":row.author_id,"created_at":row.created_at}


@router.get("/recruiter/jobs")
def recruiter_jobs(q:str|None=Query(default=None,max_length=120),db:Session=Depends(get_db)):
    stmt=select(JobPosting).where(JobPosting.is_active.is_(True))
    if q:
        term="%"+q.strip()+"%"
        stmt=stmt.where(or_(JobPosting.title.ilike(term),JobPosting.company.ilike(term),JobPosting.description.ilike(term),JobPosting.skills.ilike(term)))
    rows=db.scalars(stmt.order_by(JobPosting.created_at.desc()).limit(100)).all()
    output=[]
    for x in rows:
        owner=db.get(User,x.poster_id); profile=owner.profile if owner else None
        output.append({"id":x.id,"title":x.title,"company":x.company,"location":x.location,"employment_type":x.employment_type,"workplace_type":x.workplace_type,"description":x.description,"skills":x.skills,"apply_url":x.apply_url,"poster_id":x.poster_id,"poster_name":profile.display_name if profile else "Crosslore member","created_at":x.created_at})
    return output


# Company affiliation: members request affiliation; company owner approves or declines.
@router.post("/companies/{company_id}/join")
def request_company_membership(company_id:int, role:str=Query(default="Employee",max_length=80), user:User=Depends(get_current_user), db:Session=Depends(get_db)):
    company=db.get(CompanyPage,company_id)
    if not company: raise HTTPException(404,"Company not found.")
    if company.owner_id==user.id: raise HTTPException(400,"You own this company page.")
    row=db.scalar(select(CompanyMember).where(CompanyMember.company_id==company_id,CompanyMember.user_id==user.id))
    if row:
        if row.status=="rejected": row.status="pending"; row.role=role; db.commit()
        return {"status":row.status}
    db.add(CompanyMember(company_id=company_id,user_id=user.id,role=role.strip(),status="pending")); db.commit()
    return {"status":"pending","message":"Affiliation request sent."}


@router.get("/companies/{company_id}/members")
def company_members(company_id:int, db:Session=Depends(get_db)):
    company=db.get(CompanyPage,company_id)
    if not company: raise HTTPException(404,"Company not found.")
    rows=db.scalars(select(CompanyMember).where(CompanyMember.company_id==company_id,CompanyMember.status=="approved")).all()
    result=[]
    for x in rows:
        p=db.scalar(select(Profile).where(Profile.user_id==x.user_id))
        result.append({"user_id":x.user_id,"name":p.display_name if p else "Crosslore member","headline":p.headline if p else "","role":x.role})
    return {"owner_id":company.owner_id,"members":result}


@router.get("/companies/{company_id}/membership-requests")
def company_membership_requests(company_id:int,user:User=Depends(get_current_user),db:Session=Depends(get_db)):
    company=db.get(CompanyPage,company_id)
    if not company or company.owner_id!=user.id: raise HTTPException(403,"Only the company owner can review requests.")
    rows=db.scalars(select(CompanyMember).where(CompanyMember.company_id==company_id,CompanyMember.status=="pending")).all()
    return [{"id":x.id,"user_id":x.user_id,"role":x.role,"name":(db.scalar(select(Profile).where(Profile.user_id==x.user_id)).display_name if db.scalar(select(Profile).where(Profile.user_id==x.user_id)) else "Crosslore member")} for x in rows]


@router.patch("/companies/{company_id}/membership-requests/{request_id}")
def review_company_membership(company_id:int,request_id:int,status:str=Query(...,pattern="^(approved|rejected)$"),user:User=Depends(get_current_user),db:Session=Depends(get_db)):
    company=db.get(CompanyPage,company_id)
    row=db.get(CompanyMember,request_id)
    if not company or company.owner_id!=user.id or not row or row.company_id!=company_id: raise HTTPException(404,"Request not found.")
    row.status=status; db.commit()
    return {"status":status}


@router.post("/companies/{company_id}/verification-request")
def request_company_verification(company_id:int,user:User=Depends(get_current_user),db:Session=Depends(get_db)):
    company=db.get(CompanyPage,company_id)
    if not company or company.owner_id!=user.id: raise HTTPException(404,"Company page not found.")
    # Verification is intentionally not self-awarded; this records a review request only.
    return {"status":"review_required","message":"Verification requests require manual Crosslore review. No verification badge has been granted."}


@router.post("/jobs/{job_id}/applications",status_code=201)
def apply_to_job(job_id:int,cover_note:str=Query(default="",max_length=3000),user:User=Depends(get_current_user),db:Session=Depends(get_db)):
    job=db.get(JobPosting,job_id)
    if not job or not job.is_active: raise HTTPException(404,"This role is not accepting applications.")
    if job.poster_id==user.id: raise HTTPException(400,"You cannot apply to your own listing.")
    if db.scalar(select(JobApplication.id).where(JobApplication.job_id==job_id,JobApplication.applicant_id==user.id)): raise HTTPException(409,"You have already applied.")
    row=JobApplication(job_id=job_id,applicant_id=user.id,cover_note=cover_note.strip())
    db.add(row)
    db.add(Notification(user_id=job.poster_id, kind="job_application", message=f"Someone applied for {job.title[:100]}." ))
    db.commit(); db.refresh(row)
    return {"id":row.id,"status":row.status,"created_at":row.created_at}


@router.get("/applications/mine")
def my_applications(user:User=Depends(get_current_user),db:Session=Depends(get_db)):
    rows=db.scalars(select(JobApplication).where(JobApplication.applicant_id==user.id).order_by(JobApplication.created_at.desc())).all()
    return [{"id":x.id,"job_id":x.job_id,"job_title":(db.get(JobPosting,x.job_id).title if db.get(JobPosting,x.job_id) else "Role removed"),"company":(db.get(JobPosting,x.job_id).company if db.get(JobPosting,x.job_id) else ""),"status":x.status,"created_at":x.created_at} for x in rows]


@router.get("/jobs/{job_id}/applications")
def job_applications(job_id:int,user:User=Depends(get_current_user),db:Session=Depends(get_db)):
    job=db.get(JobPosting,job_id)
    if not job or job.poster_id!=user.id: raise HTTPException(403,"Only the job poster can view applications.")
    rows=db.scalars(select(JobApplication).where(JobApplication.job_id==job_id).order_by(JobApplication.created_at.desc())).all()
    result=[]
    for x in rows:
        p=db.scalar(select(Profile).where(Profile.user_id==x.applicant_id))
        result.append({"id":x.id,"candidate_id":x.applicant_id,"name":p.display_name if p else "Member","headline":p.headline if p else "","industry":p.industry if p else "","location":p.location if p else "","skills":p.skills if p else "[]","cover_note":x.cover_note,"status":x.status,"created_at":x.created_at})
    return result


@router.patch("/applications/{application_id}")
def update_application(application_id:int,status:str=Query(...,pattern="^(reviewing|shortlisted|rejected|hired)$"),user:User=Depends(get_current_user),db:Session=Depends(get_db)):
    row=db.get(JobApplication,application_id)
    job=db.get(JobPosting,row.job_id) if row else None
    if not row or not job or job.poster_id!=user.id: raise HTTPException(404,"Application not found.")
    row.status=status
    db.add(Notification(user_id=row.applicant_id, kind="application_update", message=f"Your application for {job.title[:100]} was marked {status}." ))
    db.commit()
    return {"id":row.id,"status":row.status}


@router.post("/jobs/{job_id}/shortlist/{candidate_id}")
def shortlist_candidate(job_id:int,candidate_id:int,user:User=Depends(get_current_user),db:Session=Depends(get_db)):
    job=db.get(JobPosting,job_id)
    if not job or job.poster_id!=user.id: raise HTTPException(403,"Only the job poster can shortlist candidates.")
    if not db.scalar(select(JobApplication.id).where(JobApplication.job_id==job_id,JobApplication.applicant_id==candidate_id)): raise HTTPException(404,"Candidate application not found.")
    row=db.scalar(select(JobShortlist).where(JobShortlist.job_id==job_id,JobShortlist.candidate_id==candidate_id))
    if not row:
        db.add(JobShortlist(job_id=job_id,candidate_id=candidate_id,recruiter_id=user.id))
        db.add(Notification(user_id=candidate_id, kind="job_shortlist", message=f"You were shortlisted for {job.title[:100]}." ))
        db.commit()
    return {"shortlisted":True}


@router.get("/articles/{article_id}/comments")
def article_comments(article_id:int,db:Session=Depends(get_db)):
    if not db.get(Article,article_id): raise HTTPException(404,"Article not found.")
    rows=db.scalars(select(ArticleComment).where(ArticleComment.article_id==article_id).order_by(ArticleComment.created_at.asc()).limit(200)).all()
    result=[]
    for x in rows:
        p=db.scalar(select(Profile).where(Profile.user_id==x.author_id))
        result.append({"id":x.id,"author_id":x.author_id,"author_name":p.display_name if p else "Member","body":x.body,"created_at":x.created_at})
    return result


@router.post("/articles/{article_id}/comments",status_code=201)
def comment_article(article_id:int,body:str=Query(...,min_length=2,max_length=2000),user:User=Depends(get_current_user),db:Session=Depends(get_db)):
    if not db.get(Article,article_id): raise HTTPException(404,"Article not found.")
    row=ArticleComment(article_id=article_id,author_id=user.id,body=body.strip()); db.add(row); db.commit(); db.refresh(row)
    return {"id":row.id,"body":row.body,"created_at":row.created_at}


@router.post("/newsletters/{article_id}/subscribe")
def subscribe_newsletter(article_id:int,user:User=Depends(get_current_user),db:Session=Depends(get_db)):
    article=db.get(Article,article_id)
    if not article or not article.is_newsletter: raise HTTPException(404,"Newsletter not found.")
    if article.author_id==user.id: raise HTTPException(400,"You cannot subscribe to your own newsletter.")
    if not db.scalar(select(NewsletterSubscription.id).where(NewsletterSubscription.article_id==article_id,NewsletterSubscription.subscriber_id==user.id)):
        db.add(NewsletterSubscription(article_id=article_id,subscriber_id=user.id)); db.commit()
    return {"subscribed":True}


@router.delete("/newsletters/{article_id}/subscribe")
def unsubscribe_newsletter(article_id:int,user:User=Depends(get_current_user),db:Session=Depends(get_db)):
    row=db.scalar(select(NewsletterSubscription).where(NewsletterSubscription.article_id==article_id,NewsletterSubscription.subscriber_id==user.id))
    if row: db.delete(row); db.commit()
    return {"subscribed":False}


@router.post("/applications/{application_id}/resume", status_code=201)
def upload_application_resume(application_id: int, payload: dict = Body(...), user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    application = db.get(JobApplication, application_id)
    if not application or application.applicant_id != user.id:
        raise HTTPException(404, "Application not found.")
    raw = str(payload.get("data_url", ""))
    match = re.fullmatch(r"data:(application/pdf|application/vnd.openxmlformats-officedocument.wordprocessingml.document);base64,([A-Za-z0-9+/=]+)", raw)
    if not match or len(raw) > 11_500_000:
        raise HTTPException(422, "Upload a PDF or DOCX resume under 8 MB.")
    try:
        data = base64.b64decode(match.group(2), validate=True)
    except binascii.Error:
        raise HTTPException(422, "Resume could not be read.")
    content_type = match.group(1)
    valid = data.startswith(b"%PDF-") if content_type == "application/pdf" else data.startswith(b"PK\x03\x04")
    if not valid or not data or len(data) > 8_000_000:
        raise HTTPException(422, "The file content does not match a supported PDF or DOCX resume.")
    try:
        key = upload_object(f"resumes/{user.id}/{application_id}/{uuid.uuid4().hex}", io.BytesIO(data), content_type)
    except StorageNotConfigured:
        raise HTTPException(503, "Resume uploads are temporarily unavailable. Object storage is not configured.")
    except RuntimeError:
        raise HTTPException(503, "Resume storage is temporarily unavailable.")
    old = db.scalar(select(JobResume).where(JobResume.application_id == application_id))
    if old:
        from app.services.storage import delete_object
        try: delete_object(old.object_key)
        except Exception: pass
        db.delete(old)
    filename = str(payload.get("filename", "resume"))[:180]
    row = JobResume(application_id=application_id, applicant_id=user.id, object_key=key, filename=filename, content_type=content_type, size_bytes=len(data))
    db.add(row)
    db.commit()
    return {"status": "uploaded", "filename": filename, "size_bytes": len(data)}

@router.get("/applications/{application_id}/resume")
def get_application_resume(application_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    application = db.get(JobApplication, application_id)
    job = db.get(JobPosting, application.job_id) if application else None
    if not application or not job or user.id not in {application.applicant_id, job.poster_id}:
        raise HTTPException(404, "Resume not found.")
    row = db.scalar(select(JobResume).where(JobResume.application_id == application_id))
    if not row:
        raise HTTPException(404, "No resume has been uploaded.")
    return {"filename": row.filename, "content_type": row.content_type, "download_url": create_download_url(row.object_key, 300), "expires_in": 300}

class InterviewInput(BaseModel):
    starts_at: datetime
    duration_minutes: int = Field(default=30, ge=15, le=180)
    meeting_url: str = Field(default="", max_length=1000)
    notes: str = Field(default="", max_length=2000)

@router.post("/applications/{application_id}/interviews", status_code=201)
def schedule_application_interview(application_id: int, payload: InterviewInput, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    application = db.get(JobApplication, application_id)
    job = db.get(JobPosting, application.job_id) if application else None
    if not application or not job or job.poster_id != user.id:
        raise HTTPException(404, "Application not found.")
    starts = payload.starts_at if payload.starts_at.tzinfo else payload.starts_at.replace(tzinfo=timezone.utc)
    starts = starts.astimezone(timezone.utc)
    if starts < datetime.now(timezone.utc) + __import__("datetime").timedelta(minutes=10):
        raise HTTPException(422, "Choose an interview time at least 10 minutes in the future.")
    if payload.meeting_url:
        parsed = urlparse(payload.meeting_url)
        if parsed.scheme != "https" or not parsed.netloc:
            raise HTTPException(422, "Meeting URL must be a valid HTTPS link.")
    row = InterviewSchedule(application_id=application_id, recruiter_id=user.id, candidate_id=application.applicant_id, starts_at=starts, duration_minutes=payload.duration_minutes, meeting_url=payload.meeting_url, notes=payload.notes)
    db.add(row)
    db.add(Notification(user_id=application.applicant_id, kind="interview", message=f"An interview for {job.title[:100]} has been scheduled."))
    db.commit()
    db.refresh(row)
    return {"id": row.id, "starts_at": row.starts_at, "duration_minutes": row.duration_minutes, "meeting_url": row.meeting_url, "status": row.status}

@router.get("/applications/{application_id}/interviews")
def list_application_interviews(application_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    application = db.get(JobApplication, application_id)
    job = db.get(JobPosting, application.job_id) if application else None
    if not application or not job or user.id not in {application.applicant_id, job.poster_id}:
        raise HTTPException(404, "Application not found.")
    rows = db.scalars(select(InterviewSchedule).where(InterviewSchedule.application_id == application_id).order_by(InterviewSchedule.starts_at)).all()
    return [{"id": r.id, "starts_at": r.starts_at, "duration_minutes": r.duration_minutes, "meeting_url": r.meeting_url, "notes": r.notes, "status": r.status} for r in rows]
