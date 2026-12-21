"""Your data, your call: download everything we hold about you, or delete the account."""
import json
import secrets
from datetime import date, datetime
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import Response
from pydantic import BaseModel, Field
from sqlalchemy import or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from app.api.deps import get_current_user
from app.core import ratelimit
from app.core.security import hash_password, verify_password
from app.db import get_db
from app.models import Base, Profile, TwoFactor, User

router = APIRouter(prefix="/account-data", tags=["account-data"])

# Columns that mean "this row belongs to / was made by the member". Columns like reported_user_id or blocked_id are left out on purpose:
# they describe other people's actions about you, not data you gave us.
OWNER_COLUMNS = {"user_id", "author_id", "sender_id", "receiver_id", "requester_id", "mentor_id", "owner_id", "poster_id", "pro_id", "reporter_id",
                 "creator_id", "host_id", "inviter_id", "invitee_id", "reviewer_id", "subject_id", "blocker_id", "assignee_id", "admin_id", "handled_by", "id_user"}
SKIP_TABLES = {"security_sessions", "two_factor", "email_tokens", "password_resets"}
SKIP_COLUMNS = {"password_hash", "secret", "backup_hashes", "token", "token_hash"}


def _plain(v):
    if isinstance(v, (datetime, date)):
        return v.isoformat()
    if isinstance(v, (bytes, bytearray)):
        return f"<{len(v)} bytes of file data omitted>"
    return v


@router.get("/export")
def export(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    ratelimit.check(f"export:{user.id}", 5, 3600)
    out: dict = {"exported_at": datetime.utcnow().isoformat() + "Z", "account": {"id": user.id, "email": user.email, "created_at": _plain(user.created_at)}}
    for table in Base.metadata.sorted_tables:
        if table.name in SKIP_TABLES or table.name == "users":
            continue
        cols = [c for c in table.columns if c.name in OWNER_COLUMNS]
        if not cols:
            continue
        rows = db.execute(select(table).where(or_(*[c == user.id for c in cols]))).mappings().all()
        if rows:
            out[table.name] = [{k: _plain(v) for k, v in dict(r).items() if k not in SKIP_COLUMNS} for r in rows]
    body = json.dumps(out, indent=2, default=str, ensure_ascii=False)
    return Response(body, media_type="application/json", headers={"Content-Disposition": 'attachment; filename="crosslore-my-data.json"'})


class DeleteIn(BaseModel):
    password: str = Field(max_length=128)
    confirm: str = Field(max_length=20)


@router.post("/delete")
def delete_account(body: DeleteIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    ratelimit.check(f"delete-account:{user.id}", 5, 3600)
    if body.confirm.strip().upper() != "DELETE":
        raise HTTPException(422, "Type DELETE to confirm.")
    if not verify_password(body.password, user.password_hash):
        raise HTTPException(403, "Incorrect password.")
    uid = user.id
    try:
        tf = db.get(TwoFactor, uid)
        if tf:
            db.delete(tf)
        db.delete(user)
        db.commit()
        return {"deleted": True, "mode": "removed"}
    except IntegrityError:
        # Some older tables may not cascade. Never fail the request: anonymise and lock the account instead.
        db.rollback()
        u = db.get(User, uid)
        p = db.scalar(select(Profile).where(Profile.user_id == uid))
        if p:
            p.display_name, p.headline, p.about, p.location, p.skills, p.interests = "Deleted member", "", "", "", "[]", "[]"
        u.email = f"deleted-{uid}-{secrets.token_hex(4)}@deleted.invalid"
        u.password_hash = hash_password(secrets.token_urlsafe(24))
        u.is_active = False
        db.commit()
        return {"deleted": True, "mode": "anonymised"}
