import re
from urllib.parse import urlparse
from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy import or_, select
from sqlalchemy.orm import Session
from app.api.deps import get_current_user, get_optional_user
from app.db import get_db
from app.models import Institution, InstitutionMember, InstitutionPost, InstitutionSubmission, User, Profile, Notification

router = APIRouter(prefix="/institutions", tags=["institutions and campus communities"])

def slugify(value: str) -> str:
    return re.sub(r"-+", "-", re.sub(r"[^a-z0-9]+", "-", value.lower())).strip("-")[:190]

def member_row(db: Session, institution_id: int, user_id: int):
    return db.scalar(select(InstitutionMember).where(InstitutionMember.institution_id == institution_id, InstitutionMember.user_id == user_id, InstitutionMember.status == "approved"))

def can_manage(db: Session, institution: Institution, user: User):
    member = member_row(db, institution.id, user.id)
    return institution.owner_id == user.id or (member and member.role in {"admin", "faculty", "staff"})

def post_json(row: InstitutionPost, db: Session):
    user=db.get(User,row.author_id); profile=user.profile if user else None
    return {"id":row.id,"institution_id":row.institution_id,"author_id":row.author_id,"author_name":profile.display_name if profile else "Institution team","post_type":row.post_type,"title":row.title,"body":row.body,"course_or_department":row.course_or_department,"due_at":row.due_at,"attachment_url":row.attachment_url,"visibility":row.visibility,"created_at":row.created_at}

class InstitutionInput(BaseModel):
    name: str = Field(min_length=3,max_length=200)
    institution_type: str = Field(default="College",max_length=40)
    website: str = Field(default="",max_length=1000)
    location: str = Field(default="",max_length=180)
    description: str = Field(min_length=30,max_length=6000)
    contact_email: str = Field(default="",max_length=255)

class MembershipInput(BaseModel):
    role: str = Field(default="student",pattern="^(student|alumni)$")
    department: str = Field(default="",max_length=120)

class PostInput(BaseModel):
    post_type: str = Field(default="announcement",pattern="^(announcement|assignment|resource|event|notice)$")
    title: str = Field(min_length=3,max_length=220)
    body: str = Field(min_length=5,max_length=12000)
    course_or_department: str = Field(default="",max_length=140)
    due_at: str = Field(default="",max_length=40)
    attachment_url: str = Field(default="",max_length=1000)
    visibility: str = Field(default="members",pattern="^(members|public)$")

class SubmissionInput(BaseModel):
    submission_url: str = Field(default="",max_length=1000)
    note: str = Field(default="",max_length=3000)

@router.get("")
def list_institutions(q: str | None = Query(default=None,max_length=120), db: Session=Depends(get_db)):
    stmt=select(Institution)
    if q:
        term="%"+q.strip()+"%"
        stmt=stmt.where(or_(Institution.name.ilike(term),Institution.location.ilike(term),Institution.description.ilike(term),Institution.institution_type.ilike(term)))
    rows=db.scalars(stmt.order_by(Institution.created_at.desc()).limit(100)).all()
    return [{"id":x.id,"name":x.name,"slug":x.slug,"institution_type":x.institution_type,"location":x.location,"description":x.description,"website":x.website,"members":db.query(InstitutionMember).filter(InstitutionMember.institution_id==x.id,InstitutionMember.status=="approved").count()} for x in rows]

@router.post("",status_code=201)
def create_institution(payload: InstitutionInput,user: User=Depends(get_current_user),db: Session=Depends(get_db)):
    website=payload.website.strip()
    if website:
        u=urlparse(website)
        if u.scheme not in {"http","https"} or not u.netloc: raise HTTPException(422,"Enter a valid HTTP(S) website.")
    email=payload.contact_email.strip()
    if email and not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", email): raise HTTPException(422,"Enter a valid institution contact email.")
    base=slugify(payload.name); slug=base; n=2
    while db.scalar(select(Institution.id).where(Institution.slug==slug)):
        slug=f"{base}-{n}"; n+=1
    row=Institution(owner_id=user.id,name=payload.name.strip(),slug=slug,institution_type=payload.institution_type,website=website,location=payload.location.strip(),description=payload.description.strip(),contact_email=email)
    db.add(row); db.flush()
    db.add(InstitutionMember(institution_id=row.id,user_id=user.id,role="admin",status="approved"))
    db.commit(); db.refresh(row)
    return {"id":row.id,"slug":row.slug,"name":row.name}

@router.get("/mine")
def my_institutions(user:User=Depends(get_current_user),db:Session=Depends(get_db)):
    rows=db.scalars(select(Institution).join(InstitutionMember,InstitutionMember.institution_id==Institution.id).where(InstitutionMember.user_id==user.id,InstitutionMember.status=="approved")).all()
    return [{"id":x.id,"name":x.name,"slug":x.slug,"role":(member_row(db,x.id,user.id).role if member_row(db,x.id,user.id) else "admin"),"is_owner":x.owner_id==user.id} for x in rows]

@router.get("/{institution_id}")
def institution_detail(institution_id:int,db:Session=Depends(get_db)):
    row=db.get(Institution,institution_id)
    if not row: raise HTTPException(404,"Institution not found.")
    return {"id":row.id,"name":row.name,"slug":row.slug,"institution_type":row.institution_type,"website":row.website,"location":row.location,"description":row.description,"members":db.query(InstitutionMember).filter(InstitutionMember.institution_id==row.id,InstitutionMember.status=="approved").count()}

@router.post("/{institution_id}/join")
def join_institution(institution_id:int,payload:MembershipInput,user:User=Depends(get_current_user),db:Session=Depends(get_db)):
    row=db.get(Institution,institution_id)
    if not row: raise HTTPException(404,"Institution not found.")
    if row.owner_id==user.id: return {"status":"approved"}
    existing=db.scalar(select(InstitutionMember).where(InstitutionMember.institution_id==institution_id,InstitutionMember.user_id==user.id))
    if existing:
        if existing.status=="rejected": existing.status="pending"; existing.role=payload.role; existing.department=payload.department; db.commit()
        return {"status":existing.status}
    db.add(InstitutionMember(institution_id=institution_id,user_id=user.id,role=payload.role.lower(),department=payload.department,status="pending"))
    db.add(Notification(user_id=row.owner_id,kind="institution_membership",message=f"A new {payload.role} membership request was received for {row.name}."))
    db.commit()
    return {"status":"pending","message":"Your request has been sent to the institution administrators."}

@router.get("/{institution_id}/members")
def institution_members(institution_id:int,user:User=Depends(get_current_user),db:Session=Depends(get_db)):
    inst=db.get(Institution,institution_id)
    if not inst: raise HTTPException(404,"Institution not found.")
    if not member_row(db,institution_id,user.id) and inst.owner_id!=user.id: raise HTTPException(403,"Institution membership required.")
    rows=db.scalars(select(InstitutionMember).where(InstitutionMember.institution_id==institution_id,InstitutionMember.status=="approved").order_by(InstitutionMember.created_at.asc()).limit(500)).all()
    return [{"user_id":x.user_id,"role":x.role,"department":x.department,"name":(db.get(User,x.user_id).profile.display_name if db.get(User,x.user_id) and db.get(User,x.user_id).profile else "Member")} for x in rows]

@router.get("/{institution_id}/requests")
def membership_requests(institution_id:int,user:User=Depends(get_current_user),db:Session=Depends(get_db)):
    inst=db.get(Institution,institution_id)
    if not inst or not can_manage(db,inst,user): raise HTTPException(403,"Institution administrator access required.")
    rows=db.scalars(select(InstitutionMember).where(InstitutionMember.institution_id==institution_id,InstitutionMember.status=="pending")).all()
    return [{"id":x.id,"user_id":x.user_id,"role":x.role,"department":x.department,"name":(db.get(User,x.user_id).profile.display_name if db.get(User,x.user_id) and db.get(User,x.user_id).profile else "Member")} for x in rows]

@router.patch("/{institution_id}/requests/{request_id}")
def review_membership(institution_id:int,request_id:int,status:str=Query(...,pattern="^(approved|rejected)$"),user:User=Depends(get_current_user),db:Session=Depends(get_db)):
    inst=db.get(Institution,institution_id); row=db.get(InstitutionMember,request_id)
    if not inst or not can_manage(db,inst,user) or not row or row.institution_id!=institution_id: raise HTTPException(404,"Membership request not found.")
    row.status=status
    db.add(Notification(user_id=row.user_id,kind="institution_membership",message=f"Your membership request to {inst.name} was {status}."))
    db.commit()
    return {"status":status}


@router.patch("/{institution_id}/members/{member_user_id}/role")
def update_member_role(institution_id:int,member_user_id:int,role:str=Query(...,pattern="^(admin|faculty|staff|student|alumni)$"),user:User=Depends(get_current_user),db:Session=Depends(get_db)):
    inst=db.get(Institution,institution_id)
    if not inst or inst.owner_id!=user.id: raise HTTPException(403,"Only the institution owner can assign official roles.")
    row=db.scalar(select(InstitutionMember).where(InstitutionMember.institution_id==institution_id,InstitutionMember.user_id==member_user_id,InstitutionMember.status=="approved"))
    if not row: raise HTTPException(404,"Approved member not found.")
    row.role=role
    db.commit()
    return {"user_id":member_user_id,"role":role}
\n@router.get("/{institution_id}/posts")
def institution_posts(institution_id:int,user:User|None=Depends(get_optional_user),db:Session=Depends(get_db)):
    inst=db.get(Institution,institution_id)
    if not inst: raise HTTPException(404,"Institution not found.")
    member=member_row(db,institution_id,user.id) if user else None
    if not member and (not user or inst.owner_id!=user.id):
        rows=db.scalars(select(InstitutionPost).where(InstitutionPost.institution_id==institution_id,InstitutionPost.visibility=="public").order_by(InstitutionPost.created_at.desc()).limit(100)).all()
    else:
        rows=db.scalars(select(InstitutionPost).where(InstitutionPost.institution_id==institution_id).order_by(InstitutionPost.created_at.desc()).limit(150)).all()
    return [post_json(x,db) for x in rows]

@router.post("/{institution_id}/posts",status_code=201)
def create_institution_post(institution_id:int,payload:PostInput,user:User=Depends(get_current_user),db:Session=Depends(get_db)):
    inst=db.get(Institution,institution_id)
    if not inst or not can_manage(db,inst,user): raise HTTPException(403,"Only institution administrators, faculty or staff can publish official updates.")
    if payload.attachment_url:
        u=urlparse(payload.attachment_url)
        if u.scheme not in {"http","https"} or not u.netloc: raise HTTPException(422,"Attachment must be a valid HTTP(S) link.")
    row=InstitutionPost(institution_id=institution_id,author_id=user.id,post_type=payload.post_type,title=payload.title.strip(),body=payload.body.strip(),course_or_department=payload.course_or_department.strip(),due_at=payload.due_at,attachment_url=payload.attachment_url,visibility=payload.visibility)
    db.add(row); db.flush()
    members=db.scalars(select(InstitutionMember.user_id).where(InstitutionMember.institution_id==institution_id,InstitutionMember.status=="approved",InstitutionMember.user_id!=user.id)).all()
    for uid in members: db.add(Notification(user_id=uid,kind="institution_update",message=f"{inst.name}: {payload.title.strip()}"))
    db.commit(); db.refresh(row)
    return post_json(row,db)

@router.post("/{institution_id}/posts/{post_id}/submissions",status_code=201)
def submit_assignment(institution_id:int,post_id:int,payload:SubmissionInput,user:User=Depends(get_current_user),db:Session=Depends(get_db)):
    if not member_row(db,institution_id,user.id): raise HTTPException(403,"Approved institution membership required.")
    post=db.get(InstitutionPost,post_id)
    if not post or post.institution_id!=institution_id or post.post_type!="assignment": raise HTTPException(404,"Assignment not found.")
    row=db.scalar(select(InstitutionSubmission).where(InstitutionSubmission.post_id==post_id,InstitutionSubmission.student_id==user.id))
    if row: row.submission_url=payload.submission_url; row.note=payload.note; row.status="resubmitted"; row.feedback=""
    else:
        row=InstitutionSubmission(post_id=post_id,student_id=user.id,submission_url=payload.submission_url,note=payload.note); db.add(row)
    db.commit(); db.refresh(row)
    return {"id":row.id,"status":row.status}

@router.get("/{institution_id}/posts/{post_id}/submissions")
def list_submissions(institution_id:int,post_id:int,user:User=Depends(get_current_user),db:Session=Depends(get_db)):
    inst=db.get(Institution,institution_id); post=db.get(InstitutionPost,post_id)
    if not inst or not post or post.institution_id!=institution_id or post.post_type!="assignment" or not can_manage(db,inst,user): raise HTTPException(403,"Faculty or administrator access required.")
    rows=db.scalars(select(InstitutionSubmission).where(InstitutionSubmission.post_id==post_id).order_by(InstitutionSubmission.submitted_at.desc())).all()
    return [{"id":x.id,"student_id":x.student_id,"student_name":(db.get(User,x.student_id).profile.display_name if db.get(User,x.student_id) and db.get(User,x.student_id).profile else "Student"),"submission_url":x.submission_url,"note":x.note,"status":x.status,"feedback":x.feedback,"submitted_at":x.submitted_at} for x in rows]

@router.patch("/{institution_id}/submissions/{submission_id}")
def review_submission(institution_id:int,submission_id:int,status:str=Query(...,pattern="^(reviewed|needs_revision)$"),feedback:str=Query(default="",max_length=2000),user:User=Depends(get_current_user),db:Session=Depends(get_db)):
    inst=db.get(Institution,institution_id); row=db.get(InstitutionSubmission,submission_id)
    parent_post=db.get(InstitutionPost,row.post_id) if row else None
    if not inst or not can_manage(db,inst,user) or not row or not parent_post or parent_post.institution_id!=institution_id: raise HTTPException(403,"Faculty or administrator access required.")
    row.status=status; row.feedback=feedback
    db.add(Notification(user_id=row.student_id,kind="assignment_feedback",message=f"Your assignment submission received feedback from {inst.name}."))
    db.commit()
    return {"status":status}
