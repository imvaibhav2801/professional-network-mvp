import base64
import uuid
from fastapi.testclient import TestClient
from app.main import app

import pytest

@pytest.fixture(scope="module", autouse=True)
def _boot():
    global client
    with TestClient(app) as client:
        yield

client = None
V1 = "/api/v1"
PNG = base64.b64encode(b"\x89PNG\r\n\x1a\n" + b"0" * 64).decode()

def make(name):
    r = client.post(f"{V1}/auth/register", json={"display_name": name, "email": f"g{uuid.uuid4().hex[:8]}@example.com", "password": "password123"})
    return {"Authorization": "Bearer " + r.json()["access_token"]}

def test_gig_lifecycle():
    poster, pro = make("Poster"), make("Photographer Pat")
    client.put(f"{V1}/profiles/me", headers=pro, json={"display_name": "Photographer Pat", "headline": "Event photographer", "industry": "Media", "role": "Photographer", "location": "Pune", "skills": ["Photography"], "interests": [], "collaboration_goals": [], "about": ""})
    g = client.post(f"{V1}/gigs", headers=poster, json={"title": "Photographer for a wedding", "description": "Need a photography team for a two day wedding in Pune.", "category": "Photography & Video", "location": "Pune", "mode": "on_site", "budget": "₹20,000"})
    assert g.status_code == 201, g.text
    gid = g.json()["id"]
    assert client.post(f"{V1}/gigs", headers=poster, json={"title": "x", "description": "too short"}).status_code == 422
    found = client.get(f"{V1}/gigs", params={"q": "wedding", "location": "pune"}, headers=pro).json()
    assert found and found[0]["id"] == gid and found[0]["matches_you"] == ["Photography"]
    assert client.get(f"{V1}/gigs", params={"mode": "remote"}).json() == [] or all(x["mode"] != "on_site" for x in client.get(f"{V1}/gigs", params={"mode": "remote"}).json())
    assert client.post(f"{V1}/gigs/{gid}/respond", headers=poster, json={"message": "I will do it myself.", "quote": ""}).status_code == 409
    assert client.post(f"{V1}/gigs/{gid}/respond", headers=pro, json={"message": "I have shot 30 weddings and can travel.", "quote": "₹18,000"}).status_code == 201
    assert client.post(f"{V1}/gigs/{gid}/respond", headers=pro, json={"message": "Duplicate attempt here.", "quote": ""}).status_code == 409
    assert client.get(f"{V1}/gigs/{gid}/responses", headers=pro).status_code == 404
    rs = client.get(f"{V1}/gigs/{gid}/responses", headers=poster).json()
    assert len(rs) == 1 and rs[0]["quote"] == "₹18,000"
    assert client.patch(f"{V1}/gigs/{gid}/responses/{rs[0]['id']}", params={"status": "hired"}, headers=poster).status_code == 200
    assert client.get(f"{V1}/gigs", headers=pro).json() == []  # filled gigs leave the board
    assert client.get(f"{V1}/gigs/responded", headers=pro).json()[0]["response"]["status"] == "hired"
    assert client.get(f"{V1}/gigs/mine", headers=poster).json()[0]["status"] == "filled"

def test_gallery_rules():
    h = make("Gallery Owner")
    pid = client.put(f"{V1}/profiles/me", headers=h, json={"display_name": "Gallery Owner", "headline": "Carpenter", "industry": "Construction", "role": "Carpenter", "location": "", "skills": [], "interests": [], "collaboration_goals": [], "about": ""}).json()["id"]
    ok = client.post(f"{V1}/profiles/me/gallery", headers=h, json={"data_url": "data:image/png;base64," + PNG, "caption": "Oak table"})
    assert ok.status_code == 201, ok.text
    iid = ok.json()["id"]
    bad = base64.b64encode(b"not an image at all").decode()
    assert client.post(f"{V1}/profiles/me/gallery", headers=h, json={"data_url": "data:image/png;base64," + bad}).status_code == 422
    assert client.post(f"{V1}/profiles/me/gallery", headers=h, json={"data_url": "data:image/svg+xml;base64," + PNG}).status_code == 422
    listing = client.get(f"{V1}/profiles/{pid}/gallery").json()
    assert listing[0]["caption"] == "Oak table"
    img = client.get(f"{V1}/profiles/{pid}/gallery/{iid}")
    assert img.status_code == 200 and img.headers["content-type"] == "image/png"
    other = make("Other")
    assert client.delete(f"{V1}/profiles/me/gallery/{iid}", headers=other).status_code == 404
    assert client.delete(f"{V1}/profiles/me/gallery/{iid}", headers=h).status_code == 204
    assert client.get(f"{V1}/profiles/{pid}/gallery").json() == []
