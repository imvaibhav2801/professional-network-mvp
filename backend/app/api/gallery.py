"""Photo gallery of a person's work (up to 12 images per profile)."""
import base64
import binascii
import re
from fastapi import APIRouter, Body, Depends, HTTPException, Response
from sqlalchemy import func, select
from sqlalchemy.orm import Session
from app.api.deps import get_current_user, get_optional_user
from app.core import ratelimit
from app.db import get_db
from app.models import PortfolioImage, Profile, User
from app.services.visibility import blocked_ids, can_view_profile, members_only_ids

router = APIRouter(tags=["gallery"])
MAX_IMAGES, MAX_BYTES = 12, 6 * 1024 * 1024


def _sniff(data: bytes) -> str | None:
    if data.startswith(b"\xff\xd8\xff"): return "image/jpeg"
    if data.startswith(b"\x89PNG\r\n\x1a\n"): return "image/png"
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP": return "image/webp"
    return None


def _visible_profile(db: Session, profile_id: int, viewer: User | None) -> Profile:
    p = db.get(Profile, profile_id)
    if not p or not can_view_profile(db, viewer, p.user_id) or (viewer and p.user_id in blocked_ids(db, viewer.id)):
        raise HTTPException(404, "Profile not found")
    return p


def _item(row: PortfolioImage, profile_id: int) -> dict:
    return {"id": row.id, "caption": row.caption, "url": f"/api/v1/profiles/{profile_id}/gallery/{row.id}"}


@router.get("/profiles/{profile_id}/gallery")
def list_gallery(profile_id: int, viewer: User | None = Depends(get_optional_user), db: Session = Depends(get_db)):
    p = _visible_profile(db, profile_id, viewer)
    rows = db.scalars(select(PortfolioImage).where(PortfolioImage.user_id == p.user_id).order_by(PortfolioImage.id.asc())).all()
    return [_item(r, p.id) for r in rows]


@router.get("/profiles/{profile_id}/gallery/{image_id}")
def get_image(profile_id: int, image_id: int, viewer: User | None = Depends(get_optional_user), db: Session = Depends(get_db)):
    p = _visible_profile(db, profile_id, viewer)
    row = db.get(PortfolioImage, image_id)
    if not row or row.user_id != p.user_id:
        raise HTTPException(404, "Image not found")
    private = p.user_id in members_only_ids(db)
    return Response(content=row.data, media_type=row.content_type, headers={"Cache-Control": "private, max-age=300" if private else "public, max-age=300", "X-Content-Type-Options": "nosniff"})


@router.post("/profiles/me/gallery", status_code=201)
def add_image(payload: dict = Body(...), user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    ratelimit.check(f"gallery:{user.id}", 40, 3600)
    profile = db.scalar(select(Profile).where(Profile.user_id == user.id))
    if not profile:
        raise HTTPException(409, "Create your profile first.")
    if (db.scalar(select(func.count(PortfolioImage.id)).where(PortfolioImage.user_id == user.id)) or 0) >= MAX_IMAGES:
        raise HTTPException(413, f"You can add up to {MAX_IMAGES} photos. Remove one to add another.")
    m = re.fullmatch(r"data:image/(?:jpeg|png|webp);base64,([A-Za-z0-9+/=]+)", str(payload.get("data_url", "")))
    if not m:
        raise HTTPException(422, "Choose a JPEG, PNG or WebP image.")
    try:
        data = base64.b64decode(m.group(1), validate=True)
    except binascii.Error:
        raise HTTPException(422, "The image could not be read.")
    kind = _sniff(data)
    if not kind:
        raise HTTPException(422, "Choose a JPEG, PNG or WebP image.")
    if len(data) > MAX_BYTES:
        raise HTTPException(413, "This image is too large. Choose one under 6 MB.")
    row = PortfolioImage(user_id=user.id, caption=str(payload.get("caption", "")).strip()[:200], content_type=kind, data=data)
    db.add(row)
    db.commit()
    db.refresh(row)
    return _item(row, profile.id)


@router.patch("/profiles/me/gallery/{image_id}")
def edit_caption(image_id: int, payload: dict = Body(...), user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    row = db.get(PortfolioImage, image_id)
    profile = db.scalar(select(Profile).where(Profile.user_id == user.id))
    if not row or row.user_id != user.id or not profile:
        raise HTTPException(404, "Image not found")
    row.caption = str(payload.get("caption", "")).strip()[:200]
    db.commit()
    return _item(row, profile.id)


@router.delete("/profiles/me/gallery/{image_id}", status_code=204)
def delete_image(image_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    row = db.get(PortfolioImage, image_id)
    if not row or row.user_id != user.id:
        raise HTTPException(404, "Image not found")
    db.delete(row)
    db.commit()
