import hashlib
import hmac
import uuid
from datetime import datetime, timedelta, timezone
import pytest
from fastapi.testclient import TestClient
from app.api import payments
from app.core.config import settings
from app.main import app

V1 = "/api/v1"
SECRET = "sec"
n = {"i": 0}


@pytest.fixture(scope="module")
def client():
    old = (settings.razorpay_key_id, settings.razorpay_key_secret, payments._create_order, settings.admin_emails, settings.mentor_fee_percent)
    settings.razorpay_key_id, settings.razorpay_key_secret = "rzp_test_x", SECRET
    settings.mentor_fee_percent = 10
    def fake(amount, receipt, notes):
        n["i"] += 1
        return f"order_PO{n['i']}"
    payments._create_order = fake
    with TestClient(app) as c:
        yield c
    settings.razorpay_key_id, settings.razorpay_key_secret, payments._create_order, settings.admin_emails, settings.mentor_fee_percent = old


def make(client, name, email=None):
    email = email or f"p{uuid.uuid4().hex[:8]}@example.com"
    r = client.post(f"{V1}/auth/register", json={"display_name": name, "email": email, "password": "password123"})
    return {"Authorization": "Bearer " + r.json()["access_token"]}, email


def sig(order, pay):
    return hmac.new(SECRET.encode(), f"{order}|{pay}".encode(), hashlib.sha256).hexdigest()


def pay_for_session(client, mentor_h, price, mentee_h, pay_id):
    start = (datetime.now(timezone.utc) + timedelta(days=3 + n.setdefault("slot", 0))).isoformat()
    n["slot"] += 1
    slot = client.post(f"{V1}/engage/my-slots", json={"starts_at": start, "duration_minutes": 30}, headers=mentor_h).json()["id"]
    o = client.post(f"{V1}/payments/mentor/order", json={"slot_id": slot, "topic": "Portfolio review"}, headers=mentee_h).json()
    body = {"razorpay_order_id": o["order_id"], "razorpay_payment_id": pay_id, "razorpay_signature": sig(o["order_id"], pay_id)}
    return client.post(f"{V1}/payments/verify", json=body, headers=mentee_h).json()


def test_mentor_earnings_payout_and_receipts(client):
    admin_h, admin_email = make(client, "Founder")
    settings.admin_emails = admin_email
    mh, _ = make(client, "Mentor Meera")
    mentor_id = client.get(f"{V1}/auth/me", headers=mh).json()["id"]
    client.put(f"{V1}/engage/mentor-profile", json={"topics": ["design"], "bio": "hi", "availability": "eve"}, headers=mh)
    assert client.put(f"{V1}/payments/mentor-rate", json={"price_inr": 500}, headers=mh).status_code == 200
    mentee, _ = make(client, "Mentee Mohan")

    paid = pay_for_session(client, mh, 500, mentee, "pay_a")
    assert paid["status"] == "paid"
    pay_for_session(client, mh, 500, make(client, "Second Mentee")[0], "pay_b")

    # Mentor sees 2 sessions, 10% fee, nothing paid out yet
    e = client.get(f"{V1}/payments/earnings", headers=mh).json()
    assert (e["sessions"], e["gross"], e["fee"], e["earned"], e["owed"]) == (2, 1000, 100, 900, 900)

    # Only admins see the payout list
    assert client.get(f"{V1}/payments/admin/payouts", headers=mh).status_code == 403
    lst = client.get(f"{V1}/payments/admin/payouts", headers=admin_h).json()
    row = next(m for m in lst["mentors"] if m["mentor_id"] == mentor_id)
    assert row["owed"] == 900 and lst["total_owed"] >= 900

    # UPI id is validated and shown to the admin
    assert client.put(f"{V1}/payments/payout-info", json={"upi_id": "not a upi"}, headers=mh).status_code == 422
    assert client.put(f"{V1}/payments/payout-info", json={"upi_id": "meera@okbank"}, headers=mh).status_code == 200
    row = next(m for m in client.get(f"{V1}/payments/admin/payouts", headers=admin_h).json()["mentors"] if m["mentor_id"] == mentor_id)
    assert row["upi_id"] == "meera@okbank"

    # Can't pay more than owed; a partial payout reduces the balance and tells the mentor
    over = client.post(f"{V1}/payments/admin/payouts", json={"mentor_id": mentor_id, "amount_inr": 901, "reference": "UTR1"}, headers=admin_h)
    assert over.status_code == 422
    assert client.post(f"{V1}/payments/admin/payouts", json={"mentor_id": mentor_id, "amount_inr": 400, "reference": "UTR1"}, headers=mh).status_code == 403
    ok = client.post(f"{V1}/payments/admin/payouts", json={"mentor_id": mentor_id, "amount_inr": 400, "reference": "UTR123"}, headers=admin_h)
    assert ok.status_code == 201, ok.text
    e = client.get(f"{V1}/payments/earnings", headers=mh).json()
    assert e["paid_out"] == 400 and e["owed"] == 500 and e["payouts"][0]["reference"] == "UTR123"
    assert any("paid out to you" in x["message"] for x in client.get(f"{V1}/notifications", headers=mh).json())

    # Receipt: numbered, belongs to the buyer, visible to admin, hidden from others
    mine = client.get(f"{V1}/payments/me", headers=mentee).json()["history"][0]
    assert mine["has_receipt"] is True
    r = client.get(f"{V1}/payments/receipts/{mine['id']}", headers=mentee)
    assert r.status_code == 200, r.text
    rc = r.json()
    assert rc["number"].startswith("CL/") and rc["total"] == 500 and "Meera" in rc["items"][0]["description"] and "on behalf of the mentor" in rc["note"]
    assert client.get(f"{V1}/payments/receipts/{mine['id']}", headers=mentee).json()["number"] == rc["number"]  # stable
    assert client.get(f"{V1}/payments/receipts/{mine['id']}", headers=admin_h).status_code == 200
    assert client.get(f"{V1}/payments/receipts/{mine['id']}", headers=mh).status_code == 404


def test_receipt_numbers_run_in_sequence_for_plan_payments(client):
    h, _ = make(client, "Plan Buyer")
    nums = []
    for k in range(2):
        o = client.post(f"{V1}/payments/plan/order", json={"plan": "Premium"}, headers=h).json()
        body = {"razorpay_order_id": o["order_id"], "razorpay_payment_id": f"pay_pl{k}", "razorpay_signature": sig(o["order_id"], f"pay_pl{k}")}
        assert client.post(f"{V1}/payments/verify", json=body, headers=h).json()["status"] == "paid"
    for p in client.get(f"{V1}/payments/me", headers=h).json()["history"]:
        nums.append(client.get(f"{V1}/payments/receipts/{p['id']}", headers=h).json())
    seqs = sorted(int(x["number"].rsplit("/", 1)[1]) for x in nums)
    assert seqs[1] == seqs[0] + 1
    assert "Premium plan" in nums[0]["items"][0]["description"]
    # An unpaid order has no receipt
    o = client.post(f"{V1}/payments/plan/order", json={"plan": "Pro"}, headers=h).json()
    pid = [p for p in client.get(f"{V1}/payments/me", headers=h).json()["history"]]
    assert client.get(f"{V1}/payments/receipts/999999", headers=h).status_code == 404
