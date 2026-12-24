import uuid
from fastapi.testclient import TestClient
from app.main import app


def _user(c):
    email = f"s{uuid.uuid4().hex[:8]}@example.com"
    r = c.post("/api/v1/auth/register", json={"display_name": "Searcher", "email": email, "password": "Password123!"})
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


def test_job_search_matches_words_in_any_order_and_job_page_is_public():
    with TestClient(app) as c:
        h = _user(c)
        j = c.post("/api/v1/professional/jobs", headers=h, json={"title": "Senior Developer (Python)", "company": "Acme Labs", "location": "Pune", "employment_type": "Full-time", "workplace_type": "Hybrid", "description": "Build services for a growing product team.", "skills": ["django"], "apply_url": ""})
        assert j.status_code == 201, j.text
        jid = j.json()["id"]
        assert any(x["id"] == jid for x in c.get("/api/v1/professional/jobs", params={"q": "python developer"}).json())
        assert any(x["id"] == jid for x in c.get("/api/v1/professional/jobs", params={"q": "acme pune"}).json())
        assert not any(x["id"] == jid for x in c.get("/api/v1/professional/jobs", params={"q": "python plumber"}).json())
        page = c.get(f"/api/v1/professional/jobs/{jid}")
        assert page.status_code == 200 and page.json()["company"] == "Acme Labs"
        assert c.get("/api/v1/professional/jobs/99999999").status_code == 404
        assert c.get("/api/v1/professional/jobs/mine", headers=h).status_code == 200
