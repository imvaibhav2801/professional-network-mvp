from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.api.deps import get_current_user
from app.core.security import create_access_token, hash_password, verify_password
from app.db import get_db
from app.models import Profile, User
from app.schemas.auth import LoginInput, RegisterInput, TokenOutput, UserOutput
import json

router = APIRouter(prefix="/auth", tags=["authentication"])

@router.post("/register", response_model=TokenOutput, status_code=status.HTTP_201_CREATED)
def register(payload: RegisterInput, db: Session = Depends(get_db)):
    if db.scalar(select(User).where(User.email == payload.email)):
        raise HTTPException(status_code=409, detail="An account with this email already exists")
    user = User(email=payload.email, password_hash=hash_password(payload.password))
    user.profile = Profile(display_name=payload.display_name, industry="", skills="[]", interests="[]", collaboration_goals="[]")
    db.add(user)
    db.commit()
    db.refresh(user)
    return TokenOutput(access_token=create_access_token(str(user.id)))

@router.post("/login", response_model=TokenOutput)
def login(payload: LoginInput, db: Session = Depends(get_db)):
    email = payload.email.strip().lower()
    user = db.scalar(select(User).where(User.email == email))
    if not user or not verify_password(payload.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Incorrect email or password")
    return TokenOutput(access_token=create_access_token(str(user.id)))

@router.get("/me", response_model=UserOutput)
def me(user: User = Depends(get_current_user)):
    return user
