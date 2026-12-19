import uuid
from fastapi import status
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)
V1 = "/api/v1"

def make():
    r = client.post(f"{V1}/auth/register", json={"display_name": "Rich Profile", "email": f"x{uuid.uuid4().hex[:8]}@example.com", "password": "password123"})
    return {"Authorization": "Bearer " + r.json()["access_token"]}

def test_extra_round_trip_and_cleaning():
    h = make()
    body = {"pronouns": "she/her", "identity_type": "Founder", "experience_stage": "3–5 years", "secondary_industries": ["Design", "Education"],
            "languages": [{"name": "English", "level": "Fluent"}, {"name": "", "level": "x"}],
            "certifications": [{"name": "PMP", "issuer": "PMI", "year": "2024", "url": ""}],
            "volunteering": [{"role": "Mentor", "organization": "Code Club", "period": "2023", "description": "Weekly"}],
            "website": "example.com"}
    r = client.put(f"{V1}/profiles/me/extra", json=body, headers=h)
    assert r.status_code == 200
    d = r.json()
    assert d["website"] == "https://example.com"
    assert d["languages"] == [{"name": "English", "level": "Fluent"}]
    assert d["certifications"][0]["issuer"] == "PMI"
    assert client.get(f"{V1}/profiles/me/extra", headers=h).json()["pronouns"] == "she/her"
    pid = client.get(f"{V1}/profiles/me", headers=h).json()["id"]
    assert client.get(f"{V1}/profiles/{pid}/extra").json()["identity_type"] == "Founder"

def test_extra_rejects_bad_website_and_requires_auth():
    h = make()
    assert client.put(f"{V1}/profiles/me/extra", json={"website": "javascript:alert(1)"}, headers=h).status_code == 422
    assert client.put(f"{V1}/profiles/me/extra", json={}).status_code == 401
    assert client.get(f"{V1}/profiles/999999/extra").status_code == 404
