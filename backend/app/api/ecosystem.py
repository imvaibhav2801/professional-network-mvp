import re
from urllib.parse import urlparse
from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy import or_, select
from sqlalchemy.orm import Session
from app.api.deps import get_current_user
from app.db import get_db
from app.models import Article, CompanyPage, JobPosting, User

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
