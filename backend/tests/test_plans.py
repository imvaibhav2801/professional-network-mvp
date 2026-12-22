import uuid
from datetime import datetime, timedelta, timezone
import pytest
from fastapi.testclient import TestClient
from app.db import SessionLocal
from app.main import app
from app.models import Subscription, User
from sqlalchemy import select

V1 = "/api/v1"


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as c:
        yield c


def make(client, name):
    email = f"p{uuid.uuid4().hex[:8]}@example.com"
    r = client.post(f"{V1}/auth/register", json={"display_name": name, "email": email, "password": "password123"})
    return {"Authorization": "Bearer " + r.json()["access_token"]}, email


def grant(email, plan, days=30):
    with SessionLocal() as db:
        uid = db.scalar(select(User.id).where(User.email == email))
        db.merge(Subscription(user_id=uid, plan=plan, period="monthly", active_until=datetime.now(timezone.utc) + timedelta(days=days)))
        db.commit()


def save(client, h, i):
    return client.post(f"{V1}/engage/saved-searches", headers=h, json={"label": f"s{i}", "search_type": "jobs", "query": f"term{i}", "category": "", "location": "", "alert_enabled": True})


def test_saved_search_cap_and_upgrade(client):
    h, email = make(client, "Saver")
    assert [save(client, h, i).status_code for i in range(3)] == [201, 201, 201]
    r = save(client, h, 4)
    assert r.status_code == 402 and "Premium" in r.json()["detail"]
    grant(email, "Premium")
    assert save(client, h, 5).status_code == 201
    assert client.get(f"{V1}/payments/me", headers=h).json()["limits"]["saved_searches"] == 15


def test_expired_plan_falls_back_to_free(client):
    h, email = make(client, "Lapsed")
    grant(email, "Premium", days=-1)
    assert client.get(f"{V1}/payments/me", headers=h).json()["plan"] == "Free"
    assert client.get(f"{V1}/payments/me", headers=h).json()["limits"]["open_rooms"] == 2


def test_room_cap(client):
    h, email = make(client, "Roomer")
    room = lambda i: client.post(f"{V1}/engage/rooms", headers=h, json={"title": f"Room number {i}", "purpose": "Working together", "topic": "General"})
    assert [room(i).status_code for i in range(2)] == [201, 201]
    assert room(3).status_code == 402
    grant(email, "Pro")
    assert room(4).status_code == 201


def test_viewer_list_trimmed_for_free(client):
    owner, oemail = make(client, "Famous")
    me = client.get(f"{V1}/profiles/me", headers=owner).json()
    # create a profile for the owner and 5 viewers who each open it
    client.put(f"{V1}/profiles/me", headers=owner, json={"display_name": "Famous", "headline": "Chef", "industry": "Food", "role": "Chef", "location": "", "skills": [], "interests": [], "collaboration_goals": [], "about": ""})
    pid = client.get(f"{V1}/profiles/me", headers=owner).json()["id"]
    for i in range(5):
        v, _ = make(client, f"Viewer{i}x")
        client.put(f"{V1}/profiles/me", headers=v, json={"display_name": f"Viewer{i}x", "headline": "x", "industry": "Food", "role": "Cook", "location": "", "skills": [], "interests": [], "collaboration_goals": [], "about": ""})
        client.post(f"{V1}/profiles/{pid}/view", headers=v)
    free = client.get(f"{V1}/profiles/me/views", headers=owner).json()
    assert len(free["recent"]) == 3 and free["hidden"] == 2
    grant(oemail, "Premium")
    paid = client.get(f"{V1}/profiles/me/views", headers=owner).json()
    assert len(paid["recent"]) == 5 and paid["hidden"] == 0
