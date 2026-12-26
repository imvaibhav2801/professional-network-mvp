"""Mentor earnings, manual payouts, and receipt viewing.

Mentor session money lands in the founder's Razorpay account. This module tracks what each mentor is owed
(paid sessions minus Crosslore's fee minus payouts already recorded) so an admin can pay them and write it down."""
import json
import re
from collections import defaultdict

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.admin import is_admin, require_admin
from app.api.deps import get_current_user
from app.core.config import settings
from app.db import get_db
from app.models import MentorPayout, MentorPayoutInfo, Notification, Payment, PaymentReceipt, Profile, User
from app.services import receipts
from app.services.email import send_email

router = APIRouter(prefix="/payments", tags=["payments"])


def _name(db: Session, uid: int) -> str:
    p = db.scalar(select(Profile).where(Profile.user_id == uid))
    return p.display_name if p else "Member"


def _fee(gross_paise: int) -> int:
    pct = min(max(settings.mentor_fee_percent, 0), 100)
    return round(gross_paise * pct / 100)


def _books(db: Session) -> dict[int, dict]:
    """Per mentor: sessions paid, gross, fee, earned, paid out, owed (all in paise)."""
    books: dict[int, dict] = defaultdict(lambda: {"sessions": 0, "gross": 0, "refund_pending": 0, "paid_out": 0})
    for pay in db.scalars(select(Payment).where(Payment.purpose == "mentor", Payment.status.in_(("paid", "needs_refund")))).all():
        mid = receipts.mentor_id_of(db, pay)
        if not mid:
            continue
        if pay.status == "paid":
            books[mid]["sessions"] += 1
            books[mid]["gross"] += pay.amount_paise
        else:
            books[mid]["refund_pending"] += 1
    for po in db.scalars(select(MentorPayout)).all():
        books[po.mentor_id]["paid_out"] += po.amount_paise
    for b in books.values():
        b["fee"] = _fee(b["gross"])
        b["earned"] = b["gross"] - b["fee"]
        b["owed"] = b["earned"] - b["paid_out"]
    return books


def _book_out(b: dict) -> dict:
    return {"sessions": b["sessions"], "gross": b["gross"] / 100, "fee": b["fee"] / 100, "earned": b["earned"] / 100,
            "paid_out": b["paid_out"] / 100, "owed": b["owed"] / 100, "refunds_pending": b["refund_pending"]}


def _payout_out(db: Session, x: MentorPayout) -> dict:
    return {"id": x.id, "mentor_id": x.mentor_id, "mentor": _name(db, x.mentor_id), "amount": x.amount_paise / 100,
            "reference": x.reference, "note": x.note, "created_at": x.created_at.isoformat()}


# ---- Mentor side ---------------------------------------------------------------------------------------------------

@router.get("/earnings")
def earnings(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    b = _books(db).get(user.id) or {"sessions": 0, "gross": 0, "refund_pending": 0, "paid_out": 0, "fee": 0, "earned": 0, "owed": 0}
    info = db.get(MentorPayoutInfo, user.id)
    payouts = db.scalars(select(MentorPayout).where(MentorPayout.mentor_id == user.id).order_by(MentorPayout.id.desc()).limit(50)).all()
    return {**_book_out(b), "fee_percent": min(max(settings.mentor_fee_percent, 0), 100), "upi_id": info.upi_id if info else "",
            "payouts": [_payout_out(db, x) for x in payouts]}


class PayoutInfoIn(BaseModel):
    upi_id: str = Field(max_length=120)


@router.put("/payout-info")
def save_payout_info(body: PayoutInfoIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    upi = body.upi_id.strip()
    if upi and not re.fullmatch(r"[A-Za-z0-9._-]{2,64}@[A-Za-z0-9]{2,32}", upi):
        raise HTTPException(422, "Enter a UPI ID like name@bank.")
    row = db.get(MentorPayoutInfo, user.id)
    if row:
        row.upi_id = upi
    else:
        db.add(MentorPayoutInfo(mentor_id=user.id, upi_id=upi))
    db.commit()
    return {"upi_id": upi}


# ---- Admin side ----------------------------------------------------------------------------------------------------

@router.get("/admin/payouts")
def admin_payouts(_: User = Depends(require_admin), db: Session = Depends(get_db)):
    books = _books(db)
    mentors = []
    for mid, b in books.items():
        u = db.get(User, mid)
        info = db.get(MentorPayoutInfo, mid)
        mentors.append({"mentor_id": mid, "mentor": _name(db, mid), "email": u.email if u else "", "upi_id": info.upi_id if info else "", **_book_out(b)})
    mentors.sort(key=lambda m: -m["owed"])
    history = db.scalars(select(MentorPayout).order_by(MentorPayout.id.desc()).limit(100)).all()
    return {"fee_percent": min(max(settings.mentor_fee_percent, 0), 100), "total_owed": round(sum(m["owed"] for m in mentors if m["owed"] > 0), 2),
            "mentors": mentors, "history": [_payout_out(db, x) for x in history]}


class PayoutIn(BaseModel):
    mentor_id: int
    amount_inr: float = Field(gt=0, le=1_000_000)
    reference: str = Field(min_length=2, max_length=120)
    note: str = Field(default="", max_length=200)


@router.post("/admin/payouts", status_code=201)
def record_payout(body: PayoutIn, admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    paise = round(body.amount_inr * 100)
    owed = (_books(db).get(body.mentor_id) or {"owed": 0})["owed"]
    if paise <= 0 or paise > owed:
        raise HTTPException(422, f"This mentor is owed ₹{max(owed, 0) / 100:.2f}. You can't record more than that.")
    row = MentorPayout(mentor_id=body.mentor_id, amount_paise=paise, reference=body.reference.strip(), note=body.note.strip(), created_by=admin.id)
    db.add(row)
    db.add(Notification(user_id=body.mentor_id, kind="payment", message=f"₹{paise / 100:.2f} was paid out to you for mentor sessions. Reference: {row.reference}."))
    db.commit()
    db.refresh(row)
    mentor = db.get(User, body.mentor_id)
    if mentor:
        send_email(mentor.email, "Your Crosslore mentor payout", f"₹{paise / 100:.2f} has been paid out to you for your mentor sessions.\nReference: {row.reference}\n\nYou can see all your earnings and payouts in your Crosslore account.")
    return _payout_out(db, row)


# ---- Receipts ------------------------------------------------------------------------------------------------------

@router.get("/receipts/{payment_id}")
def get_receipt(payment_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    pay = db.get(Payment, payment_id)
    if not pay or (pay.user_id != user.id and not is_admin(user)):
        raise HTTPException(404, "Receipt not found.")
    if pay.status != "paid":
        raise HTTPException(404, "There is no receipt for this payment." if pay.status == "needs_refund" else "This payment was not completed.")
    rc = receipts.issue(db, pay, send=False)  # also covers payments made before receipts existed
    if not rc:
        raise HTTPException(503, "Could not create the receipt. Try again.")
    return receipts.receipt_json(db, pay, rc)
