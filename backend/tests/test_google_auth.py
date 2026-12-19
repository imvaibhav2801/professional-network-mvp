import uuid
from fastapi.testclient import TestClient
from app.api import google_auth
from app.core.config import settings
from app.main import app

client = TestClient(app)
V1 = "/api/v1"
FAKE = "x" * 40

def test_providers_reflect_config(monkeypatch):
    monkeypatch.setattr(settings, "google_client_id", "")
    assert client.get(f"{V1}/auth/providers").json()["google"] is False
    monkeypatch.setattr(settings, "google_client_id", "abc.apps.googleusercontent.com")
    assert client.get(f"{V1}/auth/providers").json()["google"] is True

def test_google_disabled_without_client_id(monkeypatch):
    monkeypatch.setattr(settings, "google_client_id", "")
    assert client.post(f"{V1}/auth/google", json={"credential": FAKE}).status_code == 503

def test_google_rejects_bad_token(monkeypatch):
    monkeypatch.setattr(settings, "google_client_id", "abc")
    monkeypatch.setattr(settings, "rate_limit_enabled", False)
    def boom(_): raise ValueError("bad")
    monkeypatch.setattr(google_auth, "verify_google_token", boom)
    assert client.post(f"{V1}/auth/google", json={"credential": FAKE}).status_code == 401

def test_google_rejects_unverified_email(monkeypatch):
    monkeypatch.setattr(settings, "google_client_id", "abc")
    monkeypatch.setattr(settings, "rate_limit_enabled", False)
    monkeypatch.setattr(google_auth, "verify_google_token", lambda _: {"email": "a@b.com", "email_verified": False})
    assert client.post(f"{V1}/auth/google", json={"credential": FAKE}).status_code == 401

def test_google_creates_then_reuses_account(monkeypatch):
    monkeypatch.setattr(settings, "google_client_id", "abc")
    monkeypatch.setattr(settings, "rate_limit_enabled", False)
    email = f"g{uuid.uuid4().hex[:8]}@example.com"
    monkeypatch.setattr(google_auth, "verify_google_token", lambda _: {"email": email, "email_verified": True, "name": "Gita Rao"})
    first = client.post(f"{V1}/auth/google", json={"credential": FAKE, "member_type": "learner"})
    assert first.status_code == 200
    h = {"Authorization": "Bearer " + first.json()["access_token"]}
    assert client.get(f"{V1}/auth/me", headers=h).json()["email"] == email
    assert client.get(f"{V1}/auth/status", headers=h).json()["email_verified"] is True
    second = client.post(f"{V1}/auth/google", json={"credential": FAKE})
    me2 = client.get(f"{V1}/auth/me", headers={"Authorization": "Bearer " + second.json()["access_token"]}).json()
    assert me2["email"] == email
    # a Google-only account has no usable password
    assert client.post(f"{V1}/auth/login", json={"email": email, "password": "password123"}).status_code == 401

def test_google_signs_into_existing_password_account(monkeypatch):
    monkeypatch.setattr(settings, "google_client_id", "abc")
    monkeypatch.setattr(settings, "rate_limit_enabled", False)
    email = f"p{uuid.uuid4().hex[:8]}@example.com"
    reg = client.post(f"{V1}/auth/register", json={"display_name": "Pat Doe", "email": email, "password": "password123"})
    uid = client.get(f"{V1}/auth/me", headers={"Authorization": "Bearer " + reg.json()["access_token"]}).json()["id"]
    monkeypatch.setattr(google_auth, "verify_google_token", lambda _: {"email": email, "email_verified": True, "name": "Pat"})
    tok = client.post(f"{V1}/auth/google", json={"credential": FAKE}).json()["access_token"]
    assert client.get(f"{V1}/auth/me", headers={"Authorization": "Bearer " + tok}).json()["id"] == uid
