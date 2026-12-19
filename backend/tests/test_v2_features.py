from datetime import datetime, timedelta, timezone
from uuid import uuid4
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from app.core import ratelimit
from app.db import SessionLocal
from app.main import app
from app.models import ConnectionRequest, EmailToken


@pytest.fixture()
def client():
    with TestClient(app) as c:
        ratelimit._hits.clear()
        yield c


def make_user(client, name="Member", **extra):
    suffix = uuid4().hex
    r = client.post("/api/v1/auth/register", json={"email": f"{name.lower()}-{suffix}@example.com", "password": "StrongPass123!", "display_name": name, **extra})
    assert r.status_code == 201, r.text
    headers = {"Authorization": f"Bearer {r.json()['access_token']}"}
    uid = client.get("/api/v1/auth/me", headers=headers).json()["id"]
    return uid, headers


def test_connection_lifecycle_and_states(client):
    a, ha = make_user(client, "Alice")
    b, hb = make_user(client, "Bob")
    # nothing yet
    assert client.get(f"/api/v1/connections/statuses?ids={b}", headers=ha).json()[str(b)]["state"] == "none"
    sent = client.post("/api/v1/connections/", headers=ha, json={"receiver_id": b, "message": "Hi Bob"})
    assert sent.status_code == 201 and sent.json()["auto_accepted"] is False
    assert client.get(f"/api/v1/connections/statuses?ids={b}", headers=ha).json()[str(b)]["state"] == "pending_out"
    assert client.get(f"/api/v1/connections/statuses?ids={a}", headers=hb).json()[str(a)]["state"] == "pending_in"
    # duplicates are refused with a clear message
    dup = client.post("/api/v1/connections/", headers=ha, json={"receiver_id": b})
    assert dup.status_code == 409 and "already sent" in dup.json()["detail"]
    # the list carries the other person's details and direction
    listing = client.get("/api/v1/connections/", headers=hb).json()[0]
    assert listing["direction"] == "incoming" and listing["person"]["display_name"] == "Alice"
    assert client.get("/api/v1/connections/summary", headers=hb).json()["incoming_pending"] == 1
    # the sender cannot accept their own request
    assert client.patch(f"/api/v1/connections/{listing['id']}", headers=ha, json={"status": "accepted"}).status_code == 404
    assert client.patch(f"/api/v1/connections/{listing['id']}", headers=hb, json={"status": "accepted"}).status_code == 200
    assert client.get(f"/api/v1/connections/statuses?ids={b}", headers=ha).json()[str(b)]["state"] == "connected"
    notes = client.get("/api/v1/notifications", headers=ha).json()
    assert any("accepted your connection request" in n["message"] for n in notes)
    # removing a connection lets either side start over
    assert client.delete(f"/api/v1/connections/{listing['id']}", headers=ha).json()["status"] == "removed"
    assert client.get(f"/api/v1/connections/statuses?ids={b}", headers=ha).json()[str(b)]["state"] == "none"


def test_mutual_request_auto_accepts(client):
    a, ha = make_user(client, "Cara")
    b, hb = make_user(client, "Dan")
    assert client.post("/api/v1/connections/", headers=ha, json={"receiver_id": b}).status_code == 201
    back = client.post("/api/v1/connections/", headers=hb, json={"receiver_id": a})
    assert back.status_code == 201
    assert back.json()["auto_accepted"] is True and back.json()["status"] == "accepted"


def test_withdraw_then_resend(client):
    a, ha = make_user(client, "Eve")
    b, hb = make_user(client, "Finn")
    req = client.post("/api/v1/connections/", headers=ha, json={"receiver_id": b}).json()
    assert client.patch(f"/api/v1/connections/{req['id']}", headers=hb, json={"status": "withdrawn"}).status_code == 403
    assert client.patch(f"/api/v1/connections/{req['id']}", headers=ha, json={"status": "withdrawn"}).status_code == 200
    again = client.post("/api/v1/connections/", headers=ha, json={"receiver_id": b, "message": "Second try"})
    assert again.status_code == 201 and again.json()["status"] == "pending"


def test_decline_cooldown_only_blocks_the_sender(client):
    a, ha = make_user(client, "Gia")
    b, hb = make_user(client, "Hal")
    req = client.post("/api/v1/connections/", headers=ha, json={"receiver_id": b}).json()
    assert client.patch(f"/api/v1/connections/{req['id']}", headers=hb, json={"status": "declined"}).status_code == 200
    assert client.get(f"/api/v1/connections/statuses?ids={b}", headers=ha).json()[str(b)]["state"] == "cooldown"
    blocked = client.post("/api/v1/connections/", headers=ha, json={"receiver_id": b})
    assert blocked.status_code == 409 and "try again after" in blocked.json()["detail"]
    # the person who declined can still reach out themselves
    assert client.post("/api/v1/connections/", headers=hb, json={"receiver_id": a}).status_code == 201
    # and once the cooldown has passed the original sender can ask again
    other = make_user(client, "Ivy")
    req2 = client.post("/api/v1/connections/", headers=ha, json={"receiver_id": other[0]}).json()
    client.patch(f"/api/v1/connections/{req2['id']}", headers=other[1], json={"status": "declined"})
    with SessionLocal() as db:
        row = db.get(ConnectionRequest, req2["id"])
        row.created_at = datetime.now(timezone.utc) - timedelta(days=15)
        db.commit()
    assert client.post("/api/v1/connections/", headers=ha, json={"receiver_id": other[0]}).status_code == 201


def test_blocked_users_cannot_send_requests(client):
    a, ha = make_user(client, "Jon")
    b, hb = make_user(client, "Kai")
    assert client.post(f"/api/v1/safety/block/{a}", headers=hb).status_code == 200  # Kai blocks Jon
    assert client.post("/api/v1/connections/", headers=ha, json={"receiver_id": b}).status_code == 403
    assert client.get(f"/api/v1/connections/statuses?ids={b}", headers=ha).json()[str(b)]["state"] == "blocked"
    assert client.delete(f"/api/v1/safety/block/{a}", headers=hb).status_code == 200
    assert client.post("/api/v1/connections/", headers=ha, json={"receiver_id": b}).status_code == 201


def test_daily_request_limit(client, monkeypatch):
    monkeypatch.setattr("app.core.config.settings.rate_limit_enabled", False)  # this test creates 22 accounts
    a, ha = make_user(client, "Lena")
    targets = [make_user(client, f"T{i}")[0] for i in range(21)]
    for t in targets[:20]:
        assert client.post("/api/v1/connections/", headers=ha, json={"receiver_id": t}).status_code == 201
    over = client.post("/api/v1/connections/", headers=ha, json={"receiver_id": targets[20]})
    assert over.status_code == 429


def test_feed_reactions_comments_saves(client):
    a, ha = make_user(client, "Mia")
    b, hb = make_user(client, "Ned")
    post = client.post("/api/v1/posts", headers=ha, json={"body": "How do clinicians and designers work together?", "topic": "Research"}).json()
    pid = post["id"]
    reacted = client.post(f"/api/v1/posts/{pid}/react", headers=hb).json()\n    assert reacted["liked"] is True and reacted["likes"] == 1 and reacted["my_reaction"] == "like"\n    assert reacted["reactions"]["like"] == 1
    assert client.post(f"/api/v1/posts/{pid}/comments", headers=hb, json={"body": "Start with shared problems."}).status_code == 201
    assert client.post(f"/api/v1/posts/{pid}/save", headers=hb).json() == {"saved": True}
    mine = next(p for p in client.get("/api/v1/posts", headers=hb).json() if p["id"] == pid)
    assert mine["likes"] == 1 and mine["comments"] == 1 and mine["liked"] and mine["saved"]
    assert [p["id"] for p in client.get("/api/v1/posts/saved", headers=hb).json()] == [pid]
    # anonymous visitors still see the feed, just without personal state
    anon = next(p for p in client.get("/api/v1/posts").json() if p["id"] == pid)
    assert anon["liked"] is False
    unreacted = client.post(f"/api/v1/posts/{pid}/react", headers=hb).json()\n    assert unreacted["liked"] is False and unreacted["likes"] == 0 and unreacted["my_reaction"] is None
    assert any("commented" in n["message"] for n in client.get("/api/v1/notifications", headers=ha).json())


def test_learner_meta_and_matching(client):
    a, ha = make_user(client, "Nia", member_type="learner")
    b, hb = make_user(client, "Omar")
    assert client.get("/api/v1/profiles/me/meta", headers=ha).json()["member_type"] == "learner"
    client.put("/api/v1/profiles/me/meta", headers=ha, json={"learning": ["Data science"], "offers": ["Illustration"], "onboarded": True})
    client.put("/api/v1/profiles/me", headers=ha, json={"display_name": "Nia", "headline": "", "industry": "Education", "role": "Student", "location": "", "skills": [], "interests": ["Climate"], "collaboration_goals": [], "about": ""})
    client.put("/api/v1/profiles/me", headers=hb, json={"display_name": "Omar", "headline": "", "industry": "Technology", "role": "Analyst", "location": "", "skills": ["Data science"], "interests": [], "collaboration_goals": [], "about": ""})
    recs = client.get("/api/v1/profiles/recommendations/me", headers=ha).json()
    omar = next(r for r in recs if r["user_id"] == b)
    assert "can help you learn" in omar["match_reason"]
    bad = client.put("/api/v1/profiles/me/meta", headers=ha, json={"member_type": "wizard"})
    assert bad.status_code == 422


def test_projects_join_flow(client):
    a, ha = make_user(client, "Pia")
    b, hb = make_user(client, "Quin")
    pid = client.post("/api/v1/projects", headers=ha, json={"title": "Clinic app", "description": "d", "skills_needed": ["Design"]}).json()["id"]
    assert client.post(f"/api/v1/projects/{pid}/join", headers=ha, json={}).status_code == 400
    j = client.post(f"/api/v1/projects/{pid}/join", headers=hb, json={"message": "I design"})
    assert j.status_code == 201
    assert client.post(f"/api/v1/projects/{pid}/join", headers=hb, json={}).status_code == 409
    listing = next(p for p in client.get("/api/v1/projects", headers=ha).json() if p["id"] == pid)
    assert listing["pending_requests"] == 1 and listing["is_owner"]
    assert client.patch(f"/api/v1/projects/requests/{j.json()['id']}", headers=hb, json={"status": "accepted"}).status_code == 404
    assert client.patch(f"/api/v1/projects/requests/{j.json()['id']}", headers=ha, json={"status": "accepted"}).status_code == 200
    assert client.patch(f"/api/v1/projects/{pid}", headers=ha, json={"status": "completed"}).status_code == 200
    profile_id = client.get("/api/v1/profiles/me", headers=hb).json()["id"]
    collabs = client.get(f"/api/v1/profiles/{profile_id}/collaborations").json()
    assert collabs and collabs[0]["role"] == "Contributed"


def test_invites_and_referrals(client):
    a, ha = make_user(client, "Rae")
    invite = client.get("/api/v1/invites/me", headers=ha).json()
    assert invite["referred"] == 0 and invite["code"] in invite["link"]
    make_user(client, "Sol", ref=invite["code"])
    assert client.get("/api/v1/invites/me", headers=ha).json()["referred"] == 1


def test_email_verification_and_password_reset(client):
    suffix = uuid4().hex
    email = f"tess-{suffix}@example.com"
    r = client.post("/api/v1/auth/register", json={"email": email, "password": "StrongPass123!", "display_name": "Tess"})
    headers = {"Authorization": f"Bearer {r.json()['access_token']}"}
    assert client.get("/api/v1/auth/status", headers=headers).json()["email_verified"] is False
    # tokens are single-use and only their hash is stored, so mint one the way the service does
    from app.services.extras import issue_token
    with SessionLocal() as db:
        uid = client.get("/api/v1/auth/me", headers=headers).json()["id"]
        token = issue_token(db, uid, "verify", 1)
        db.commit()
        assert all(len(t.token_hash) == 64 and t.token_hash != token for t in db.scalars(select(EmailToken).where(EmailToken.user_id == uid)))
    assert client.post("/api/v1/auth/verify/confirm", json={"token": token}).status_code == 200
    assert client.post("/api/v1/auth/verify/confirm", json={"token": token}).status_code == 400
    assert client.get("/api/v1/auth/status", headers=headers).json()["email_verified"] is True
    # password reset answers the same for unknown addresses
    assert client.post("/api/v1/auth/password/forgot", json={"email": "nobody@example.com"}).json() == {"status": "ok"}
    assert client.post("/api/v1/auth/password/forgot", json={"email": email}).json() == {"status": "ok"}
    with SessionLocal() as db:
        reset = issue_token(db, uid, "reset", 1)
        db.commit()
    assert client.post("/api/v1/auth/password/reset", json={"token": reset, "password": "BrandNewPass456!"}).status_code == 200
    assert client.post("/api/v1/auth/login", json={"email": email, "password": "BrandNewPass456!"}).status_code == 200
    assert client.post("/api/v1/auth/login", json={"email": email, "password": "StrongPass123!"}).status_code == 401
    assert client.post("/api/v1/auth/password/reset", json={"token": reset, "password": "AnotherPass789!"}).status_code == 400
    with SessionLocal() as db:
        expired = issue_token(db, uid, "reset", 1)
        row = db.scalar(select(EmailToken).where(EmailToken.user_id == uid, EmailToken.kind == "reset", EmailToken.used_at.is_(None)))
        row.expires_at = datetime.now(timezone.utc) - timedelta(minutes=1)
        db.commit()
    assert client.post("/api/v1/auth/password/reset", json={"token": expired, "password": "AnotherPass789!"}).status_code == 400


def test_login_is_rate_limited(client):
    email = f"rl-{uuid4().hex}@example.com"
    codes = [client.post("/api/v1/auth/login", json={"email": email, "password": "wrong-password"}).status_code for _ in range(11)]
    assert codes[:10] == [401] * 10 and codes[10] == 429


def test_match_feedback(client):
    a, ha = make_user(client, "Uma")
    assert client.post("/api/v1/feedback/match", headers=ha, json={"profile_id": 1, "helpful": False, "query": "designer"}).status_code == 201
    assert client.post("/api/v1/feedback/match", headers=ha, json={"profile_id": 1, "helpful": "no"}).status_code == 422
