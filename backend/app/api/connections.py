from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy import or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from app.api.deps import get_current_user
from app.db import get_db
from app.models import ConnectionRequest, Notification, User

router = APIRouter(prefix="/connections", tags=["connections"])

class ConnectionCreate(BaseModel):
    receiver_id: int
    message: str = Field(default="", max_length=500)

class ConnectionDecision(BaseModel):
    status: str

def item(row: ConnectionRequest):
    return {"id": row.id, "sender_id": row.sender_id, "receiver_id": row.receiver_id, "status": row.status, "message": row.message, "created_at": row.created_at}

@router.post("/", status_code=status.HTTP_201_CREATED)
def send_request(payload: ConnectionCreate, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    if payload.receiver_id == user.id:
        raise HTTPException(status_code=400, detail="You cannot connect with yourself")
    if not db.get(User, payload.receiver_id):
        raise HTTPException(status_code=404, detail="Person not found")
    existing = db.scalar(select(ConnectionRequest).where(or_(
        (ConnectionRequest.sender_id == user.id) & (ConnectionRequest.receiver_id == payload.receiver_id),
        (ConnectionRequest.sender_id == payload.receiver_id) & (ConnectionRequest.receiver_id == user.id)
    )))
    if existing:
        raise HTTPException(status_code=409, detail="A connection request already exists")
    row = ConnectionRequest(sender_id=user.id, receiver_id=payload.receiver_id, message=payload.message)
    db.add(row)
    db.add(Notification(user_id=payload.receiver_id, kind="connection", message="You received a new connection request."))
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="A connection request already exists")
    db.refresh(row)
    return item(row)

@router.get("/")
def list_requests(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = db.scalars(select(ConnectionRequest).where(or_(ConnectionRequest.sender_id == user.id, ConnectionRequest.receiver_id == user.id)).order_by(ConnectionRequest.created_at.desc())).all()
    return [item(row) for row in rows]

@router.patch("/{request_id}")
def decide_request(request_id: int, payload: ConnectionDecision, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    if payload.status not in {"accepted", "declined"}:
        raise HTTPException(status_code=400, detail="Status must be accepted or declined")
    row = db.get(ConnectionRequest, request_id)
    if not row or row.receiver_id != user.id:
        raise HTTPException(status_code=404, detail="Request not found")
    if row.status != "pending":
        raise HTTPException(status_code=409, detail="This request has already been handled")
    row.status = payload.status
    db.commit()
    db.refresh(row)
    return item(row)
