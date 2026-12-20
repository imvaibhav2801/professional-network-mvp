import uuid
from fastapi.testclient import TestClient
from app.core.config import settings
from app.main import app

client = TestClient(app)
V1 = "/api/v1/learn"

def test_provider_publish_import_click_and_analytics():
    email = f"prov{uuid.uuid4().hex[:8]}@example.com"
    r = client.post("/api/v1/auth/register", json={"display_name": "Prov Owner", "email": email, "password": "password123"})
    h = {"Authorization": "Bearer " + r.json()["access_token"]}
    settings.learning_admin_emails = email
    pr = client.post(f"{V1}/providers", headers=h, json={"provider_type": "learning_platform", "name": "Example Academy", "description": "An online academy with courses in design, business and technology.", "website": "https://example.com"})
    assert pr.status_code == 201, pr.text
    pid = pr.json()["id"] if "id" in pr.json() else client.get(f"{V1}/providers/mine", headers=h).json()["id"]
    rows = [
        {"title": "Intro to Design", "summary": "A hands-on introduction to visual design for beginners and career changers.", "category": "Design", "purchase_url": "https://example.com/c/design?ref=abc", "tags": "ui, ux", "certificate": "yes"},
        {"title": "Intro to Design again", "summary": "Same link, so this row must be skipped as a duplicate of the first.", "category": "Design", "purchase_url": "https://example.com/c/design?ref=abc/"},
        {"title": "No link", "summary": "This row has no purchase link so it must be reported as an error.", "category": "Design"},
        {"title": "Bad link", "summary": "This row has a javascript link which must never be accepted at all.", "category": "Design", "purchase_url": "javascript:alert(1)"},
    ]
    imp = client.post(f"{V1}/courses/import", headers=h, json={"courses": rows}).json()
    assert imp["created"] == 1 and imp["skipped_duplicates"] == 1 and len(imp["errors"]) == 2
    assert client.get(f"{V1}/provider/{pid}/courses").status_code == 404
    assert client.patch(f"{V1}/admin/providers/{pid}", params={"status": "approved"}, headers=h).status_code == 200
    assert client.patch(f"{V1}/admin/providers/{pid}/approve-courses", headers=h).json()["approved"] == 1
    listing = client.get(f"{V1}/provider/{pid}/courses").json()
    cid = listing["courses"][0]["id"]
    out = client.post(f"{V1}/courses/{cid}/click", params={"source": "learn"}).json()["redirect_url"]
    assert "ref=abc" in out and "utm_source=crosslore" in out and f"utm_content=course-{cid}" in out
    an = client.get(f"{V1}/analytics/mine", headers=h).json()
    assert an["external_clicks"] == 1 and an["clicks_30_days"] == 1 and len(an["daily"]) == 30 and an["per_course"][0]["clicks"] == 1
    settings.learning_admin_emails = ""

def test_import_requires_provider():
    r = client.post("/api/v1/auth/register", json={"display_name": "No Prov", "email": f"np{uuid.uuid4().hex[:8]}@example.com", "password": "password123"})
    h = {"Authorization": "Bearer " + r.json()["access_token"]}
    assert client.post(f"{V1}/courses/import", headers=h, json={"courses": [{"title": "x"}]}).status_code == 403
