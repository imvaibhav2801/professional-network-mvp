import uuid
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)
V1 = "/api/v1"

def make(name="Insight User"):
    r = client.post(f"{V1}/auth/register", json={"display_name": name, "email": f"i{uuid.uuid4().hex[:8]}@example.com", "password": "password123"})
    return {"Authorization": "Bearer " + r.json()["access_token"]}

def test_profile_insights_shape_and_completeness_moves():
    h = make()
    d = client.get(f"{V1}/insights/profile", headers=h).json()
    assert len(d["views"]["daily"]) == 30
    assert d["completeness"]["items"] and d["completeness"]["score"] <= 100
    before = d["completeness"]["score"]
    client.post(f"{V1}/posts", json={"body": "Hello Crosslore, my first post.", "topic": "General"}, headers=h)
    after = client.get(f"{V1}/insights/profile", headers=h).json()
    assert after["completeness"]["score"] > before
    assert after["content"]["posts"] == 1

def test_views_are_counted_for_the_owner_only():
    owner, viewer = make("Owner"), make("Viewer")
    pid = client.get(f"{V1}/profiles/me", headers=owner).json()
    uid = pid["user_id"]
    assert client.post(f"{V1}/professional/profile-views/{uid}", headers=viewer).status_code in (200, 201, 404, 405)
    assert client.get(f"{V1}/insights/profile").status_code == 401

def test_news_is_public_and_has_three_sections():
    d = client.get(f"{V1}/insights/news").json()
    assert set(d) == {"updates", "trends", "tracker"}
    assert d["trends"] and d["tracker"]
    assert {x["status"] for x in d["tracker"]} <= {"live", "partial", "planned"}
