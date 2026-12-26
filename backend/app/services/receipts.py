"""Numbered payment receipts for plan and mentor payments."""
import json
from datetime import datetime, timezone

from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.config import settings
from app.models import MentorSlot, Payment, PaymentReceipt, Profile, User
from app.services.email import send_email


def financial_year(dt: datetime) -> str:
    start = dt.year if dt.month >= 4 else dt.year - 1
    return f"{start}-{(start + 1) % 100:02d}"


def mentor_id_of(db: Session, pay: Payment) -> int | None:
    meta = json.loads(pay.meta or "{}")
    if meta.get("mentor_id"):
        return int(meta["mentor_id"])
    slot = db.get(MentorSlot, meta["slot_id"]) if pay.purpose == "mentor" and meta.get("slot_id") else None
    return slot.mentor_id if slot else None


def _name(db: Session, uid: int | None) -> str:
    p = db.scalar(select(Profile).where(Profile.user_id == uid)) if uid else None
    return p.display_name if p else "Member"


def receipt_json(db: Session, pay: Payment, rc: PaymentReceipt) -> dict:
    meta = json.loads(pay.meta or "{}")
    buyer = db.get(User, pay.user_id)
    if pay.purpose == "plan":
        period = "yearly" if meta.get("period") == "yearly" else "monthly"
        desc = f"Crosslore {meta.get('plan', '')} plan, {period}"
        note = ""
    else:
        mentor = _name(db, mentor_id_of(db, pay))
        desc = f"Mentor session with {mentor}: {meta.get('topic', '')}".strip(" :")
        note = f"Collected by {settings.business_name} on behalf of the mentor."
    paid = pay.paid_at or pay.created_at
    return {
        "number": rc.number, "payment_id": pay.id, "date": paid.isoformat(), "currency": pay.currency,
        "buyer": {"name": _name(db, pay.user_id), "email": buyer.email if buyer else ""},
        "seller": {"name": settings.business_name, "address": settings.business_address, "gstin": settings.business_gstin},
        "items": [{"description": desc, "amount": pay.amount_paise / 100}], "total": pay.amount_paise / 100,
        "razorpay_payment_id": pay.payment_id, "note": note,
        "tax_note": "Amount includes applicable taxes." if settings.business_gstin else "",
    }


def receipt_text(r: dict) -> str:
    d = datetime.fromisoformat(r["date"]).strftime("%d %b %Y")
    lines = [f"Payment receipt {r['number']}", f"Date: {d}", f"Received from: {r['buyer']['name']} <{r['buyer']['email']}>", ""]
    lines += [f"{i['description']}: Rs {i['amount']:.2f}" for i in r["items"]]
    lines += [f"Total paid: Rs {r['total']:.2f}", f"Payment reference: {r['razorpay_payment_id']}"]
    for extra in (r["note"], r["tax_note"]):
        if extra:
            lines.append(extra)
    lines += ["", f"{r['seller']['name']}" + (f", GSTIN {r['seller']['gstin']}" if r["seller"]["gstin"] else ""), "You can view and print this receipt any time from your Crosslore account."]
    return "\n".join(lines)


def issue(db: Session, pay: Payment, send: bool = True) -> PaymentReceipt | None:
    """Create the receipt for a paid payment (once) and email it. Safe to call repeatedly."""
    if pay.status != "paid":
        return None
    pid = pay.id
    existing = db.scalar(select(PaymentReceipt).where(PaymentReceipt.payment_id == pid))
    if existing:
        return existing
    when = pay.paid_at or datetime.now(timezone.utc)
    fy = financial_year(when)
    rc = None
    for _ in range(5):
        seq = (db.scalar(select(func.max(PaymentReceipt.seq)).where(PaymentReceipt.fy == fy)) or 0) + 1
        rc = PaymentReceipt(payment_id=pid, fy=fy, seq=seq, number=f"CL/{fy}/{seq:06d}")
        db.add(rc)
        try:
            db.commit()
            break
        except IntegrityError:
            db.rollback()
            rc = db.scalar(select(PaymentReceipt).where(PaymentReceipt.payment_id == pid))
            if rc:
                return rc  # another request issued it first
    if not rc or not rc.id:
        return None
    if send:
        pay = db.get(Payment, pid)
        buyer = db.get(User, pay.user_id)
        if buyer:
            data = receipt_json(db, pay, rc)
            send_email(buyer.email, f"Your Crosslore receipt {rc.number}", receipt_text(data))
    return rc
