import json, uuid
from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy import select, func
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from app.api.deps import get_current_user, get_optional_user
from app.db import get_db
from app.services import plans
from app.models import (SavedSearch, DigestPreference, CollaborationRoom, CollaborationRoomMember,
    MentorSession, SkillSwapPost, SkillSwapInterest, Opportunity, GigRequest, JobPosting, Profile, User, Notification)

router=APIRouter(prefix="/engage",tags=["Crosslore engagement"])

class SavedSearchIn(BaseModel):
    label:str=Field(default="",max_length=120)
    search_type:str=Field(default="opportunities",pattern="^(opportunities|gigs|jobs)$")
    query:str=Field(default="",max_length=200)
    category:str=Field(default="",max_length=100)
    location:str=Field(default="",max_length=120)
    alert_enabled:bool=True

@router.get("/saved-searches")
def saved_searches(user:User=Depends(get_current_user),db:Session=Depends(get_db)):
    rows=db.scalars(select(SavedSearch).where(SavedSearch.user_id==user.id).order_by(SavedSearch.created_at.desc())).all()
    return [{"id":x.id,"label":x.label,"search_type":x.search_type,"query":x.query,"category":x.category,"location":x.location,"alert_enabled":x.alert_enabled} for x in rows]

@router.post("/saved-searches",status_code=201)
def save_search(p:SavedSearchIn,user:User=Depends(get_current_user),db:Session=Depends(get_db)):
    if not (p.query.strip() or p.category.strip() or p.location.strip()): raise HTTPException(400,"Add at least one search filter.")
    plans.enforce(db,user.id,"saved_searches",db.scalar(select(func.count(SavedSearch.id)).where(SavedSearch.user_id==user.id)) or 0,"saved searches")
    row=SavedSearch(user_id=user.id,label=p.label.strip() or p.query.strip() or p.category.strip() or "Saved search",search_type=p.search_type,query=p.query.strip(),category=p.category.strip(),location=p.location.strip(),alert_enabled=p.alert_enabled)
    db.add(row);db.commit();db.refresh(row)
    return {"id":row.id,"label":row.label,"search_type":row.search_type,"query":row.query,"category":row.category,"location":row.location,"alert_enabled":row.alert_enabled}

@router.delete("/saved-searches/{search_id}")
def delete_search(search_id:int,user:User=Depends(get_current_user),db:Session=Depends(get_db)):
    row=db.scalar(select(SavedSearch).where(SavedSearch.id==search_id,SavedSearch.user_id==user.id))
    if not row: raise HTTPException(404,"Saved search not found.")
    db.delete(row);db.commit();return {"deleted":True}

def _search_matches(row,search):
    blob=" ".join(str(getattr(row,k,"") or "") for k in ("title","description","category","opportunity_type","location","organizer")).lower()
    return (not search.query or search.query.lower() in blob) and (not search.category or search.category.lower() in str(getattr(row,"category","")).lower()) and (not search.location or search.location.lower() in str(getattr(row,"location","")).lower())

def matching_rows(db,s):
    model={"opportunities":Opportunity,"gigs":GigRequest,"jobs":JobPosting}[s.search_type]
    rows=db.scalars(select(model).order_by(model.created_at.desc()).limit(200)).all()
    return [r for r in rows if (getattr(r,"status","open") in ("open","approved","published")) and getattr(r,"is_active",True) and _search_matches(r,s)]

@router.get("/saved-searches/{search_id}/matches")
def search_matches(search_id:int,user:User=Depends(get_current_user),db:Session=Depends(get_db)):
    s=db.scalar(select(SavedSearch).where(SavedSearch.id==search_id,SavedSearch.user_id==user.id))
    if not s: raise HTTPException(404,"Saved search not found.")
    return [{"id":r.id,"title":r.title,"description":r.description,"category":getattr(r,"category",""),"location":r.location,"created_at":r.created_at,"url":{"opportunities":"/opportunities","gigs":"/gigs","jobs":"/jobs"}[s.search_type]} for r in matching_rows(db,s)[:50]]

class DigestIn(BaseModel):
    cadence:str=Field(default="weekly",pattern="^(daily|weekly|off)$")
    email_enabled:bool=False

@router.get("/digest")
def get_digest(user:User=Depends(get_current_user),db:Session=Depends(get_db)):
    p=db.get(DigestPreference,user.id)
    return {"cadence":p.cadence if p else "weekly","email_enabled":p.email_enabled if p else False,
        "delivery_status":"Email delivery requires a configured mail provider; in-app digest preview is available."}

@router.put("/digest")
def put_digest(payload:DigestIn,user:User=Depends(get_current_user),db:Session=Depends(get_db)):
    p=db.get(DigestPreference,user.id)
    if not p:p=DigestPreference(user_id=user.id);db.add(p)
    p.cadence=payload.cadence;p.email_enabled=payload.email_enabled and payload.cadence!="off"
    db.commit()
    return {"cadence":p.cadence,"email_enabled":p.email_enabled,"delivery_status":"Preferences saved. Email delivery activates when a mail provider is configured."}

@router.get("/digest/preview")
def digest_preview(user:User=Depends(get_current_user),db:Session=Depends(get_db)):
    notifications=db.scalars(select(Notification).where(Notification.user_id==user.id,Notification.is_read==False).order_by(Notification.created_at.desc()).limit(20)).all()
    searches=db.scalars(select(SavedSearch).where(SavedSearch.user_id==user.id,SavedSearch.alert_enabled==True)).all()
    return {"unread_notifications":[{"kind":n.kind,"message":n.message,"created_at":n.created_at} for n in notifications],
      "saved_searches":[{"id":s.id,"label":s.label,"search_type":s.search_type} for s in searches],
      "note":"Preview only. Email delivery requires an SMTP or transactional email provider."}

class RoomIn(BaseModel):
    title:str=Field(min_length=4,max_length=160)
    purpose:str=Field(default="",max_length=2000)
    topic:str=Field(default="General",max_length=100)

@router.get("/rooms")
def rooms(user:User|None=Depends(get_optional_user),db:Session=Depends(get_db)):
    rows=db.scalars(select(CollaborationRoom).where(CollaborationRoom.status=="open").order_by(CollaborationRoom.created_at.desc()).limit(100)).all()
    return [{"id":r.id,"title":r.title,"purpose":r.purpose,"topic":r.topic,"room_url":r.room_url,"host_id":r.owner_id,
        "host_name":(db.scalar(select(Profile.display_name).where(Profile.user_id==r.owner_id)) or "Crosslore member"),
        "members":db.scalar(select(func.count(CollaborationRoomMember.id)).where(CollaborationRoomMember.room_id==r.id)) or 0,
        "joined":bool(user and db.scalar(select(CollaborationRoomMember.id).where(CollaborationRoomMember.room_id==r.id,CollaborationRoomMember.user_id==user.id)))} for r in rows]

@router.post("/rooms",status_code=201)
def create_room(p:RoomIn,user:User=Depends(get_current_user),db:Session=Depends(get_db)):
    plans.enforce(db,user.id,"open_rooms",db.scalar(select(func.count(CollaborationRoom.id)).where(CollaborationRoom.owner_id==user.id,CollaborationRoom.status=="open")) or 0,"open rooms")
    slug=uuid.uuid4().hex
    row=CollaborationRoom(owner_id=user.id,title=p.title.strip(),purpose=p.purpose.strip(),topic=p.topic.strip(),room_url="https://meet.jit.si/crosslore-"+slug)
    db.add(row);db.flush();db.add(CollaborationRoomMember(room_id=row.id,user_id=user.id));db.commit();db.refresh(row)
    return {"id":row.id,"title":row.title,"purpose":row.purpose,"topic":row.topic,"room_url":row.room_url,"host_id":user.id,"members":1,"joined":True}

@router.post("/rooms/{room_id}/join")
def join_room(room_id:int,user:User=Depends(get_current_user),db:Session=Depends(get_db)):
    row=db.get(CollaborationRoom,room_id)
    if not row or row.status!="open":raise HTTPException(404,"Room is not available.")
    if not db.scalar(select(CollaborationRoomMember.id).where(CollaborationRoomMember.room_id==room_id,CollaborationRoomMember.user_id==user.id)):
        db.add(CollaborationRoomMember(room_id=room_id,user_id=user.id));db.commit()
    return {"joined":True,"room_url":row.room_url}

class MentorIn(BaseModel):
    topic:str=Field(min_length=4,max_length=180)
    message:str=Field(default="",max_length=2000)
    proposed_at:str=Field(default="",max_length=60)
    duration_minutes:int=Field(default=30,ge=15,le=120)

@router.get("/mentors")
def mentor_directory(q:str=Query(default="",max_length=100),user:User=Depends(get_current_user),db:Session=Depends(get_db)):
    rows=db.scalars(select(Profile).where(Profile.user_id!=user.id).order_by(Profile.updated_at.desc()).limit(200)).all()
    needle=q.strip().lower()
    out=[]
    for p in rows:
        blob=" ".join([p.display_name,p.headline,p.industry,p.role,p.location,p.about]).lower()
        if needle and needle not in blob: continue
        out.append({"user_id":p.user_id,"profile_id":p.id,"name":p.display_name,"headline":p.headline,"industry":p.industry,"location":p.location})
    return out[:50]

@router.get("/mentor-sessions")
def mentor_sessions(user:User=Depends(get_current_user),db:Session=Depends(get_db)):
    rows=db.scalars(select(MentorSession).where((MentorSession.mentor_id==user.id)|(MentorSession.requester_id==user.id)).order_by(MentorSession.created_at.desc()).limit(100)).all()
    return [{"id":r.id,"mentor_id":r.mentor_id,"requester_id":r.requester_id,"topic":r.topic,"message":r.message,"proposed_at":r.proposed_at,"duration_minutes":r.duration_minutes,"status":r.status,"direction":"received" if r.mentor_id==user.id else "sent"} for r in rows]

@router.post("/mentor-sessions/{mentor_id}",status_code=201)
def request_mentor(mentor_id:int,p:MentorIn,user:User=Depends(get_current_user),db:Session=Depends(get_db)):
    if mentor_id==user.id or not db.get(User,mentor_id):raise HTTPException(404,"Mentor not found.")
    row=MentorSession(mentor_id=mentor_id,requester_id=user.id,topic=p.topic.strip(),message=p.message.strip(),proposed_at=p.proposed_at.strip(),duration_minutes=p.duration_minutes)
    db.add(row);db.add(Notification(user_id=mentor_id,kind="mentor_session",message="You received a mentorship session request."));db.commit();db.refresh(row)
    return {"id":row.id,"status":row.status,"topic":row.topic}

class StatusIn(BaseModel):
    status:str=Field(pattern="^(accepted|declined|completed|cancelled)$")

@router.patch("/mentor-sessions/{session_id}")
def update_mentor_session(session_id:int,p:StatusIn,user:User=Depends(get_current_user),db:Session=Depends(get_db)):
    row=db.get(MentorSession,session_id)
    if not row or user.id not in (row.mentor_id,row.requester_id):raise HTTPException(404,"Session not found.")
    if user.id!=row.mentor_id and p.status in ("accepted","declined"):raise HTTPException(403,"Only the mentor can accept or decline.")
    row.status=p.status
    other=row.requester_id if user.id==row.mentor_id else row.mentor_id
    db.add(Notification(user_id=other,kind="mentor_session",message="A mentorship session request was updated: "+p.status))
    db.commit();return {"id":row.id,"status":row.status}

class SwapIn(BaseModel):
    offering:str=Field(min_length=2,max_length=300)
    seeking:str=Field(min_length=2,max_length=300)
    details:str=Field(default="",max_length=2000)

@router.get("/skill-swaps")
def skill_swaps(user:User|None=Depends(get_optional_user),db:Session=Depends(get_db)):
    rows=db.scalars(select(SkillSwapPost).where(SkillSwapPost.status=="open").order_by(SkillSwapPost.created_at.desc()).limit(100)).all()
    out=[]
    for r in rows:
        p=db.scalar(select(Profile).where(Profile.user_id==r.user_id))
        out.append({"id":r.id,"user_id":r.user_id,"profile_id":p.id if p else None,"name":p.display_name if p else "Crosslore member","headline":p.headline if p else "","offering":r.offering,"seeking":r.seeking,"details":r.details,"created_at":r.created_at,"is_mine":bool(user and user.id==r.user_id)})
    return out

@router.post("/skill-swaps",status_code=201)
def create_swap(p:SwapIn,user:User=Depends(get_current_user),db:Session=Depends(get_db)):
    row=SkillSwapPost(user_id=user.id,offering=p.offering.strip(),seeking=p.seeking.strip(),details=p.details.strip())
    db.add(row);db.commit();db.refresh(row);return {"id":row.id,"offering":row.offering,"seeking":row.seeking,"details":row.details,"is_mine":True}

class SwapInterestIn(BaseModel):
    message:str=Field(min_length=5,max_length=1000)

@router.post("/skill-swaps/{post_id}/interest",status_code=201)
def swap_interest(post_id:int,p:SwapInterestIn,user:User=Depends(get_current_user),db:Session=Depends(get_db)):
    row=db.get(SkillSwapPost,post_id)
    if not row or row.status!="open":raise HTTPException(404,"Skill swap is unavailable.")
    if row.user_id==user.id:raise HTTPException(409,"This is your own skill-swap post.")
    existing=db.scalar(select(SkillSwapInterest).where(SkillSwapInterest.post_id==post_id,SkillSwapInterest.interested_user_id==user.id))
    if existing:raise HTTPException(409,"You've already expressed interest.")
    db.add(SkillSwapInterest(post_id=post_id,interested_user_id=user.id,message=p.message.strip()))
    db.add(Notification(user_id=row.user_id,kind="skill_swap",message="Someone is interested in your skill swap."))
    db.commit();return {"sent":True}

@router.get("/skill-swaps/mine/interests")
def my_swap_interests(user:User=Depends(get_current_user),db:Session=Depends(get_db)):
    rows=db.scalars(select(SkillSwapInterest).join(SkillSwapPost,SkillSwapPost.id==SkillSwapInterest.post_id).where(SkillSwapPost.user_id==user.id).order_by(SkillSwapInterest.created_at.desc())).all()
    return [{"id":r.id,"post_id":r.post_id,"interested_user_id":r.interested_user_id,"message":r.message,"created_at":r.created_at} for r in rows]
