import json
from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy import or_, select
from sqlalchemy.orm import Session
from app.api.deps import get_current_user
from app.db import get_db
from app.models import AgencyProfile, AgencyEnquiry, AgencyProject, CompanyPage, CompanyMember, User, Profile, Notification

router = APIRouter(prefix="/agencies", tags=["agency marketplace"])

def as_list(value: str):
    try:
        data=json.loads(value or "[]")
        return data if isinstance(data,list) else []
    except (TypeError, ValueError):
        return []

class AgencyInput(BaseModel):
    company_id: int
    specialisations: list[str] = Field(default_factory=list, max_length=20)
    services: list[str] = Field(default_factory=list, max_length=40)
    portfolio: list[str] = Field(default_factory=list, max_length=30)
    team_size: str = Field(default="", max_length=40)
    service_areas: str = Field(default="", max_length=300)
    starting_price: str = Field(default="", max_length=100)
    contact_email: str = Field(default="", max_length=255)
    availability: str = Field(default="Open to enquiries", max_length=80)

class EnquiryInput(BaseModel):
    subject: str = Field(min_length=3, max_length=180)
    details: str = Field(min_length=20, max_length=5000)
    budget: str = Field(default="", max_length=100)

def agency_json(row, company):
    return {"id":row.id,"company_id":company.id,"name":company.name,"slug":company.slug,"tagline":company.tagline,"industry":company.industry,"website":company.website,"location":company.location,"about":company.about,"specialisations":as_list(row.specialisations),"services":as_list(row.services),"portfolio":as_list(row.portfolio),"team_size":row.team_size,"service_areas":row.service_areas,"starting_price":row.starting_price,"contact_email":row.contact_email,"availability":row.availability}

@router.get("")
def discover_agencies(q: str | None = Query(default=None,max_length=120), db: Session=Depends(get_db)):
    stmt=select(AgencyProfile,CompanyPage).join(CompanyPage,AgencyProfile.company_id==CompanyPage.id)
    if q:
        term=f"%{q.strip()}%"
        stmt=stmt.where(or_(CompanyPage.name.ilike(term),CompanyPage.industry.ilike(term),CompanyPage.about.ilike(term),AgencyProfile.specialisations.ilike(term),AgencyProfile.services.ilike(term),AgencyProfile.service_areas.ilike(term)))
    return [agency_json(a,c) for a,c in db.execute(stmt.order_by(AgencyProfile.created_at.desc()).limit(100)).all()]

@router.post("",status_code=201)
def create_or_update_agency(payload: AgencyInput,user: User=Depends(get_current_user),db: Session=Depends(get_db)):
    company=db.get(CompanyPage,payload.company_id)
    if not company or company.owner_id!=user.id:
        raise HTTPException(403,"Only the owner of this organisation page can create its agency profile.")
    row=db.scalar(select(AgencyProfile).where(AgencyProfile.company_id==company.id))
    values={"specialisations":json.dumps([x.strip()[:100] for x in payload.specialisations if x.strip()]),"services":json.dumps([x.strip()[:180] for x in payload.services if x.strip()]),"portfolio":json.dumps([x.strip()[:1000] for x in payload.portfolio if x.strip()]),"team_size":payload.team_size.strip(),"service_areas":payload.service_areas.strip(),"starting_price":payload.starting_price.strip(),"contact_email":payload.contact_email.strip(),"availability":payload.availability.strip()}
    if row:
        for key,value in values.items(): setattr(row,key,value)
    else:
        row=AgencyProfile(company_id=company.id,**values); db.add(row)
    db.commit(); db.refresh(row)
    return agency_json(row,company)

@router.get("/mine")
def my_agencies(user: User=Depends(get_current_user),db: Session=Depends(get_db)):
    rows=db.execute(select(AgencyProfile,CompanyPage).join(CompanyPage,AgencyProfile.company_id==CompanyPage.id).where(CompanyPage.owner_id==user.id)).all()
    return [agency_json(a,c) for a,c in rows]

@router.get("/{agency_id}")
def agency_detail(agency_id:int,db:Session=Depends(get_db)):
    row=db.get(AgencyProfile,agency_id)
    if not row: raise HTTPException(404,"Agency not found.")
    company=db.get(CompanyPage,row.company_id)
    return agency_json(row,company)

@router.get("/{agency_id}/team")
def agency_team(agency_id:int,db:Session=Depends(get_db)):
    row=db.get(AgencyProfile,agency_id)
    if not row: raise HTTPException(404,"Agency not found.")
    company=db.get(CompanyPage,row.company_id)
    members=db.scalars(select(CompanyMember).where(CompanyMember.company_id==company.id,CompanyMember.status=="approved")).all()
    output=[]
    for member in members:
        profile=db.scalar(select(Profile).where(Profile.user_id==member.user_id))
        output.append({"user_id":member.user_id,"name":profile.display_name if profile else "Crosslore member","headline":profile.headline if profile else "","role":member.role})
    owner=db.scalar(select(Profile).where(Profile.user_id==company.owner_id))
    output.insert(0,{"user_id":company.owner_id,"name":owner.display_name if owner else "Agency owner","headline":owner.headline if owner else "","role":"Founder / Owner"})
    return output

@router.post("/{agency_id}/enquiries",status_code=201)
def send_agency_enquiry(agency_id:int,payload:EnquiryInput,user:User=Depends(get_current_user),db:Session=Depends(get_db)):
    agency=db.get(AgencyProfile,agency_id)
    if not agency: raise HTTPException(404,"Agency not found.")
    company=db.get(CompanyPage,agency.company_id)
    if company.owner_id==user.id: raise HTTPException(400,"You cannot enquire with your own agency.")
    row=AgencyEnquiry(company_id=company.id,requester_id=user.id,subject=payload.subject.strip(),details=payload.details.strip(),budget=payload.budget.strip())
    db.add(row)
    db.add(Notification(user_id=company.owner_id,kind="agency_enquiry",message=f"New enquiry for {company.name}: {payload.subject.strip()}"))
    db.commit(); db.refresh(row)
    return {"id":row.id,"status":row.status,"message":"Your enquiry has been sent."}

@router.get("/enquiries/mine")
def my_agency_enquiries(user:User=Depends(get_current_user),db:Session=Depends(get_db)):
    owned=db.scalars(select(CompanyPage).where(CompanyPage.owner_id==user.id)).all()
    ids=[x.id for x in owned]
    rows=db.scalars(select(AgencyEnquiry).where(AgencyEnquiry.company_id.in_(ids)).order_by(AgencyEnquiry.created_at.desc())).all() if ids else []
    return [{"id":x.id,"company_id":x.company_id,"requester_id":x.requester_id,"subject":x.subject,"details":x.details,"budget":x.budget,"status":x.status,"created_at":x.created_at} for x in rows]


def owned_company(company_id:int,user:User,db:Session):
    company=db.get(CompanyPage,company_id)
    if not company or company.owner_id!=user.id:
        raise HTTPException(404,"Agency workspace not found.")
    return company

@router.get("/dashboard/overview")
def agency_dashboard(user:User=Depends(get_current_user),db:Session=Depends(get_db)):
    companies=db.scalars(select(CompanyPage).join(AgencyProfile,AgencyProfile.company_id==CompanyPage.id).where(CompanyPage.owner_id==user.id)).all()
    output=[]
    for company in companies:
        agency=db.scalar(select(AgencyProfile).where(AgencyProfile.company_id==company.id))
        leads=db.scalars(select(AgencyEnquiry).where(AgencyEnquiry.company_id==company.id).order_by(AgencyEnquiry.created_at.desc()).limit(100)).all()
        pending=db.scalars(select(CompanyMember).where(CompanyMember.company_id==company.id,CompanyMember.status=="pending")).all()
        team=db.scalars(select(CompanyMember).where(CompanyMember.company_id==company.id,CompanyMember.status=="approved")).all()
        output.append({"agency":agency_json(agency,company),"metrics":{"total_enquiries":len(leads),"new_enquiries":sum(1 for x in leads if x.status=="new"),"active_enquiries":sum(1 for x in leads if x.status in {"contacted","proposal","in_progress"}),"won_enquiries":sum(1 for x in leads if x.status=="won"),"team_members":len(team)+1,"pending_team_requests":len(pending)},"enquiries":[{"id":x.id,"requester_id":x.requester_id,"requester_name":((db.scalar(select(Profile).where(Profile.user_id==x.requester_id))).display_name if db.scalar(select(Profile).where(Profile.user_id==x.requester_id)) else "Crosslore member"),"subject":x.subject,"details":x.details,"budget":x.budget,"status":x.status,"created_at":x.created_at} for x in leads],"team":[{"id":x.id,"user_id":x.user_id,"name":((db.scalar(select(Profile).where(Profile.user_id==x.user_id))).display_name if db.scalar(select(Profile).where(Profile.user_id==x.user_id)) else "Crosslore member"),"role":x.role,"status":x.status} for x in pending+team],"projects":[{"id":p.id,"title":p.title,"client_name":p.client_name,"description":p.description,"budget":p.budget,"status":p.status,"due_date":p.due_date} for p in db.scalars(select(AgencyProject).where(AgencyProject.company_id==company.id).order_by(AgencyProject.created_at.desc())).all()]})
    return output

@router.patch("/dashboard/enquiries/{enquiry_id}")
def update_agency_enquiry(enquiry_id:int,status:str=Query(...,pattern="^(new|contacted|proposal|in_progress|won|lost|closed)$"),user:User=Depends(get_current_user),db:Session=Depends(get_db)):
    row=db.get(AgencyEnquiry,enquiry_id)
    if not row: raise HTTPException(404,"Enquiry not found.")
    owned_company(row.company_id,user,db)
    row.status=status
    db.commit()
    return {"id":row.id,"status":row.status}

@router.patch("/dashboard/team-requests/{request_id}")
def review_agency_team_request(request_id:int,status:str=Query(...,pattern="^(approved|rejected)$"),role:str=Query(default="Employee",max_length=80),user:User=Depends(get_current_user),db:Session=Depends(get_db)):
    member=db.get(CompanyMember,request_id)
    if not member: raise HTTPException(404,"Team request not found.")
    owned_company(member.company_id,user,db)
    member.status=status
    if status=="approved": member.role=role.strip() or "Employee"
    db.commit()
    return {"id":member.id,"status":member.status,"role":member.role}


class AgencyProjectInput(BaseModel):
    title: str = Field(min_length=3,max_length=180)
    client_name: str = Field(default="",max_length=180)
    description: str = Field(default="",max_length=5000)
    budget: str = Field(default="",max_length=100)
    status: str = Field(default="planned",pattern="^(planned|in_progress|on_hold|completed|cancelled)$")
    due_date: str = Field(default="",max_length=40)

@router.post("/dashboard/projects",status_code=201)
def create_agency_project(payload:AgencyProjectInput,company_id:int=Query(...),user:User=Depends(get_current_user),db:Session=Depends(get_db)):
    owned_company(company_id,user,db)
    row=AgencyProject(company_id=company_id,title=payload.title.strip(),client_name=payload.client_name.strip(),description=payload.description.strip(),budget=payload.budget.strip(),status=payload.status,due_date=payload.due_date.strip())
    db.add(row); db.commit(); db.refresh(row)
    return {"id":row.id,"title":row.title,"client_name":row.client_name,"description":row.description,"budget":row.budget,"status":row.status,"due_date":row.due_date}

@router.patch("/dashboard/projects/{project_id}")
def update_agency_project(project_id:int,status:str=Query(...,pattern="^(planned|in_progress|on_hold|completed|cancelled)$"),user:User=Depends(get_current_user),db:Session=Depends(get_db)):
    row=db.get(AgencyProject,project_id)
    if not row: raise HTTPException(404,"Project not found.")
    owned_company(row.company_id,user,db)
    row.status=status; db.commit()
    return {"id":row.id,"status":row.status}


from app.models import AgencyConversationMessage, AgencyMilestone

def get_accessible_enquiry(enquiry_id: int, user: User, db: Session):
    enquiry = db.get(AgencyEnquiry, enquiry_id)
    if not enquiry:
        raise HTTPException(404, "Client enquiry not found.")
    company = db.get(CompanyPage, enquiry.company_id)
    if not company or user.id not in {company.owner_id, enquiry.requester_id}:
        raise HTTPException(403, "You do not have access to this client conversation.")
    return enquiry, company

@router.get("/conversations/mine")
def list_agency_conversations(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = db.scalars(select(AgencyEnquiry).where(or_(
        AgencyEnquiry.requester_id == user.id,
        AgencyEnquiry.company_id.in_(select(CompanyPage.id).where(CompanyPage.owner_id == user.id))
    )).order_by(AgencyEnquiry.created_at.desc()).limit(100)).all()
    result = []
    for enquiry in rows:
        company = db.get(CompanyPage, enquiry.company_id)
        client = db.get(User, enquiry.requester_id)
        client_profile = db.scalar(select(Profile).where(Profile.user_id == enquiry.requester_id))
        is_owner = bool(company and company.owner_id == user.id)
        result.append({
            "id": enquiry.id, "subject": enquiry.subject, "details": enquiry.details,
            "budget": enquiry.budget, "status": enquiry.status, "created_at": enquiry.created_at,
            "company_id": enquiry.company_id, "company_name": company.name if company else "Agency",
            "client_name": client_profile.display_name if client_profile else (client.email if client else "Client"),
            "counterparty": (client_profile.display_name if client_profile else "Client") if is_owner else (company.name if company else "Agency"),
            "is_agency_owner": is_owner
        })
    return result

@router.get("/conversations/{enquiry_id}/messages")
def list_agency_messages(enquiry_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    get_accessible_enquiry(enquiry_id, user, db)
    rows = db.scalars(select(AgencyConversationMessage).where(
        AgencyConversationMessage.enquiry_id == enquiry_id
    ).order_by(AgencyConversationMessage.created_at.asc()).limit(500)).all()
    output = []
    for row in rows:
        sender = db.get(User, row.sender_id)
        profile = db.scalar(select(Profile).where(Profile.user_id == row.sender_id))
        output.append({"id": row.id, "sender_id": row.sender_id, "is_me": row.sender_id == user.id, "sender_name": profile.display_name if profile else (sender.email if sender else "Member"), "body": row.body, "attachment_url": row.attachment_url, "attachment_name": row.attachment_name, "created_at": row.created_at})
    return output

class AgencyMessageInput(BaseModel):
    body: str = Field(default="", max_length=5000)
    attachment_url: str = Field(default="", max_length=1000)
    attachment_name: str = Field(default="", max_length=180)

@router.post("/conversations/{enquiry_id}/messages", status_code=201)
def send_agency_message(enquiry_id: int, payload: AgencyMessageInput, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    enquiry, company = get_accessible_enquiry(enquiry_id, user, db)
    body = payload.body.strip()
    attachment_url = payload.attachment_url.strip()
    if not body and not attachment_url:
        raise HTTPException(422, "Add a message or an attachment link.")
    if attachment_url and not attachment_url.startswith(("https://", "http://")):
        raise HTTPException(422, "Attachment must be a valid HTTPS or HTTP link.")
    row = AgencyConversationMessage(enquiry_id=enquiry_id, sender_id=user.id, body=body, attachment_url=attachment_url, attachment_name=payload.attachment_name.strip()[:180])
    db.add(row)
    recipient_id = enquiry.requester_id if user.id == company.owner_id else company.owner_id
    sender_profile = db.scalar(select(Profile).where(Profile.user_id == user.id))
    sender_name = sender_profile.display_name if sender_profile else "A client"
    db.add(Notification(user_id=recipient_id, kind="agency_message", message=f"New message about {enquiry.subject[:120]} from {sender_name[:80]}"))
    db.commit()
    db.refresh(row)
    return {"id": row.id, "sender_id": row.sender_id, "body": row.body, "attachment_url": row.attachment_url, "attachment_name": row.attachment_name, "created_at": row.created_at}

class AgencyMilestoneInput(BaseModel):
    title: str = Field(min_length=3, max_length=180)
    description: str = Field(default="", max_length=3000)
    amount: str = Field(default="", max_length=100)
    due_date: str = Field(default="", max_length=40)

@router.get("/conversations/{enquiry_id}/milestones")
def list_agency_milestones(enquiry_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    get_accessible_enquiry(enquiry_id, user, db)
    rows = db.scalars(select(AgencyMilestone).where(AgencyMilestone.enquiry_id == enquiry_id).order_by(AgencyMilestone.created_at.asc())).all()
    return [{"id":x.id,"title":x.title,"description":x.description,"amount":x.amount,"due_date":x.due_date,"status":x.status,"created_by":x.created_by} for x in rows]

@router.post("/conversations/{enquiry_id}/milestones", status_code=201)
def create_agency_milestone(enquiry_id: int, payload: AgencyMilestoneInput, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    enquiry, company = get_accessible_enquiry(enquiry_id, user, db)
    if user.id != company.owner_id:
        raise HTTPException(403, "Only the agency can propose a project milestone.")
    row = AgencyMilestone(enquiry_id=enquiry_id, title=payload.title.strip(), description=payload.description.strip(), amount=payload.amount.strip(), due_date=payload.due_date.strip(), created_by=user.id)
    db.add(row)
    db.add(Notification(user_id=enquiry.requester_id, kind="agency_milestone", message=f"New project milestone proposed: {payload.title[:160]}"))
    db.commit(); db.refresh(row)
    return {"id":row.id,"title":row.title,"description":row.description,"amount":row.amount,"due_date":row.due_date,"status":row.status,"created_by":row.created_by}

@router.patch("/conversations/{enquiry_id}/milestones/{milestone_id}")
def update_agency_milestone(enquiry_id: int, milestone_id: int, status: str = Query(..., pattern="^(accepted|changes_requested|completed|cancelled)$"), user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    enquiry, company = get_accessible_enquiry(enquiry_id, user, db)
    row = db.get(AgencyMilestone, milestone_id)
    if not row or row.enquiry_id != enquiry_id:
        raise HTTPException(404, "Milestone not found.")
    if user.id == company.owner_id:
        if status not in {"completed", "cancelled"}:
            raise HTTPException(403, "The agency can mark a milestone completed or cancelled.")
    else:
        if status not in {"accepted", "changes_requested"}:
            raise HTTPException(403, "The client can accept a milestone or request changes.")
    row.status = status
    recipient_id = enquiry.requester_id if user.id == company.owner_id else company.owner_id
    db.add(Notification(user_id=recipient_id, kind="agency_milestone", message=f"Milestone update: {row.title[:150]} — {status.replace('_',' ')}"))
    db.commit()
    return {"id":row.id,"status":row.status}
