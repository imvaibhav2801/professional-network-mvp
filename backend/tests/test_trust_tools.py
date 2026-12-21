import time
import uuid
from datetime import datetime, timedelta, timezone
import pytest
from fastapi.testclient import TestClient
from app.main import app
from app.services import totp

V1 = "/api/v1"

@pytest.fixture(scope="module")
def client():
    with TestClient(app) as c:
        yield c

def make(client, name):
    email = f"t{uuid.uuid4().hex[:8]}@example.com"
    r = client.post(f"{V1}/auth/register", json={"display_name": name, "email": email, "password": "password123"})
    return {"Authorization": "Bearer " + r.json()["access_token"]}, email

def me_id(client, h):
    return client.get(f"{V1}/auth/me", headers=h).json()["id"]

def test_gig_reviews_both_ways(client):
    poster, _ = make(client, "Poster"); pro, _ = make(client, "Pro"); other, _ = make(client, "Other")
    gid = client.post(f"{V1}/gigs", headers=poster, json={"title": "Fix the kitchen tap", "description": "Dripping tap that needs a plumber this week please.", "category": "Home & Trades", "location": "Pune"}).json()["id"]
    client.post(f"{V1}/gigs/{gid}/respond", headers=pro, json={"message": "I can fix it tomorrow morning.", "quote": "₹800"})
    rid = client.get(f"{V1}/gigs/{gid}/responses", headers=poster).json()[0]["id"]
    body = {"kind": "gig", "ref_id": rid, "rating": 5, "body": "Quick and tidy."}
    assert client.post(f"{V1}/reviews", headers=poster, json=body).status_code == 404  # not hired yet
    client.patch(f"{V1}/gigs/{gid}/responses/{rid}", params={"status": "hired"}, headers=poster)
    assert client.post(f"{V1}/reviews", headers=other, json=body).status_code == 403
    assert client.post(f"{V1}/reviews", headers=poster, json={**body, "rating": 6}).status_code == 422
    assert client.get(f"{V1}/reviews/pending", headers=poster).json()[0]["who"] == "Pro"
    assert client.post(f"{V1}/reviews", headers=poster, json=body).status_code == 201
    assert client.post(f"{V1}/reviews", headers=poster, json=body).status_code == 409
    assert client.post(f"{V1}/reviews", headers=pro, json={**body, "rating": 4, "body": "Clear brief."}).status_code == 201
    s = client.get(f"{V1}/reviews/user/{me_id(client, pro)}").json()
    assert s["average"] == 5.0 and s["count"] == 1 and s["reviews"][0]["reviewer"] == "Poster"
    assert client.get(f"{V1}/reviews/pending", headers=poster).json() == []

def test_mentor_slots_booking_and_review(client):
    mentor, _ = make(client, "Mentor Meera"); mentee, _ = make(client, "Mentee Mo"); third, _ = make(client, "Third")
    when = (datetime.now(timezone.utc) + timedelta(days=3)).replace(microsecond=0).isoformat()
    assert client.post(f"{V1}/engage/my-slots", headers=mentor, json={"starts_at": when}).status_code == 409  # not a mentor yet
    client.put(f"{V1}/engage/mentor-profile", headers=mentor, json={"topics": ["Design"], "availability": "evenings"})
    past = (datetime.now(timezone.utc) + timedelta(minutes=5)).isoformat()
    assert client.post(f"{V1}/engage/my-slots", headers=mentor, json={"starts_at": past}).status_code == 422
    slot = client.post(f"{V1}/engage/my-slots", headers=mentor, json={"starts_at": when, "duration_minutes": 45}).json()
    assert client.post(f"{V1}/engage/my-slots", headers=mentor, json={"starts_at": when}).status_code == 409  # overlap
    mid = me_id(client, mentor)
    assert [s["id"] for s in client.get(f"{V1}/engage/mentors/{mid}/slots", headers=mentee).json()] == [slot["id"]]
    assert client.post(f"{V1}/engage/slots/{slot['id']}/book", headers=mentor, json={"topic": "Self booking"}).status_code == 422
    b = client.post(f"{V1}/engage/slots/{slot['id']}/book", headers=mentee, json={"topic": "Portfolio review"})
    assert b.status_code == 201
    assert client.post(f"{V1}/engage/slots/{slot['id']}/book", headers=third, json={"topic": "Me too please"}).status_code == 409
    assert client.get(f"{V1}/engage/mentors/{mid}/slots", headers=mentee).json() == []
    assert client.delete(f"{V1}/engage/my-slots/{slot['id']}", headers=mentor).status_code == 409
    sid = b.json()["session_id"]
    ics = client.get(f"{V1}/engage/mentor-sessions/{sid}/ics", headers=mentee)
    assert ics.status_code == 200 and "BEGIN:VEVENT" in ics.text and "Portfolio review" in ics.text
    assert client.get(f"{V1}/engage/mentor-sessions/{sid}/ics", headers=third).status_code == 404
    assert client.get(f"{V1}/engage/mentor-sessions/{sid}/join", headers=mentee).status_code == 200  # booked sessions are already accepted
    assert client.post(f"{V1}/reviews", headers=mentor, json={"kind": "mentor", "ref_id": sid, "rating": 5}).status_code == 403
    assert client.post(f"{V1}/reviews", headers=mentee, json={"kind": "mentor", "ref_id": sid, "rating": 5, "body": "Very helpful."}).status_code == 201

def test_two_factor_login(client):
    h, email = make(client, "Secure Sam")
    assert client.get(f"{V1}/security/2fa/status", headers=h).json()["enabled"] is False
    secret = client.post(f"{V1}/security/2fa/setup", headers=h).json()["secret"]
    assert client.post(f"{V1}/security/2fa/enable", headers=h, json={"code": "000000"}).status_code == 422
    codes = client.post(f"{V1}/security/2fa/enable", headers=h, json={"code": totp._code(secret, int(time.time() // 30))}).json()["backup_codes"]
    assert len(codes) == 8
    login = lambda **kw: client.post(f"{V1}/auth/login", json={"email": email, "password": "password123", **kw})
    assert login().json()["detail"] == "two_factor_required"
    assert login(otp="123456").status_code == 401
    assert login(otp=totp._code(secret, int(time.time() // 30))).status_code == 200
    assert login(otp=codes[0]).status_code == 200 and login(otp=codes[0]).status_code == 401  # backup codes work once
    assert client.post(f"{V1}/security/2fa/disable", headers=h, json={"password": "wrong-password", "code": codes[1]}).status_code == 403
    assert client.post(f"{V1}/security/2fa/disable", headers=h, json={"password": "password123", "code": codes[1]}).status_code == 200
    assert login().status_code == 200

def test_export_and_delete(client):
    h, email = make(client, "Leaver Lee"); other, _ = make(client, "Stayer")
    client.post(f"{V1}/posts", headers=h, json={"body": "My memorable post", "topic": "General"})
    client.post(f"{V1}/ask", headers=h, json={"kind": "ask", "title": "A question I asked here", "body": "", "tags": []})
    ex = client.get(f"{V1}/account-data/export", headers=h)
    assert ex.status_code == 200 and "attachment" in ex.headers["content-disposition"]
    data = ex.json()
    assert data["account"]["email"] == email and "password_hash" not in ex.text and any("memorable" in str(r) for r in data.get("posts", []))
    assert client.post(f"{V1}/account-data/delete", headers=h, json={"password": "password123", "confirm": "nope"}).status_code == 422
    assert client.post(f"{V1}/account-data/delete", headers=h, json={"password": "bad-password", "confirm": "DELETE"}).status_code == 403
    r = client.post(f"{V1}/account-data/delete", headers=h, json={"password": "password123", "confirm": "DELETE"})
    assert r.status_code == 200 and r.json()["deleted"] is True
    assert client.get(f"{V1}/auth/me", headers=h).status_code == 401
    assert client.post(f"{V1}/auth/login", json={"email": email, "password": "password123"}).status_code in (401, 403)
    assert client.get(f"{V1}/auth/me", headers=other).status_code == 200
