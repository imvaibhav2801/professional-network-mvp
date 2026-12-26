"""Razorpay payments: paid plans and paid mentor sessions.

Flow: the server creates an order (so the amount can't be tampered with in the browser), the browser opens Razorpay
Checkout, then the server verifies Razorpay's signature and fulfils. A webhook does the same job if the browser closes
early. Fulfilment is idempotent: the first confirmation wins and later ones do nothing.
Money lands in the founder's Razorpay account; paying mentors out is a manual step recorded in the ledger."""
import hashlib
import hmac
import json
from datetime import datetime, timedelta, timezone

import requests
from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, Field
from sqlalchemy import func, select, update
from sqlalchemy.orm import Session

from app.api.admin import require_admin
from app.api.deps import get_current_user
from app.api.scheduling import create_booking
from app.core.config import settings
from app.db import get_db
from app.services import plans, receipts
from app.models import MentorProfile, MentorRate, MentorSlot, Notification, Payment, Profile, Subscription, User

router = APIRouter(prefix="/payments", tags=["payments"])

PLANS = {"Premium": 299, "Pro": 699}  # rupees per month; yearly is 10 months


def enabled() -> bool:
    return bool(settings.razorpay_key_id and settings.razorpay_key_secret)


def _create_order(amount_paise: int, receipt: str, notes: dict) -> str:
    """Create a Razorpay order and return its id. Replaced in tests."""
    try:
        r = requests.post("https://api.razorpay.com/v1/orders", auth=(settings.razorpay_key_id, settings.razorpay_key_secret),
                          json={"amount": amount_paise, "currency": "INR", "receipt": receipt[:40], "notes": notes}, timeout=15)
    except requests.RequestException:
        raise HTTPException(502, "The payment provider could not be reached. Try again in a moment.")
    if r.status_code >= 300:
        raise HTTPException(502, "The payment provider could not start this payment. Try again in a moment.")
    return r.json()["id"]


def _sign(msg: str, secret: str) -> str:
    return hmac.new(secret.encode(), msg.encode(), hashlib.sha256).hexdigest()


def _need_enabled():
    if not enabled():
        raise HTTPException(503, "Payments are not switched on yet.")


def _name(db: Session, uid: int) -> str:
    p = db.scalar(select(Profile).where(Profile.user_id == uid))
    return p.display_name if p else "Member"


@router.get("/config")
def config():
    return {"enabled": enabled(), "key_id": settings.razorpay_key_id if enabled() else "", "plans": PLANS}


# ---- Orders -------------------------------------------------------------------------------------------------------

class PlanOrderIn(BaseModel):
    plan: str
    period: str = Field(default="monthly", pattern="^(monthly|yearly)$")


def _new_payment(db: Session, user: User, purpose: str, amount_rupees: int, meta: dict, receipt: str) -> Payment:
    amount = amount_rupees * 100
    order_id = _create_order(amount, receipt, {"user_id": str(user.id), "purpose": purpose})
    pay = Payment(user_id=user.id, purpose=purpose, amount_paise=amount, order_id=order_id, meta=json.dumps(meta))
    db.add(pay)
    db.commit()
    return pay


def _order_out(pay: Payment, user: User, db: Session) -> dict:
    return {"order_id": pay.order_id, "amount": pay.amount_paise, "currency": pay.currency, "key_id": settings.razorpay_key_id,
            "prefill": {"name": _name(db, user.id), "email": user.email}}


@router.post("/plan/order")
def plan_order(body: PlanOrderIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    _need_enabled()
    if body.plan not in PLANS:
        raise HTTPException(422, "Choose Premium or Pro. Other plans are arranged with us directly.")
    rupees = PLANS[body.plan] * (10 if body.period == "yearly" else 1)
    pay = _new_payment(db, user, "plan", rupees, {"plan": body.plan, "period": body.period}, f"plan-{user.id}")
    return _order_out(pay, user, db)


class MentorOrderIn(BaseModel):
    slot_id: int
    topic: str = Field(min_length=3, max_length=180)
    message: str = Field(default="", max_length=1000)


@router.post("/mentor/order")
def mentor_order(body: MentorOrderIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    _need_enabled()
    s = db.get(MentorSlot, body.slot_id)
    if not s or s.session_id is not None:
        raise HTTPException(404, "That time is no longer available.")
    if s.mentor_id == user.id:
        raise HTTPException(422, "You can't book your own time.")
    rate = db.get(MentorRate, s.mentor_id)
    if not rate or rate.price_inr <= 0:
        raise HTTPException(422, "This session is free. Book it directly.")
    pay = _new_payment(db, user, "mentor", rate.price_inr, {"slot_id": s.id, "mentor_id": s.mentor_id, "topic": body.topic, "message": body.message}, f"slot-{s.id}")
    return _order_out(pay, user, db)


# ---- Fulfilment ---------------------------------------------------------------------------------------------------

def _fulfil(db: Session, order_id: str, payment_id: str) -> Payment:
    pay = db.scalar(select(Payment).where(Payment.order_id == order_id))
    if not pay:
        raise HTTPException(404, "Order not found.")
    # Only the first confirmation proceeds: this UPDATE succeeds for exactly one caller.
    won = db.execute(update(Payment).where(Payment.id == pay.id, Payment.status == "created")
                     .values(status="paid", payment_id=payment_id, paid_at=datetime.now(timezone.utc))).rowcount
    db.commit()
    db.refresh(pay)
    if not won:
        return pay
    meta = json.loads(pay.meta or "{}")
    user = db.get(User, pay.user_id)
    if pay.purpose == "plan":
        days = 365 if meta.get("period") == "yearly" else 30
        sub = db.get(Subscription, pay.user_id)
        now = datetime.now(timezone.utc)
        if sub:
            until = sub.active_until if sub.active_until.tzinfo else sub.active_until.replace(tzinfo=timezone.utc)
            base = until if until > now and sub.plan == meta["plan"] else now
            sub.plan, sub.period, sub.active_until = meta["plan"], meta.get("period", "monthly"), base + timedelta(days=days)
        else:
            db.add(Subscription(user_id=pay.user_id, plan=meta["plan"], period=meta.get("period", "monthly"), active_until=now + timedelta(days=days)))
        db.add(Notification(user_id=pay.user_id, kind="payment", message=f"Payment received. Your {meta['plan']} plan is active."))
    else:
        try:
            create_booking(db, user, meta["slot_id"], meta["topic"], meta.get("message", ""))
            db.add(Notification(user_id=pay.user_id, kind="payment", message="Payment received. Your mentor session is booked."))
        except HTTPException:
            # Paid, but the time was taken in the meantime. Flag it so it gets refunded.
            db.rollback()
            pay = db.get(Payment, pay.id)
            pay.status, pay.note = "needs_refund", "Slot was taken before payment completed."
            db.add(Notification(user_id=pay.user_id, kind="payment", message="Your payment went through but that time was just taken. We will refund you."))
    db.commit()
    db.refresh(pay)
    try:
        receipts.issue(db, pay)  # a receipt problem must never undo a payment that already went through
    except Exception:
        db.rollback()
    return pay


class VerifyIn(BaseModel):
    razorpay_order_id: str
    razorpay_payment_id: str
    razorpay_signature: str


@router.post("/verify")
def verify(body: VerifyIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    _need_enabled()
    expected = _sign(f"{body.razorpay_order_id}|{body.razorpay_payment_id}", settings.razorpay_key_secret)
    if not hmac.compare_digest(expected, body.razorpay_signature):
        raise HTTPException(400, "We could not confirm this payment. If you were charged, contact us with your payment id.")
    pay = db.scalar(select(Payment).where(Payment.order_id == body.razorpay_order_id))
    if not pay or pay.user_id != user.id:
        raise HTTPException(404, "Order not found.")
    pay = _fulfil(db, body.razorpay_order_id, body.razorpay_payment_id)
    return {"status": pay.status, "purpose": pay.purpose, "note": pay.note}


@router.post("/webhook")
async def webhook(request: Request, db: Session = Depends(get_db)):
    secret = settings.razorpay_webhook_secret
    if not secret:
        raise HTTPException(503, "Webhook not configured.")
    raw = await request.body()
    if not hmac.compare_digest(_sign(raw.decode(), secret), request.headers.get("X-Razorpay-Signature", "")):
        raise HTTPException(400, "Bad signature.")
    event = json.loads(raw)
    if event.get("event") in ("payment.captured", "order.paid"):
        ent = event.get("payload", {}).get("payment", {}).get("entity", {})
        if ent.get("order_id") and ent.get("id"):
            try:
                _fulfil(db, ent["order_id"], ent["id"])
            except HTTPException:
                pass  # unknown order: not ours, acknowledge anyway so Razorpay stops retrying
    return {"ok": True}


# ---- Member views --------------------------------------------------------------------------------------------------

@router.get("/me")
def mine(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    sub = db.get(Subscription, user.id)
    now = datetime.now(timezone.utc)
    active = bool(sub and (sub.active_until if sub.active_until.tzinfo else sub.active_until.replace(tzinfo=timezone.utc)) > now)
    rows = db.scalars(select(Payment).where(Payment.user_id == user.id, Payment.status != "created").order_by(Payment.id.desc()).limit(30)).all()
    return {"limits": plans.all_limits(db, user.id), "plan": sub.plan if active else "Free", "active_until": sub.active_until.isoformat() if active else None,
            "history": [{"id": p.id, "purpose": p.purpose, "amount": p.amount_paise / 100, "status": p.status,
                         "paid_at": p.paid_at.isoformat() if p.paid_at else None, "has_receipt": p.status == "paid"} for p in rows]}


class RateIn(BaseModel):
    price_inr: int = Field(ge=0, le=50000)


@router.put("/mentor-rate")
def set_rate(body: RateIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    mp = db.scalar(select(MentorProfile).where(MentorProfile.user_id == user.id))
    if not mp:
        raise HTTPException(409, "List yourself as a mentor first.")
    rate = db.get(MentorRate, user.id)
    if rate:
        rate.price_inr = body.price_inr
    else:
        db.add(MentorRate(mentor_id=user.id, price_inr=body.price_inr))
    db.commit()
    return {"price_inr": body.price_inr}


@router.get("/my-rate")
def my_rate(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rate = db.get(MentorRate, user.id)
    return {"price_inr": rate.price_inr if rate else 0}


@router.get("/mentor-rate/{mentor_id}")
def get_rate(mentor_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rate = db.get(MentorRate, mentor_id)
    return {"price_inr": rate.price_inr if rate else 0}


# ---- Admin ledger ---------------------------------------------------------------------------------------------------

@router.get("/admin/ledger")
def ledger(_: User = Depends(require_admin), db: Session = Depends(get_db)):
    paid = db.scalar(select(func.coalesce(func.sum(Payment.amount_paise), 0)).where(Payment.status.in_(("paid", "needs_refund")))) or 0
    rows = db.scalars(select(Payment).where(Payment.status != "created").order_by(Payment.id.desc()).limit(100)).all()
    out = []
    for p in rows:
        meta = json.loads(p.meta or "{}")
        slot = db.get(MentorSlot, meta["slot_id"]) if p.purpose == "mentor" and meta.get("slot_id") else None
        out.append({"id": p.id, "who": _name(db, p.user_id), "purpose": p.purpose, "detail": meta.get("plan") or meta.get("topic", ""),
                    "mentor": _name(db, slot.mentor_id) if slot else "", "amount": p.amount_paise / 100, "status": p.status,
                    "payment_id": p.payment_id, "note": p.note, "paid_at": p.paid_at.isoformat() if p.paid_at else None})
    return {"total_collected": paid / 100, "payments": out,
            "payout_note": "Mentor session money arrives in your Razorpay account. Pay mentors out yourself and mark refunds in the Razorpay dashboard."}
