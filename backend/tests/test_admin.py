import uuid
import pytest
from fastapi.testclient import TestClient
from app.core.config import settings
from app.main import app

V1 = "/api/v1"

@pytest.fixture(scope="module")
def client():
    with TestClient(app) as c:
        yield c

def make(client, name, email=None):
    email = email or f"a{uuid.uuid4().hex[:8]}@example.com"
    r = client.post(f"{V1}/auth/register", json={"display_name": name, "email": email, "password": "password123"})
    return {"Authorization": "Bearer " + r.json()["access_token"]}, email

def test_admin_flow(client):
    admin, admin_email = make(client, "Founder")
    user, user_email = make(client, "Troublemaker")
    other, _ = make(client, "Reporter")
    settings.admin_emails = ""
    assert client.get(f"{V1}/admin/overview", headers=admin).status_code == 403
    settings.admin_emails = admin_email
    try:
        assert client.get(f"{V1}/admin/me", headers=admin).json() == {"is_admin": True}
        assert client.get(f"{V1}/admin/me", headers=user).json() == {"is_admin": False}
        assert client.get(f"{V1}/admin/overview", headers=user).status_code == 403
        ov = client.get(f"{V1}/admin/overview", headers=admin).json()
        assert ov["metrics"]["members"] >= 3 and len(ov["signups_14d"]) == 14 and {c["key"] for c in ov["checks"]} >= {"database", "smtp", "jwt"}
        uid = client.get(f"{V1}/auth/me", headers=user).json()["id"]
        post = client.post(f"{V1}/posts", headers=user, json={"body": "Buy cheap watches now", "topic": "General"})
        assert client.post(f"{V1}/safety/report/{uid}", headers=other, json={"reason": "Spam", "details": "Scam posts"}).status_code in (200, 201)
        reps = client.get(f"{V1}/admin/reports", headers=admin).json()
        rid = next(r["id"] for r in reps if r["reported"]["user_id"] == uid)
        assert client.post(f"{V1}/admin/reports/{rid}/resolve", headers=user, json={"action": "dismiss"}).status_code == 403
        assert client.post(f"{V1}/admin/reports/{rid}/resolve", headers=admin, json={"action": "suspend", "note": "Spam"}).json()["status"] == "suspended"
        assert client.post(f"{V1}/admin/reports/{rid}/resolve", headers=admin, json={"action": "dismiss"}).status_code == 409
        assert client.get(f"{V1}/auth/me", headers=user).status_code == 401
        assert client.post(f"{V1}/auth/login", json={"email": user_email, "password": "password123"}).status_code == 403
        assert all(r["id"] != rid for r in client.get(f"{V1}/admin/reports", headers=admin).json())
        assert client.post(f"{V1}/admin/users/{uid}/status", params={"active": "true"}, headers=admin).json()["suspended"] is False
        assert client.post(f"{V1}/auth/login", json={"email": user_email, "password": "password123"}).status_code == 200
        posts = client.get(f"{V1}/admin/posts", params={"q": "cheap watches"}, headers=admin).json()
        assert posts and client.delete(f"{V1}/admin/posts/{posts[0]['id']}", headers=admin).status_code == 200
        assert client.get(f"{V1}/admin/posts", params={"q": "cheap watches"}, headers=admin).json() == []
        assert {"suspend", "reinstate", "remove_post"} <= {l["action"] for l in client.get(f"{V1}/admin/log", headers=admin).json()}
        aid = client.get(f"{V1}/auth/me", headers=admin).json()["id"]
        assert client.post(f"{V1}/admin/users/{aid}/status", params={"active": "false"}, headers=admin).status_code == 422
        assert "sent" in client.post(f"{V1}/admin/test-email", headers=admin).json()
    finally:
        settings.admin_emails = ""


def test_retention(client):
    admin, admin_email = make(client, "Founder R")
    user, _ = make(client, "Active R")
    settings.admin_emails = admin_email
    try:
        client.post(f"{V1}/posts", headers=user, json={"body": "Hello retention", "topic": "General"})
        client.post(f"{V1}/insights/activity", headers=user, json={"activity_type": "website", "duration_seconds": 60, "section": "Home"})
        d = client.get(f"{V1}/admin/retention", headers=admin).json()
        assert d["dau"] >= 1 and d["wau"] >= d["dau"] and d["mau"] >= d["wau"] and len(d["cohorts"]) == 8
        cur = d["cohorts"][-1]
        assert cur["size"] >= 2 and cur["weeks"][0]["week"] == 0 and cur["weeks"][0]["partial"] is True and cur["weeks"][0]["active"] >= 1
        assert client.get(f"{V1}/admin/retention", headers=user).status_code == 403
        assert client.get(f"{V1}/admin/retention", params={"weeks": 1}, headers=admin).status_code == 422
    finally:
        settings.admin_emails = ""
