import hashlib
import hmac
import json
import uuid
from datetime import datetime, timedelta, timezone
import pytest
from fastapi.testclient import TestClient
from app.api import payments
from app.core.config import settings
from app.main import app

V1 = "/api/v1"
SECRET, WH = "sec", "whsec"
n = {"i": 0}


@pytest.fixture(scope="module")
def client():
    old = (settings.razorpay_key_id, settings.razorpay_key_secret, settings.razorpay_webhook_secret, payments._create_order)
    settings.razorpay_key_id, settings.razorpay_key_secret, settings.razorpay_webhook_secret = "rzp_test_x", SECRET, WH
    def fake(amount, receipt, notes):
        n["i"] += 1
        return f"order_T{n['i']}"
    payments._create_order = fake
    with TestClient(app) as c:
        yield c
    settings.razorpay_key_id, settings.razorpay_key_secret, settings.razorpay_webhook_secret, payments._create_order = old


def make(client, name):
    r = client.post(f"{V1}/auth/register", json={"display_name": name, "email": f"p{uuid.uuid4().hex[:8]}@example.com", "password": "password123"})
    return {"Authorization": "Bearer " + r.json()["access_token"]}


def sig(order, pay):
    return hmac.new(SECRET.encode(), f"{order}|{pay}".encode(), hashlib.sha256).hexdigest()


def test_disabled_without_keys(client):
    settings.razorpay_key_id = ""
    try:
        assert client.get(f"{V1}/payments/config").json()["enabled"] is False
        assert client.post(f"{V1}/payments/plan/order", json={"plan": "Pro"}, headers=make(client, "Alice")).status_code == 503
    finally:
        settings.razorpay_key_id = "rzp_test_x"


def test_plan_purchase_verified_once(client):
    h = make(client, "Buyer")
    assert client.post(f"{V1}/payments/plan/order", json={"plan": "Recruiter"}, headers=h).status_code == 422
    o = client.post(f"{V1}/payments/plan/order", json={"plan": "Premium", "period": "yearly"}, headers=h).json()
    assert o["amount"] == 299 * 10 * 100 and o["key_id"] == "rzp_test_x"
    bad = client.post(f"{V1}/payments/verify", json={"razorpay_order_id": o["order_id"], "razorpay_payment_id": "pay_1", "razorpay_signature": "nope"}, headers=h)
    assert bad.status_code == 400
    assert client.get(f"{V1}/payments/me", headers=h).json()["plan"] == "Free"
    body = {"razorpay_order_id": o["order_id"], "razorpay_payment_id": "pay_1", "razorpay_signature": sig(o["order_id"], "pay_1")}
    assert client.post(f"{V1}/payments/verify", json=body, headers=h).json()["status"] == "paid"
    first = client.get(f"{V1}/payments/me", headers=h).json()
    assert first["plan"] == "Premium"
    client.post(f"{V1}/payments/verify", json=body, headers=h)  # replay changes nothing
    assert client.get(f"{V1}/payments/me", headers=h).json()["active_until"] == first["active_until"]
    # Someone else can't claim this order
    assert client.post(f"{V1}/payments/verify", json=body, headers=make(client, "Thief")).status_code == 404


def mentor_with_slot(client, price):
    mh = make(client, "Mentor" + uuid.uuid4().hex[:4])
    client.put(f"{V1}/engage/mentor-profile", json={"topics": ["design"], "bio": "hi", "availability": "eve"}, headers=mh)
    start = (datetime.now(timezone.utc) + timedelta(days=3)).isoformat()
    sl = client.post(f"{V1}/engage/my-slots", json={"starts_at": start, "duration_minutes": 30}, headers=mh)
    assert sl.status_code == 201, sl.text
    r = client.put(f"{V1}/payments/mentor-rate", json={"price_inr": price}, headers=mh)
    assert r.status_code == 200, r.text
    return mh, sl.json()["id"]


def test_paid_mentor_session(client):
    mh, slot = mentor_with_slot(client, 500)
    mentee = make(client, "Mentee")
    assert client.post(f"{V1}/engage/slots/{slot}/book", json={"topic": "Portfolio review"}, headers=mentee).status_code == 402
    assert client.get(f"{V1}/engage/mentors/1/slots", headers=mentee).status_code in (200, 404)
    o = client.post(f"{V1}/payments/mentor/order", json={"slot_id": slot, "topic": "Portfolio review"}, headers=mentee).json()
    assert o["amount"] == 50000
    body = {"razorpay_order_id": o["order_id"], "razorpay_payment_id": "pay_m", "razorpay_signature": sig(o["order_id"], "pay_m")}
    assert client.post(f"{V1}/payments/verify", json=body, headers=mentee).json()["status"] == "paid"
    # slot is now taken, and the mentor was told
    assert client.post(f"{V1}/payments/mentor/order", json={"slot_id": slot, "topic": "Another try"}, headers=make(client, "Late")).status_code == 404
    notes = client.get(f"{V1}/notifications", headers=mh).json()
    assert any("booked a session" in x["message"] for x in notes)


def test_paid_but_slot_taken_is_flagged_for_refund(client):
    _, slot = mentor_with_slot(client, 200)
    a, b = make(client, "Alice"), make(client, "Bobby")
    oa = client.post(f"{V1}/payments/mentor/order", json={"slot_id": slot, "topic": "First one"}, headers=a).json()
    ob = client.post(f"{V1}/payments/mentor/order", json={"slot_id": slot, "topic": "Second one"}, headers=b).json()
    for h, o, pid in ((a, oa, "pay_a"), (b, ob, "pay_b")):
        r = client.post(f"{V1}/payments/verify", json={"razorpay_order_id": o["order_id"], "razorpay_payment_id": pid, "razorpay_signature": sig(o["order_id"], pid)}, headers=h)
        assert r.status_code == 200
    hist = client.get(f"{V1}/payments/me", headers=b).json()["history"]
    assert hist[0]["status"] == "needs_refund"


def test_webhook_fulfils_and_rejects_bad_signature(client):
    h = make(client, "Hook")
    o = client.post(f"{V1}/payments/plan/order", json={"plan": "Pro"}, headers=h).json()
    event = json.dumps({"event": "payment.captured", "payload": {"payment": {"entity": {"id": "pay_w", "order_id": o["order_id"]}}}})
    assert client.post(f"{V1}/payments/webhook", content=event, headers={"X-Razorpay-Signature": "bad"}).status_code == 400
    good = hmac.new(WH.encode(), event.encode(), hashlib.sha256).hexdigest()
    assert client.post(f"{V1}/payments/webhook", content=event, headers={"X-Razorpay-Signature": good}).status_code == 200
    assert client.get(f"{V1}/payments/me", headers=h).json()["plan"] == "Pro"


def test_free_mentor_still_books_directly_and_rate_limits(client):
    _, slot = mentor_with_slot(client, 0)
    assert client.post(f"{V1}/engage/slots/{slot}/book", json={"topic": "Free chat"}, headers=make(client, "Fiona")).status_code == 201
    assert client.put(f"{V1}/payments/mentor-rate", json={"price_inr": 99999}, headers=make(client, "Xavier")).status_code == 422
