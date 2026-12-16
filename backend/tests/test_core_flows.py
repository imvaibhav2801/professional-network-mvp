from uuid import uuid4
from fastapi.testclient import TestClient
from app.main import app

def test_account_profile_and_connection_flow():
    suffix = uuid4().hex
    with TestClient(app) as client:
        first = client.post("/api/v1/auth/register", json={
            "email": f"first-{suffix}@example.com",
            "password": "StrongPass123!",
            "display_name": "First Member",
        })
        assert first.status_code == 201
        first_token = first.json()["access_token"]
        first_headers = {"Authorization": f"Bearer {first_token}"}

        me = client.get("/api/v1/auth/me", headers=first_headers)
        assert me.status_code == 200
        first_id = me.json()["id"]

        profile = client.put("/api/v1/profiles/me", headers=first_headers, json={
            "display_name": "First Member",
            "headline": "Curious builder",
            "industry": "Technology",
            "role": "Student",
            "location": "Bengaluru",
            "skills": ["Python", "Product"],
            "interests": ["Climate", "Education"],
            "collaboration_goals": ["Mentorship"],
            "about": "Interested in cross-industry collaboration.",
        })
        assert profile.status_code == 200
        assert "Python" in profile.json()["skills"]

        second = client.post("/api/v1/auth/register", json={
            "email": f"second-{suffix}@example.com",
            "password": "StrongPass123!",
            "display_name": "Second Member",
        })
        assert second.status_code == 201
        second_id = client.get(
            "/api/v1/auth/me",
            headers={"Authorization": f"Bearer {second.json()['access_token']}"},
        ).json()["id"]

        request = client.post("/api/v1/connections/", headers=first_headers, json={
            "receiver_id": second_id,
            "message": "Your work looks complementary to my interests.",
        })
        assert request.status_code == 201
        assert request.json()["status"] == "pending"

        second_headers = {"Authorization": f"Bearer {second.json()['access_token']}"}
        incoming = client.get("/api/v1/connections/", headers=second_headers)
        assert incoming.status_code == 200
        request_id = incoming.json()[0]["id"]
        accepted = client.patch(
            f"/api/v1/connections/{request_id}",
            headers=second_headers,
            json={"status": "accepted"},
        )
        assert accepted.status_code == 200
        assert accepted.json()["status"] == "accepted"
