import uuid
import pytest
from fastapi.testclient import TestClient
from app.api import engage_plus
from app.main import app

V1 = "/api/v1"


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as c:
        yield c


def member(client):
    r = client.post(f"{V1}/auth/register", json={"display_name": "Digest Reader", "email": f"d{uuid.uuid4().hex[:8]}@example.com", "password": "password123"})
    return {"Authorization": "Bearer " + r.json()["access_token"]}


def me_id(client, h):
    return client.get(f"{V1}/auth/me", headers=h).json()["id"]


def test_digest_carries_unsubscribe_link_and_header(client):
    h = member(client)
    d = client.get(f"{V1}/engage/digest/content", headers=h).json()
    uid = me_id(client, h)
    assert f"/unsubscribe?u={uid}&t=" in d["text"]
    assert d["headers"]["List-Unsubscribe-Post"] == "List-Unsubscribe=One-Click"
    assert f"/engage/digest/unsubscribe?u={uid}&t=" in d["headers"]["List-Unsubscribe"]


def test_unsubscribe_turns_digest_off_without_signing_in(client):
    h = member(client)
    client.put(f"{V1}/engage/digest", headers=h, json={"cadence": "weekly", "email_enabled": True})
    uid = me_id(client, h)
    tok = engage_plus._unsub_token(uid)
    assert client.post(f"{V1}/engage/digest/unsubscribe?u={uid}&t=wrong").status_code == 400
    assert client.post(f"{V1}/engage/digest/unsubscribe?u={uid}&t={tok}").json() == {"ok": True}
    prefs = client.get(f"{V1}/engage/digest", headers=h).json()
    assert prefs["email_enabled"] is False
    # A token for one member can't switch off another member's digest
    other = member(client)
    assert client.post(f"{V1}/engage/digest/unsubscribe?u={me_id(client, other)}&t={tok}").status_code == 400


def test_queued_email_keeps_headers_for_the_worker(client):
    from sqlalchemy import select
    from app.db import SessionLocal
    from app.models import EmailOutbox, EmailOutboxHeader
    from app.services.email import send_email
    to = f"q{uuid.uuid4().hex[:6]}@example.com"
    assert send_email(to, "Subject", "Body", {"List-Unsubscribe": "<https://x/u>"})
    with SessionLocal() as db:
        row = db.scalar(select(EmailOutbox).where(EmailOutbox.recipient == to))
        got = {h.name: h.value for h in db.scalars(select(EmailOutboxHeader).where(EmailOutboxHeader.outbox_id == row.id))}
    assert got == {"List-Unsubscribe": "<https://x/u>"}
