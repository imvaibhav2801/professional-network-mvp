import uuid
import pytest
from fastapi.testclient import TestClient
from app.core.config import settings
from app.main import app
from app.services import push

V1 = "/api/v1"
sent: list = []


@pytest.fixture(scope="module")
def client():
    sent.clear()
    old = (settings.vapid_public_key, settings.vapid_private_key, push._send, push.ASYNC)
    settings.vapid_public_key, settings.vapid_private_key, push.ASYNC = "PUB", "PRIV", False
    push._send = lambda sub, payload: (sent.append((sub["endpoint"], payload)), 404 if "gone" in sub["endpoint"] else 201)[1]
    with TestClient(app) as c:
        yield c
    settings.vapid_public_key, settings.vapid_private_key, push._send, push.ASYNC = old


def make(client, name):
    r = client.post(f"{V1}/auth/register", json={"display_name": name, "email": f"p{uuid.uuid4().hex[:8]}@example.com", "password": "password123"})
    return {"Authorization": "Bearer " + r.json()["access_token"]}


SUB = lambda n: {"endpoint": f"https://push.example/{n}", "keys": {"p256dh": "p" * 20, "auth": "a" * 10}}


def test_push_flow(client):
    a, b = make(client, "Alice"), make(client, "Bob")
    assert client.get(f"{V1}/push/key").json() == {"enabled": True, "public_key": "PUB"}
    assert client.post(f"{V1}/push/subscribe", json=SUB("alice1")).status_code == 401
    assert client.post(f"{V1}/push/subscribe", headers=a, json={"endpoint": "http://insecure", "keys": SUB(1)["keys"]}).status_code == 422
    assert client.post(f"{V1}/push/subscribe", headers=a, json=SUB("alice1")).status_code == 201
    assert client.post(f"{V1}/push/subscribe", headers=a, json=SUB("alice1")).status_code == 201  # idempotent
    assert client.post(f"{V1}/push/subscribe", headers=a, json=SUB("gone-alice2")).status_code == 201
    sent.clear()
    client.post(f"{V1}/connections/", headers=b, json={"receiver_id": client.get(f"{V1}/auth/me", headers=a).json()["id"], "message": "Hi Alice, let's connect."})
    assert any("alice1" in e for e, _ in sent), sent  # a connection request notifies Alice's device
    assert not any("bob" in e for e, _ in sent)
    # direct messages push to the receiver with the sender's name
    sent.clear()
    aid = client.get(f"{V1}/auth/me", headers=a).json()["id"]
    r = client.post(f"{V1}/messages/{aid}", headers=b, json={"body": "Are you free tomorrow?"})
    assert r.status_code == 201, r.text
    assert sum("Bob sent you a message" in p for _, p in sent) >= 1 and all("You received a new message" not in p for _, p in sent), sent
    # a 404/410 from the push service drops that device
    assert client.post(f"{V1}/push/test", headers=a).json()["devices"] in (1, 2)
    sent.clear()
    client.post(f"{V1}/push/test", headers=a)
    assert client.post(f"{V1}/push/test", headers=a).json()["devices"] == 1
    assert client.post(f"{V1}/push/unsubscribe", headers=a, json={"endpoint": SUB("alice1")["endpoint"]}).status_code == 200
    assert client.post(f"{V1}/push/test", headers=a).status_code == 409


def test_push_off_without_keys(client):
    keys = settings.vapid_public_key, settings.vapid_private_key
    settings.vapid_public_key = settings.vapid_private_key = ""
    try:
        assert client.get(f"{V1}/push/key").json() == {"enabled": False, "public_key": ""}
        assert client.post(f"{V1}/push/subscribe", headers=make(client, "Cy"), json=SUB("x")).status_code == 503
    finally:
        settings.vapid_public_key, settings.vapid_private_key = keys
