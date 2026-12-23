from fastapi.testclient import TestClient
from app.main import app


def test_browser_error_is_accepted():
    with TestClient(app) as c:
        r = c.post("/api/v1/client-errors", json={"message": "boom", "stack": "at x", "url": "/jobs"})
        assert r.status_code == 202 and r.json()["ok"] is True


def test_oversized_message_rejected():
    with TestClient(app) as c:
        assert c.post("/api/v1/client-errors", json={"message": "x" * 600}).status_code == 422
