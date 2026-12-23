from datetime import datetime, timezone
import asyncio
import json
from fastapi import APIRouter, Body, Depends, HTTPException, Query, WebSocket, WebSocketDisconnect
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.api.deps import get_current_user, get_optional_user
from app.services.feed import serialize_posts
from app.db import get_db
from app.models import Block, Event, EventRSVP, Group, GroupMember, MentorshipRequest, Notification, Opportunity, Post, Profile, Project, ProjectJoinRequest, Report, SavedOpportunity, User, Message, SecuritySession
from app.services.reputation import award_points
from app.db import SessionLocal
from app.core.config import settings
from app.core.security import jwt
from redis.asyncio import Redis

router = APIRouter(tags=["community"])

class DirectMessageHub:
    def __init__(self):
        self.connections: dict[int, set[WebSocket]] = {}

    async def connect(self, user_id: int, socket: WebSocket):
        await socket.accept()
        self.connections.setdefault(user_id, set()).add(socket)

    def disconnect(self, user_id: int, socket: WebSocket):
        sockets = self.connections.get(user_id)
        if sockets:
            sockets.discard(socket)
            if not sockets:
                self.connections.pop(user_id, None)

    async def publish(self, user_id: int, event: dict):
        dead = []
        for socket in tuple(self.connections.get(user_id, set())):
            try:
                await socket.send_json(event)
            except Exception:
                dead.append(socket)
        for socket in dead:
            self.disconnect(user_id, socket)

direct_message_hub = DirectMessageHub()

def notify(db: Session, user_id: int, kind: str, message: str):
    db.add(Notification(user_id=user_id, kind=kind, message=message))

@router.get("/posts")
def list_posts(limit: int = Query(30, ge=1, le=100), tag: str = Query(default="", max_length=60), user: User | None = Depends(get_optional_user), db: Session = Depends(get_db)):
    statement = select(Post).order_by(Post.created_at.desc()).limit(limit)
    clean_tag = "".join(ch for ch in tag if ch.isalnum() or ch == "_")
    if clean_tag:
        statement = statement.where(Post.body.ilike(f"%#{clean_tag}%"))
    rows = db.scalars(statement).all()
    return serialize_posts(db, list(rows), user)

@router.post("/posts", status_code=201)
def create_post(payload: dict = Body(...), user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    body = str(payload.get("body", "")).strip()
    if not body or len(body) > 4000:
        raise HTTPException(422, "Post must contain 1–4000 characters")
    post = Post(author_id=user.id, body=body, topic=str(payload.get("topic", ""))[:100])
    db.add(post); db.flush()
    award_points(db, user.id, "post:daily:" + datetime.now(timezone.utc).date().isoformat(), 3, "Shared a professional post")
    db.commit(); db.refresh(post)
    return {"id": post.id, "body": post.body, "topic": post.topic, "created_at": post.created_at}

@router.get("/events")
def list_events(db: Session = Depends(get_db)):
    return [{"id": e.id, "title": e.title, "description": e.description, "topic": e.topic, "location": e.location, "starts_at": e.starts_at, "host_id": e.host_id} for e in db.scalars(select(Event).order_by(Event.created_at.desc())).all()]

@router.post("/events", status_code=201)
def create_event(payload: dict = Body(...), user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    title = str(payload.get("title", "")).strip()
    if not title or len(title) > 160: raise HTTPException(422, "Event title is required")
    event = Event(host_id=user.id, title=title, description=str(payload.get("description", ""))[:3000], topic=str(payload.get("topic", ""))[:100], location=str(payload.get("location", "Online"))[:160], starts_at=str(payload.get("starts_at", ""))[:40])
    db.add(event); db.flush()
    award_points(db, user.id, f"event:create:{event.id}", 5, "Organised a professional event")
    db.commit(); db.refresh(event)
    return {"id": event.id, "title": event.title}

@router.post("/events/{event_id}/rsvp")
def rsvp_event(event_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    event = db.get(Event, event_id)
    if not event: raise HTTPException(404, "Event not found")
    existing = db.scalar(select(EventRSVP).where(EventRSVP.event_id == event_id, EventRSVP.user_id == user.id))
    if existing: db.delete(existing); result = "cancelled"
    else: db.add(EventRSVP(event_id=event_id, user_id=user.id)); result = "joined"
    db.commit()
    return {"status": result}

@router.get("/projects")
def list_projects(user: User | None = Depends(get_optional_user), db: Session = Depends(get_db)):
    projects = db.scalars(select(Project).order_by(Project.created_at.desc())).all()
    ids = [p.id for p in projects]
    owners = {x.user_id: x.display_name for x in db.scalars(select(Profile).where(Profile.user_id.in_([p.owner_id for p in projects]))).all()} if projects else {}
    requests = db.scalars(select(ProjectJoinRequest).where(ProjectJoinRequest.project_id.in_(ids))).all() if ids else []
    out = []
    for p in projects:
        mine = next((r.status for r in requests if r.project_id == p.id and user and r.user_id == user.id), None)
        out.append({"id": p.id, "title": p.title, "description": p.description, "skills_needed": json.loads(p.skills_needed or "[]"), "status": p.status, "owner_id": p.owner_id, "owner_name": owners.get(p.owner_id, "Crosslore member"),
                    "members": sum(1 for r in requests if r.project_id == p.id and r.status == "accepted"),
                    "pending_requests": sum(1 for r in requests if r.project_id == p.id and r.status == "pending") if user and user.id == p.owner_id else None,
                    "my_request": mine, "is_owner": bool(user and user.id == p.owner_id)})
    return out

@router.post("/projects", status_code=201)
def create_project(payload: dict = Body(...), user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    title = str(payload.get("title", "")).strip()
    if not title or len(title) > 160: raise HTTPException(422, "Project title is required")
    skills = payload.get("skills_needed", [])
    if not isinstance(skills, list): raise HTTPException(422, "skills_needed must be a list")
    project = Project(owner_id=user.id, title=title, description=str(payload.get("description", ""))[:3000], skills_needed=json.dumps([str(x)[:60] for x in skills[:30]]))
    db.add(project); db.commit(); db.refresh(project)
    return {"id": project.id, "title": project.title}

@router.post("/mentorship/{mentor_id}", status_code=201)
def request_mentorship(mentor_id: int, payload: dict = Body(default={}), user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    if mentor_id == user.id or not db.get(User, mentor_id): raise HTTPException(404, "Mentor not found")
    request = MentorshipRequest(requester_id=user.id, mentor_id=mentor_id, message=str(payload.get("message", ""))[:1000])
    db.add(request); notify(db, mentor_id, "mentorship", "You received a mentorship request.")
    db.commit(); db.refresh(request)
    return {"id": request.id, "status": request.status}

@router.get("/notifications")
def list_notifications(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = db.scalars(select(Notification).where(Notification.user_id == user.id).order_by(Notification.created_at.desc()).limit(100)).all()
    return [{"id": n.id, "kind": n.kind, "message": n.message, "is_read": n.is_read, "created_at": n.created_at} for n in rows]

@router.patch("/notifications/{notification_id}/read")
def read_notification(notification_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    item = db.get(Notification, notification_id)
    if not item or item.user_id != user.id: raise HTTPException(404, "Notification not found")
    item.is_read = True; db.commit()
    return {"status": "read"}

@router.post("/safety/block/{target_id}")
def block_user(target_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    if target_id == user.id or not db.get(User, target_id): raise HTTPException(404, "User not found")
    existing = db.scalar(select(Block).where(Block.blocker_id == user.id, Block.blocked_id == target_id))
    if not existing: db.add(Block(blocker_id=user.id, blocked_id=target_id)); db.commit()
    return {"status": "blocked"}

@router.post("/safety/report/{target_id}", status_code=201)
def report_user(target_id: int, payload: dict = Body(...), user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    if target_id == user.id or not db.get(User, target_id): raise HTTPException(404, "User not found")
    reason = str(payload.get("reason", "")).strip()
    if not reason: raise HTTPException(422, "A report reason is required")
    report = Report(reporter_id=user.id, reported_user_id=target_id, reason=reason[:80], details=str(payload.get("details", ""))[:1000])
    db.add(report); db.commit()
    return {"status": "submitted"}

@router.get("/messages/{other_user_id}")
def conversation(other_user_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    from app.models import Message
    if not db.get(User, other_user_id): raise HTTPException(404, "User not found")
    rows = db.scalars(select(Message).where(((Message.sender_id == user.id) & (Message.receiver_id == other_user_id)) | ((Message.sender_id == other_user_id) & (Message.receiver_id == user.id))).order_by(Message.created_at.asc()).limit(300)).all()
    for item in rows:
        if item.receiver_id == user.id: item.is_read = True
    db.commit()
    return [{"id": m.id, "sender_id": m.sender_id, "receiver_id": m.receiver_id, "body": m.body, "is_read": m.is_read, "created_at": m.created_at} for m in rows]

@router.post("/messages/{other_user_id}", status_code=201)
async def send_message(other_user_id: int, payload: dict = Body(...), user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    from app.models import Message
    if other_user_id == user.id or not db.get(User, other_user_id): raise HTTPException(404, "Recipient not found")
    blocked = db.scalar(select(Block).where(((Block.blocker_id == other_user_id) & (Block.blocked_id == user.id)) | ((Block.blocker_id == user.id) & (Block.blocked_id == other_user_id))))
    if blocked: raise HTTPException(403, "Messaging is unavailable for this user")
    body = str(payload.get("body", "")).strip()
    # Voice notes are stored as compact data URLs in the existing message body,
    # avoiding a schema migration while keeping strict size/type validation.
    if body.startswith("crosslore-audio:"):
        import base64, binascii, re
        match = re.fullmatch(r"crosslore-audio:(audio/webm|audio/ogg|audio/mp4|audio/mpeg);base64,([A-Za-z0-9+/=]+)", body)
        if not match:
            raise HTTPException(422, "Unsupported voice note format")
        try:
            audio_bytes = base64.b64decode(match.group(2), validate=True)
        except binascii.Error:
            raise HTTPException(422, "Voice note could not be read")
        if not audio_bytes or len(audio_bytes) > 1_200_000:
            raise HTTPException(413, "Voice notes must be under 1.2 MB")
    elif not body or len(body) > 4000:
        raise HTTPException(422, "Message must contain 1–4000 characters")
    item = Message(sender_id=user.id, receiver_id=other_user_id, body=body)
    db.add(item); notify(db, other_user_id, "message", "You received a new message.")
    award_points(db, user.id, f"conversation:first:{min(user.id, other_user_id)}:{max(user.id, other_user_id)}", 5, "Started a professional conversation")
    db.commit(); db.refresh(item)
    event = {"type": "message", "id": item.id, "sender_id": user.id, "body": item.body, "created_at": item.created_at.isoformat()}
    if settings.redis_url:
        redis_client = Redis.from_url(settings.redis_url, decode_responses=True)
        try:
            await redis_client.publish(f"crosslore:dm:{other_user_id}", json.dumps(event))
        finally:
            await redis_client.aclose()
    else:
        await direct_message_hub.publish(other_user_id, event)
    return {"id": item.id, "body": item.body, "created_at": item.created_at}



@router.websocket("/messages/ws")
async def direct_messages_socket(websocket: WebSocket, token: str = Query(...)):
    """Push new direct messages to a signed-in member; no polling loop."""
    user_id = None
    try:
        claims = jwt.decode(token, settings.jwt_secret, algorithms=[settings.jwt_algorithm])
        user_id = int(claims.get("sub", ""))
        session_id = claims.get("jti")
        if not session_id:
            await websocket.close(code=4401)
            return
        with SessionLocal() as db:
            account = db.get(User, user_id)
            session = db.get(SecuritySession, session_id)
            if not account or not account.is_active or not session or session.user_id != user_id or session.revoked_at is not None:
                await websocket.close(code=4401)
                return
        redis_client = None
        pubsub = None
        listener_task = None
        if settings.redis_url:
            redis_client = Redis.from_url(settings.redis_url, decode_responses=True)
            pubsub = redis_client.pubsub()
            await pubsub.subscribe(f"crosslore:dm:{user_id}")
            async def relay_events():
                async for event in pubsub.listen():
                    if event.get("type") == "message":
                        await websocket.send_text(event["data"])
            listener_task = asyncio.create_task(relay_events())
        else:
            await direct_message_hub.connect(user_id, websocket)
        try:
            while True:
                try:
                    await asyncio.wait_for(websocket.receive_text(), timeout=30)
                except asyncio.TimeoutError:
                    with SessionLocal() as db:
                        session = db.get(SecuritySession, session_id)
                        account = db.get(User, user_id)
                        if not account or not account.is_active or not session or session.revoked_at is not None:
                            await websocket.close(code=4401)
                            return
                        session.last_seen_at = datetime.now(timezone.utc)
                        db.commit()
        finally:
            if listener_task:
                listener_task.cancel()
                try: await listener_task
                except asyncio.CancelledError: pass
            if pubsub:
                await pubsub.aclose()
            if redis_client:
                await redis_client.aclose()
    except WebSocketDisconnect:
        pass
    except Exception:
        try:
            await websocket.close(code=4401)
        except Exception:
            pass
    finally:
        if user_id is not None:
            direct_message_hub.disconnect(user_id, websocket)

@router.get("/groups")
def list_groups(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    groups = db.scalars(select(Group).order_by(Group.created_at.desc())).all()
    result = []
    for group in groups:
        count = db.query(GroupMember).filter(GroupMember.group_id == group.id).count()
        membership = db.scalar(select(GroupMember).where(GroupMember.group_id == group.id, GroupMember.user_id == user.id))
        result.append({"id": group.id, "name": group.name, "description": group.description, "category": group.category, "owner_id": group.owner_id, "members": count, "joined": membership is not None})
    return result

@router.post("/groups", status_code=201)
def create_group(payload: dict = Body(...), user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    name = str(payload.get("name", "")).strip()
    if not name or len(name) > 100:
        raise HTTPException(422, "Group name is required (maximum 100 characters).")
    group = Group(owner_id=user.id, name=name, description=str(payload.get("description", ""))[:2000], category=str(payload.get("category", "Community"))[:80])
    db.add(group)
    db.flush()
    db.add(GroupMember(group_id=group.id, user_id=user.id, role="owner"))
    award_points(db, user.id, f"group:create:{group.id}", 5, "Created a professional community")
    db.commit()
    db.refresh(group)
    return {"id": group.id, "name": group.name, "description": group.description, "category": group.category, "owner_id": group.owner_id, "members": 1, "joined": True}

@router.post("/groups/{group_id}/join")
def join_group(group_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    group = db.get(Group, group_id)
    if not group:
        raise HTTPException(404, "Group not found.")
    membership = db.scalar(select(GroupMember).where(GroupMember.group_id == group_id, GroupMember.user_id == user.id))
    if membership:
        db.delete(membership)
        status = "left"
    else:
        db.add(GroupMember(group_id=group_id, user_id=user.id))
        award_points(db, user.id, f"group:join:{group_id}", 3, "Joined a professional community")
        status = "joined"
    db.commit()
    count = db.query(GroupMember).filter(GroupMember.group_id == group_id).count()
    return {"status": status, "members": count}


@router.get("/groups/{group_id}/messages")
def list_group_messages(group_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    from app.models import GroupMessage
    group = db.get(Group, group_id)
    if not group:
        raise HTTPException(404, "Group not found.")
    member = db.scalar(select(GroupMember).where(GroupMember.group_id == group_id, GroupMember.user_id == user.id))
    if not member:
        raise HTTPException(403, "Join this group to view its conversation.")
    rows = db.scalars(select(GroupMessage).where(GroupMessage.group_id == group_id).order_by(GroupMessage.created_at.asc()).limit(300)).all()
    output = []
    for message in rows:
        sender = db.get(User, message.sender_id)
        profile = sender.profile if sender else None
        output.append({"id": message.id, "sender_id": message.sender_id, "sender_name": profile.display_name if profile else (sender.email if sender else "Member"), "body": message.body, "created_at": message.created_at})
    return output

@router.post("/groups/{group_id}/messages", status_code=201)
def send_group_message(group_id: int, payload: dict = Body(...), user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    from app.models import GroupMessage
    group = db.get(Group, group_id)
    if not group:
        raise HTTPException(404, "Group not found.")
    member = db.scalar(select(GroupMember).where(GroupMember.group_id == group_id, GroupMember.user_id == user.id))
    if not member:
        raise HTTPException(403, "Join this group before sending messages.")
    body = str(payload.get("body", "")).strip()
    if not body or len(body) > 4000:
        raise HTTPException(422, "Message must contain 1–4000 characters.")
    message = GroupMessage(group_id=group_id, sender_id=user.id, body=body)
    db.add(message)
    award_points(db, user.id, "group:chat:" + str(group_id) + ":" + datetime.now(timezone.utc).date().isoformat(), 2, "Contributed to a group discussion")
    db.commit()
    db.refresh(message)
    profile = user.profile
    return {"id": message.id, "sender_id": user.id, "sender_name": profile.display_name if profile else user.email, "body": message.body, "created_at": message.created_at}


@router.get("/meetings")
def list_meetings(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    from app.models import Meeting, MeetingInvite
    hosted = db.scalars(select(Meeting).where(Meeting.host_id == user.id)).all()
    invites = db.scalars(select(MeetingInvite).where(MeetingInvite.invitee_id == user.id)).all()
    meeting_ids = {item.meeting_id for item in invites}
    invited = db.scalars(select(Meeting).where(Meeting.id.in_(meeting_ids))).all() if meeting_ids else []
    meetings = {item.id: item for item in [*hosted, *invited]}
    return [{"id": m.id, "title": m.title, "description": m.description, "starts_at": m.starts_at, "room_url": m.room_url, "host_id": m.host_id, "hosted_by_me": m.host_id == user.id, "invite_status": next((i.status for i in invites if i.meeting_id == m.id), "host" if m.host_id == user.id else "pending")} for m in sorted(meetings.values(), key=lambda x: x.starts_at)]

@router.post("/meetings", status_code=201)
def create_meeting(payload: dict = Body(...), user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    from app.models import Meeting, MeetingInvite
    title = str(payload.get("title", "")).strip()
    starts_at = str(payload.get("starts_at", "")).strip()
    room_url = str(payload.get("room_url", "")).strip()
    invitees = payload.get("invitee_ids", [])
    if not title or len(title) > 160:
        raise HTTPException(422, "Meeting title is required (maximum 160 characters).")
    if not starts_at:
        raise HTTPException(422, "Choose a meeting date and time.")
    if not room_url.startswith(f"https://{settings.jitsi_domain}/"):
        raise HTTPException(422, "Use the configured Crosslore meeting room host.")
    if not isinstance(invitees, list) or len(invitees) > 50:
        raise HTTPException(422, "Invite up to 50 members.")
    meeting = Meeting(host_id=user.id, title=title, description=str(payload.get("description", ""))[:2000], starts_at=starts_at[:40], room_url=room_url[:500])
    db.add(meeting)
    db.flush()
    award_points(db, user.id, f"meeting:host:{meeting.id}", 5, "Organised a professional meeting")
    for raw_id in set(invitees):
        try:
            invitee_id = int(raw_id)
        except (TypeError, ValueError):
            continue
        if invitee_id == user.id or not db.get(User, invitee_id):
            continue
        db.add(MeetingInvite(meeting_id=meeting.id, invitee_id=invitee_id))
        notify(db, invitee_id, "meeting", f"You were invited to: {title[:220]}")
    db.commit()
    db.refresh(meeting)
    return {"id": meeting.id, "title": meeting.title, "starts_at": meeting.starts_at, "room_url": meeting.room_url}

@router.post("/meetings/{meeting_id}/respond")
def respond_to_meeting(meeting_id: int, payload: dict = Body(...), user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    from app.models import Meeting, MeetingInvite
    meeting = db.get(Meeting, meeting_id)
    invite = db.scalar(select(MeetingInvite).where(MeetingInvite.meeting_id == meeting_id, MeetingInvite.invitee_id == user.id))
    if not meeting or not invite:
        raise HTTPException(404, "Meeting invitation not found.")
    status = str(payload.get("status", "")).lower()
    if status not in {"accepted", "declined"}:
        raise HTTPException(422, "Choose accepted or declined.")
    invite.status = status
    db.commit()
    return {"status": invite.status}


@router.get("/opportunities")
def list_opportunities(category: str = Query(default=""), q: str = Query(default="", max_length=100), user: User | None = Depends(get_optional_user), db: Session = Depends(get_db)):
    statement = select(Opportunity).order_by(Opportunity.created_at.desc()).limit(200)
    if category and category.lower() != "all":
        statement = statement.where(Opportunity.category == category)
    rows = db.scalars(statement).all()
    flags = {s.opportunity_id: s for s in db.scalars(select(SavedOpportunity).where(SavedOpportunity.user_id == user.id)).all()} if user else {}
    needle = q.strip().lower()
    if needle:
        rows = [item for item in rows if needle in " ".join([item.title, item.category, item.opportunity_type, item.organizer, item.description, item.eligibility, item.location]).lower()]
    return [{"id": item.id, "title": item.title, "category": item.category, "opportunity_type": item.opportunity_type, "organizer": item.organizer, "description": item.description, "eligibility": item.eligibility, "location": item.location, "deadline": item.deadline, "apply_url": item.apply_url, "is_verified": item.is_verified, "created_at": item.created_at, "saved": bool(flags.get(item.id) and flags[item.id].saved), "applied": bool(flags.get(item.id) and flags[item.id].applied)} for item in rows]


@router.post("/opportunities", status_code=201)
def create_opportunity(payload: dict = Body(...), user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    title = str(payload.get("title", "")).strip()
    apply_url = str(payload.get("apply_url", "")).strip()
    if not title or len(title) > 180:
        raise HTTPException(422, "Add a title (maximum 180 characters).")
    if not apply_url.startswith(("https://", "http://")) or len(apply_url) > 1000:
        raise HTTPException(422, "Add a valid application or official information URL.")
    item = Opportunity(
        organizer_id=user.id, title=title,
        category=str(payload.get("category", "Other"))[:80],
        opportunity_type=str(payload.get("opportunity_type", "Competition"))[:80],
        organizer=str(payload.get("organizer", ""))[:160],
        description=str(payload.get("description", ""))[:4000],
        eligibility=str(payload.get("eligibility", ""))[:2000],
        location=str(payload.get("location", "Online"))[:160],
        deadline=str(payload.get("deadline", ""))[:40], apply_url=apply_url,
    )
    db.add(item); db.commit(); db.refresh(item)
    return {"id": item.id, "title": item.title, "category": item.category, "opportunity_type": item.opportunity_type, "organizer": item.organizer, "description": item.description, "eligibility": item.eligibility, "location": item.location, "deadline": item.deadline, "apply_url": item.apply_url, "is_verified": item.is_verified, "created_at": item.created_at}

@router.get("/groups/{group_id}/members")
def list_group_members(group_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    group = db.get(Group, group_id)
    if not group:
        raise HTTPException(404, "Group not found.")
    membership = db.scalar(select(GroupMember).where(GroupMember.group_id == group_id, GroupMember.user_id == user.id))
    if not membership:
        raise HTTPException(403, "Join this community to view its members.")
    rows = db.scalars(select(GroupMember).where(GroupMember.group_id == group_id).order_by(GroupMember.created_at.asc())).all()
    result = []
    for row in rows:
        member_user = db.get(User, row.user_id)
        profile = member_user.profile if member_user else None
        result.append({"user_id": row.user_id, "display_name": profile.display_name if profile else (member_user.email if member_user else "Member"), "headline": profile.headline if profile else "", "role": row.role, "is_me": row.user_id == user.id})
    return result


@router.post("/groups/{group_id}/members", status_code=201)
def add_group_members(group_id: int, payload: dict = Body(...), user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    group = db.get(Group, group_id)
    if not group:
        raise HTTPException(404, "Community not found.")
    actor = db.scalar(select(GroupMember).where(GroupMember.group_id == group_id, GroupMember.user_id == user.id))
    if not actor or actor.role not in {"owner", "admin"}:
        raise HTTPException(403, "Only community owners and admins can add members.")
    raw_ids = payload.get("user_ids", [])
    if not isinstance(raw_ids, list) or not raw_ids or len(raw_ids) > 50:
        raise HTTPException(422, "Select between 1 and 50 people to add.")
    added = []
    for raw_id in set(raw_ids):
        try:
            target_id = int(raw_id)
        except (TypeError, ValueError):
            continue
        if target_id == user.id or not db.get(User, target_id):
            continue
        exists = db.scalar(select(GroupMember).where(GroupMember.group_id == group_id, GroupMember.user_id == target_id))
        if exists:
            continue
        db.add(GroupMember(group_id=group_id, user_id=target_id))
        notify(db, target_id, "group", f"You were added to the community: {group.name[:220]}")
        added.append(target_id)
    db.commit()
    return {"status": "added", "added_user_ids": added, "members": db.query(GroupMember).filter(GroupMember.group_id == group_id).count()}


# In-process WebSocket fan-out for live community chat. Messages are persisted before broadcast.
class CommunitySocketHub:
    def __init__(self):
        self.rooms: dict[int, set[WebSocket]] = {}

    async def connect(self, group_id: int, socket: WebSocket):
        await socket.accept()
        self.rooms.setdefault(group_id, set()).add(socket)

    def disconnect(self, group_id: int, socket: WebSocket):
        self.rooms.get(group_id, set()).discard(socket)
        if not self.rooms.get(group_id):
            self.rooms.pop(group_id, None)

    async def broadcast(self, group_id: int, payload: dict):
        # Redis Pub/Sub fans events out across Render instances when REDIS_URL is configured.
        if settings.redis_url:
            client = Redis.from_url(settings.redis_url, decode_responses=True)
            try:
                await client.publish(f"crosslore:group:{group_id}", json.dumps(payload, default=str))
            finally:
                await client.aclose()
            return
        stale = []
        for socket in list(self.rooms.get(group_id, set())):
            try:
                await socket.send_json(payload)
            except Exception:
                stale.append(socket)
        for socket in stale:
            self.disconnect(group_id, socket)

community_hub = CommunitySocketHub()


@router.websocket("/groups/{group_id}/ws")
async def group_chat_socket(websocket: WebSocket, group_id: int, token: str = Query(...)):
    db = SessionLocal()
    socket_user = None
    redis_client = None
    pubsub = None
    listener_task = None
    try:
        try:
            claims = jwt.decode(token, settings.jwt_secret, algorithms=[settings.jwt_algorithm])
            socket_user_id = int(claims.get("sub", ""))
            socket_user = db.get(User, socket_user_id)
        except Exception:
            socket_user = None
        membership = db.scalar(select(GroupMember).where(GroupMember.group_id == group_id, GroupMember.user_id == socket_user.id)) if socket_user else None
        if not socket_user or not socket_user.is_active or not membership or not db.get(Group, group_id):
            await websocket.close(code=4403)
            return
        await community_hub.connect(group_id, websocket)
        if settings.redis_url:
            redis_client = Redis.from_url(settings.redis_url, decode_responses=True)
            pubsub = redis_client.pubsub()
            await pubsub.subscribe(f"crosslore:group:{group_id}")
            async def relay_redis_events():
                async for event in pubsub.listen():
                    if event.get("type") == "message":
                        await websocket.send_text(event["data"])
            listener_task = asyncio.create_task(relay_redis_events())
        profile = socket_user.profile
        sender_name = profile.display_name if profile else socket_user.email
        while True:
            data = await websocket.receive_json()
            body = str(data.get("body", "")).strip() if isinstance(data, dict) else ""
            if not body or len(body) > 4000:
                await websocket.send_json({"type": "error", "message": "Message must contain 1–4000 characters."})
                continue
            # Refresh membership each message so removed members lose access immediately.
            current_member = db.scalar(select(GroupMember).where(GroupMember.group_id == group_id, GroupMember.user_id == socket_user.id))
            if not current_member:
                await websocket.close(code=4403)
                break
            from app.models import GroupMessage
            message = GroupMessage(group_id=group_id, sender_id=socket_user.id, body=body)
            db.add(message)
            db.commit()
            db.refresh(message)
            result = {"type": "message", "id": message.id, "sender_id": socket_user.id, "sender_name": sender_name, "body": body, "created_at": message.created_at.isoformat()}
            await community_hub.broadcast(group_id, result)
    except WebSocketDisconnect:
        pass
    except Exception:
        try:
            await websocket.close(code=1011)
        except Exception:
            pass
    finally:
        if listener_task:
            listener_task.cancel()
            try:
                await listener_task
            except asyncio.CancelledError:
                pass
            except Exception:
                pass
        if pubsub:
            await pubsub.aclose()
        if redis_client:
            await redis_client.aclose()
        community_hub.disconnect(group_id, websocket)
        db.close()


@router.patch("/groups/{group_id}/members/{member_id}/role")
def update_group_member_role(group_id: int, member_id: int, payload: dict = Body(...), user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    group = db.get(Group, group_id)
    if not group:
        raise HTTPException(404, "Community not found.")
    actor = db.scalar(select(GroupMember).where(GroupMember.group_id == group_id, GroupMember.user_id == user.id))
    target = db.scalar(select(GroupMember).where(GroupMember.group_id == group_id, GroupMember.user_id == member_id))
    if not actor or actor.role != "owner":
        raise HTTPException(403, "Only the community owner can change member roles.")
    if not target:
        raise HTTPException(404, "Community member not found.")
    if member_id == group.owner_id:
        raise HTTPException(400, "The community owner role cannot be changed here.")
    role = str(payload.get("role", "")).lower()
    if role not in {"admin", "moderator", "member"}:
        raise HTTPException(422, "Choose admin, moderator or member.")
    target.role = role
    db.commit()
    return {"user_id": member_id, "role": target.role}


@router.delete("/groups/{group_id}/members/{member_id}")
def remove_group_member(group_id: int, member_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    group = db.get(Group, group_id)
    if not group:
        raise HTTPException(404, "Community not found.")
    actor = db.scalar(select(GroupMember).where(GroupMember.group_id == group_id, GroupMember.user_id == user.id))
    target = db.scalar(select(GroupMember).where(GroupMember.group_id == group_id, GroupMember.user_id == member_id))
    if not actor or not target:
        raise HTTPException(404, "Community member not found.")
    if member_id == group.owner_id:
        raise HTTPException(400, "The community owner cannot be removed.")
    if actor.role == "owner" or (actor.role == "admin" and target.role in {"moderator", "member"}) or (actor.role == "moderator" and target.role == "member") or member_id == user.id:
        db.delete(target)
        db.commit()
        return {"status": "removed"}
    raise HTTPException(403, "You do not have permission to remove this member.")


@router.post("/groups/{group_id}/meetings", status_code=201)
async def create_group_meeting(group_id: int, payload: dict = Body(...), user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    from app.models import Meeting, MeetingInvite, GroupMessage
    group = db.get(Group, group_id)
    member = db.scalar(select(GroupMember).where(GroupMember.group_id == group_id, GroupMember.user_id == user.id))
    if not group or not member:
        raise HTTPException(404, "Community not found or you are not a member.")
    if member.role not in {"owner", "admin", "moderator"}:
        raise HTTPException(403, "Only community admins and moderators can schedule group meetings.")
    title = str(payload.get("title", "")).strip()
    starts_at = str(payload.get("starts_at", "")).strip()
    if not title or len(title) > 160 or not starts_at:
        raise HTTPException(422, "Meeting title and date/time are required.")
    room_url = f"https://{settings.jitsi_domain}/Crosslore-" + __import__("secrets").token_urlsafe(9)
    meeting = Meeting(host_id=user.id, title=title, description=str(payload.get("description", ""))[:2000], starts_at=starts_at[:40], room_url=room_url)
    db.add(meeting)
    db.flush()
    member_rows = db.scalars(select(GroupMember).where(GroupMember.group_id == group_id, GroupMember.user_id != user.id)).all()
    for row in member_rows:
        db.add(MeetingInvite(meeting_id=meeting.id, invitee_id=row.user_id))
        notify(db, row.user_id, "meeting", f"Community meeting invitation: {title[:180]} ({group.name[:100]})")
    message = GroupMessage(group_id=group_id, sender_id=user.id, body=f"📅 MEETING_INVITE:{meeting.id}:{title}:{starts_at}")
    db.add(message)
    db.commit()
    db.refresh(meeting)
    db.refresh(message)
    profile = user.profile
    await community_hub.broadcast(group_id, {"type": "message", "id": message.id, "sender_id": user.id, "sender_name": profile.display_name if profile else user.email, "body": message.body, "created_at": message.created_at.isoformat()})
    return {"id": meeting.id, "title": meeting.title, "starts_at": meeting.starts_at, "room_url": meeting.room_url, "invited_members": len(member_rows)}
