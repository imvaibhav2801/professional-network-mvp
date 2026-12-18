import json
from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy import select, func
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from app.api.deps import get_current_user, get_optional_user
from app.db import get_db
from app.models import Event, EventRSVP, Project, ProjectCollaboration, ServiceEnquiry, Profile, User, Notification

router = APIRouter(prefix="/hub", tags=["Crosslore ecosystem"])


class EventInput(BaseModel):
    title: str = Field(min_length=4, max_length=160)
    description: str = Field(default="", max_length=5000)
    topic: str = Field(default="Networking", max_length=100)
    location: str = Field(default="Online", max_length=160)
    starts_at: str = Field(min_length=4, max_length=40)


def event_json(row, db, viewer_id=None):
    host = db.get(User, row.host_id)
    profile = host.profile if host else None
    count = db.scalar(select(func.count(EventRSVP.id)).where(EventRSVP.event_id == row.id)) or 0
    attending = bool(viewer_id and db.scalar(select(EventRSVP.id).where(EventRSVP.event_id == row.id, EventRSVP.user_id == viewer_id)))
    return {"id": row.id, "host_id": row.host_id, "host_name": profile.display_name if profile else "Crosslore member",
            "title": row.title, "description": row.description, "topic": row.topic, "location": row.location,
            "starts_at": row.starts_at, "attendee_count": count, "attending": attending}


@router.get("/events")
def list_events(q: str | None = Query(default=None, max_length=100), user: User | None = Depends(get_optional_user), db: Session = Depends(get_db)):
    stmt = select(Event).order_by(Event.created_at.desc()).limit(100)
    rows = db.scalars(stmt).all()
    if q:
        needle = q.strip().lower()
        rows = [x for x in rows if needle in " ".join([x.title, x.description, x.topic, x.location]).lower()]
    return [event_json(x, db, user.id if user else None) for x in rows]


@router.post("/events", status_code=201)
def create_event(payload: EventInput, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    row = Event(host_id=user.id, title=payload.title.strip(), description=payload.description.strip(),
                topic=payload.topic.strip(), location=payload.location.strip(), starts_at=payload.starts_at.strip())
    db.add(row); db.commit(); db.refresh(row)
    return event_json(row, db, user.id)


@router.post("/events/{event_id}/rsvp")
def rsvp_event(event_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    row = db.get(Event, event_id)
    if not row: raise HTTPException(404, "Event not found.")
    exists = db.scalar(select(EventRSVP.id).where(EventRSVP.event_id == event_id, EventRSVP.user_id == user.id))
    if not exists:
        db.add(EventRSVP(event_id=event_id, user_id=user.id))
        if row.host_id != user.id:
            db.add(Notification(user_id=row.host_id, kind="event_rsvp", message="Someone RSVP'd to your event."))
        db.commit()
    return {"attending": True}


@router.delete("/events/{event_id}/rsvp")
def cancel_rsvp(event_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    row = db.scalar(select(EventRSVP).where(EventRSVP.event_id == event_id, EventRSVP.user_id == user.id))
    if row: db.delete(row); db.commit()
    return {"attending": False}


class ProjectInput(BaseModel):
    title: str = Field(min_length=4, max_length=160)
    description: str = Field(min_length=20, max_length=5000)
    skills_needed: list[str] = Field(default_factory=list, max_length=30)


@router.get("/projects")
def list_projects(q: str | None = Query(default=None, max_length=100), db: Session = Depends(get_db)):
    rows = db.scalars(select(Project).where(Project.status == "open").order_by(Project.created_at.desc()).limit(100)).all()
    result = []
    for row in rows:
        owner = db.get(User, row.owner_id); profile = owner.profile if owner else None
        result.append({"id": row.id, "owner_id": row.owner_id, "owner_name": profile.display_name if profile else "Crosslore member",
                       "title": row.title, "description": row.description, "skills_needed": json.loads(row.skills_needed or "[]"),
                       "created_at": row.created_at})
    if q:
        needle = q.strip().lower()
        result = [x for x in result if needle in " ".join([x["title"], x["description"], *x["skills_needed"]]).lower()]
    return result


@router.post("/projects", status_code=201)
def create_project(payload: ProjectInput, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    row = Project(owner_id=user.id, title=payload.title.strip(), description=payload.description.strip(),
                  skills_needed=json.dumps([x.strip() for x in payload.skills_needed if x.strip()][:30]))
    db.add(row); db.commit(); db.refresh(row)
    return {"id": row.id, "owner_id": user.id, "title": row.title, "description": row.description,
            "skills_needed": json.loads(row.skills_needed), "created_at": row.created_at}


class ProjectInterestInput(BaseModel):
    message: str = Field(min_length=10, max_length=1500)


@router.post("/projects/{project_id}/collaborate")
def request_collaboration(project_id: int, payload: ProjectInterestInput, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    project = db.get(Project, project_id)
    if not project or project.status != "open": raise HTTPException(404, "Open project not found.")
    if project.owner_id == user.id: raise HTTPException(400, "This is your project.")
    existing = db.scalar(select(ProjectCollaboration).where(ProjectCollaboration.project_id == project_id, ProjectCollaboration.user_id == user.id))
    if existing: return {"status": existing.status, "message": "You have already contacted the project owner."}
    row = ProjectCollaboration(project_id=project_id, user_id=user.id, message=payload.message.strip())
    db.add(row); db.add(Notification(user_id=project.owner_id, kind="project_interest", message="Someone wants to collaborate on your project."))
    db.commit()
    return {"status": "pending", "message": "Collaboration request sent."}


@router.get("/projects/{project_id}/requests")
def project_requests(project_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    project = db.get(Project, project_id)
    if not project or project.owner_id != user.id: raise HTTPException(404, "Project not found.")
    rows = db.scalars(select(ProjectCollaboration).where(ProjectCollaboration.project_id == project_id).order_by(ProjectCollaboration.created_at.desc())).all()
    result = []
    for row in rows:
        profile = db.scalar(select(Profile).where(Profile.user_id == row.user_id))
        result.append({"id": row.id, "user_id": row.user_id, "name": profile.display_name if profile else "Crosslore member",
                       "headline": profile.headline if profile else "", "message": row.message, "status": row.status})
    return result


@router.patch("/projects/{project_id}/requests/{request_id}")
def review_project_request(project_id: int, request_id: int, status: str = Query(..., pattern="^(accepted|declined)$"),
                           user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    project = db.get(Project, project_id); request = db.get(ProjectCollaboration, request_id)
    if not project or project.owner_id != user.id or not request or request.project_id != project_id:
        raise HTTPException(404, "Collaboration request not found.")
    request.status = status
    db.add(Notification(user_id=request.user_id, kind="project_response", message="Your project collaboration request was " + status + "."))
    db.commit()
    return {"status": status}


class EnquiryInput(BaseModel):
    subject: str = Field(min_length=4, max_length=180)
    details: str = Field(min_length=20, max_length=4000)
    budget: str = Field(default="", max_length=100)


@router.post("/professionals/{provider_id}/enquiries", status_code=201)
def create_enquiry(provider_id: int, payload: EnquiryInput, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    if provider_id == user.id or not db.get(User, provider_id): raise HTTPException(404, "Professional not found.")
    row = ServiceEnquiry(provider_id=provider_id, requester_id=user.id, subject=payload.subject.strip(),
                         details=payload.details.strip(), budget=payload.budget.strip())
    db.add(row); db.add(Notification(user_id=provider_id, kind="service_enquiry", message="You received a new professional enquiry."))
    db.commit(); db.refresh(row)
    return {"id": row.id, "status": row.status, "message": "Enquiry sent."}


@router.get("/enquiries/mine")
def my_enquiries(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = db.scalars(select(ServiceEnquiry).where((ServiceEnquiry.provider_id == user.id) | (ServiceEnquiry.requester_id == user.id)).order_by(ServiceEnquiry.created_at.desc()).limit(100)).all()
    result = []
    for row in rows:
        other_id = row.requester_id if row.provider_id == user.id else row.provider_id
        other = db.get(User, other_id); profile = other.profile if other else None
        result.append({"id": row.id, "subject": row.subject, "details": row.details, "budget": row.budget,
                       "status": row.status, "direction": "received" if row.provider_id == user.id else "sent",
                       "other_name": profile.display_name if profile else "Crosslore member", "created_at": row.created_at})
    return result


@router.patch("/enquiries/{enquiry_id}")
def update_enquiry(enquiry_id: int, status: str = Query(..., pattern="^(in_progress|closed)$"),
                   user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    row = db.get(ServiceEnquiry, enquiry_id)
    if not row or row.provider_id != user.id: raise HTTPException(404, "Enquiry not found.")
    row.status = status; db.commit()
    return {"status": row.status}
