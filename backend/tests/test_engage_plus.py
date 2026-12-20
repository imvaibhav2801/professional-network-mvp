import uuid
import pytest
from fastapi.testclient import TestClient
from app.core.config import settings
from app.main import app

V1 = "/api/v1"
client = None

@pytest.fixture(scope="module", autouse=True)
def _boot():
    global client
    with TestClient(app) as c:
        client = c
        yield

def make(name):
    r = client.post(f"{V1}/auth/register", json={"display_name": name, "email": f"e{uuid.uuid4().hex[:8]}@example.com", "password": "password123"})
    return {"Authorization": "Bearer " + r.json()["access_token"]}

def test_job_alert_notifies_once():
    poster, seeker = make("Poster"), make("Seeker")
    sid = client.post(f"{V1}/engage/saved-searches", headers=seeker, json={"label": "Welders", "search_type": "gigs", "query": "welding"}).json()["id"]
    assert client.post(f"{V1}/engage/saved-searches/refresh", headers=seeker).json()["notifications"] == 0
    gid = client.post(f"{V1}/gigs", headers=poster, json={"title": "Welding work for a gate", "description": "Need a welder to fabricate and fit a steel gate in Pune.", "category": "Home & Trades", "location": "Pune"}).json()["id"]
    assert client.post(f"{V1}/engage/saved-searches/refresh", headers=seeker).json()["notifications"] == 1
    assert client.post(f"{V1}/engage/saved-searches/refresh", headers=seeker).json()["notifications"] == 0
    assert client.get(f"{V1}/engage/saved-searches/{sid}/matches", headers=seeker).json()[0]["title"].startswith("Welding")
    client.patch(f"{V1}/gigs/{gid}", params={"status": "closed"}, headers=poster)  # keep other tests' board clean
    assert client.post(f"{V1}/engage/saved-searches", headers=seeker, json={"label": "Jobs", "search_type": "jobs", "query": "designer"}).status_code == 201

def test_room_workspace_is_members_only():
    owner, member, outsider = make("Owner"), make("Member"), make("Outsider")
    room = client.post(f"{V1}/engage/rooms", headers=owner, json={"title": "Community garden app", "purpose": "Build it", "topic": "Tech"}).json()
    rid = room["id"]
    assert client.get(f"{V1}/engage/rooms/{rid}", headers=outsider).status_code == 404
    assert client.post(f"{V1}/engage/rooms/{rid}/join", headers=member).status_code == 200
    mid = client.get(f"{V1}/engage/rooms/{rid}", headers=member).json()["members"][1]["user_id"]
    assert client.post(f"{V1}/engage/rooms/{rid}/messages", headers=member, json={"body": "Hello team"}).status_code == 201
    assert client.post(f"{V1}/engage/rooms/{rid}/messages", headers=outsider, json={"body": "hi"}).status_code == 404
    msgs = client.get(f"{V1}/engage/rooms/{rid}/messages", headers=owner).json()
    assert msgs[-1]["body"] == "Hello team" and client.get(f"{V1}/engage/rooms/{rid}/messages", params={"after": msgs[-1]["id"]}, headers=owner).json() == []
    t = client.post(f"{V1}/engage/rooms/{rid}/tasks", headers=owner, json={"title": "Sketch the screens", "assignee_id": mid}).json()
    assert t["assignee"]["name"] and client.post(f"{V1}/engage/rooms/{rid}/tasks", headers=owner, json={"title": "Bad", "assignee_id": 999999}).status_code == 422
    assert client.patch(f"{V1}/engage/rooms/{rid}/tasks/{t['id']}", params={"status": "done"}, headers=member).json()["status"] == "done"
    assert client.delete(f"{V1}/engage/rooms/{rid}/tasks/{t['id']}", headers=outsider).status_code == 404
    assert client.post(f"{V1}/engage/rooms/{rid}/links", headers=member, json={"title": "Figma", "url": "javascript:alert(1)"}).status_code == 422
    l = client.post(f"{V1}/engage/rooms/{rid}/links", headers=member, json={"title": "Figma", "url": "https://figma.com/file/x"}).json()
    assert client.delete(f"{V1}/engage/rooms/{rid}/links/{l['id']}", headers=owner).status_code == 204

def test_mentor_profile_listing_and_join_link():
    mentor, mentee = make("Mentor Mia"), make("Mentee Max")
    client.put(f"{V1}/profiles/me", headers=mentee, json={"display_name": "Mentee Max", "headline": "Student", "industry": "Tech", "role": "Student", "location": "", "skills": [], "interests": ["Product design"], "collaboration_goals": [], "about": ""})
    client.put(f"{V1}/profiles/me", headers=mentor, json={"display_name": "Mentor Mia", "headline": "Design lead", "industry": "Design", "role": "Lead", "location": "", "skills": [], "interests": [], "collaboration_goals": [], "about": ""})
    assert client.put(f"{V1}/engage/mentor-profile", headers=mentor, json={"topics": []}).status_code == 422
    assert client.put(f"{V1}/engage/mentor-profile", headers=mentor, json={"topics": ["Product design", "Portfolios"], "availability": "Weekends"}).status_code == 200
    listed = client.get(f"{V1}/engage/mentors/listed", headers=mentee).json()
    assert listed[0]["name"] == "Mentor Mia" and listed[0]["matches_you"] == ["Product design"]
    mid = listed[0]["user_id"]
    sid = client.post(f"{V1}/engage/mentor-sessions/{mid}", headers=mentee, json={"topic": "Portfolio review", "proposed_at": "2027-01-10T10:00"}).json()["id"]
    assert client.get(f"{V1}/engage/mentor-sessions/{sid}/join", headers=mentee).status_code == 409
    client.patch(f"{V1}/engage/mentor-sessions/{sid}", headers=mentor, json={"status": "accepted"})
    a = client.get(f"{V1}/engage/mentor-sessions/{sid}/join", headers=mentee).json()["url"]
    assert a == client.get(f"{V1}/engage/mentor-sessions/{sid}/join", headers=mentor).json()["url"] and "Crosslore-Mentoring" in a
    assert client.get(f"{V1}/engage/mentor-sessions/{sid}/join", headers=make("Nosy")).status_code == 404

def test_digest_and_ask_and_why():
    h, h2 = make("Digest User"), make("Other User")
    d = client.get(f"{V1}/engage/digest/content", headers=h).json()
    assert d["subject"] and "Digest User" in d["text"]
    assert client.post(f"{V1}/engage/digest/send-me", headers=h).json()["sent"] in (True, False)
    settings.digest_secret = "s3cret"
    assert client.post(f"{V1}/engage/digest/run", headers={"X-Digest-Secret": "wrong"}).status_code == 403
    assert "sent" in client.post(f"{V1}/engage/digest/run", headers={"X-Digest-Secret": "s3cret"}).json()
    settings.digest_secret = ""
    assert client.post(f"{V1}/engage/digest/run", headers={"X-Digest-Secret": ""}).status_code == 403
    p = client.post(f"{V1}/ask", headers=h, json={"kind": "ask", "title": "How do I price wedding photography?", "body": "Starting out in Pune.", "tags": ["Photography", "Pricing"]})
    assert p.status_code == 201, p.text
    pid = p.json()["id"]
    assert client.post(f"{V1}/ask/{pid}/replies", headers=h2, json={"body": "Start with a day rate and add a second-shooter fee."}).status_code == 201
    assert len(client.get(f"{V1}/ask/{pid}/replies", headers=h).json()) == 1
    assert client.get(f"{V1}/ask", params={"kind": "offer"}).json() == [] or all(x["kind"] == "offer" for x in client.get(f"{V1}/ask", params={"kind": "offer"}).json())
    assert client.patch(f"{V1}/ask/{pid}", params={"status": "closed"}, headers=h2).status_code == 404
    assert client.patch(f"{V1}/ask/{pid}", params={"status": "closed"}, headers=h).status_code == 200
    mine = client.get(f"{V1}/profiles/me", headers=h2).json()["id"]
    client.put(f"{V1}/profiles/me", headers=h, json={"display_name": "Digest User", "headline": "x", "industry": "Design", "role": "r", "location": "Pune", "skills": ["Figma", "Writing"], "interests": [], "collaboration_goals": [], "about": ""})
    client.put(f"{V1}/profiles/me", headers=h2, json={"display_name": "Other User", "headline": "y", "industry": "Healthcare", "role": "r", "location": "Pune, India", "skills": ["Writing"], "interests": [], "collaboration_goals": [], "about": ""})
    why = client.get(f"{V1}/insights/why", params={"profile_ids": str(mine)}, headers=h).json()[str(mine)]
    kinds = {r["kind"] for r in why["reasons"]}
    assert why["cross_industry"] and {"skills", "cross", "place"} <= kinds
