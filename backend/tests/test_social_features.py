import base64
from uuid import uuid4
import pytest
from fastapi.testclient import TestClient
from app.core import ratelimit
from app.main import app

PNG = base64.b64encode(base64.b64decode("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNkYPhfDwAChwGA60e6kgAAAABJRU5ErkJggg==")).decode()
V1 = "/api/v1"


@pytest.fixture()
def client():
    with TestClient(app) as c:
        ratelimit._hits.clear()
        yield c


def make_user(client, name="Member"):
    email = f"{name.lower()}-{uuid4().hex}@example.com"
    r = client.post(f"{V1}/auth/register", json={"email": email, "password": "StrongPass123!", "display_name": name})
    assert r.status_code == 201, r.text
    h = {"Authorization": f"Bearer {r.json()['access_token']}"}
    uid = client.get(f"{V1}/auth/me", headers=h).json()["id"]
    pid = client.get(f"{V1}/profiles/me", headers=h).json()["id"]
    return {"id": uid, "pid": pid, "h": h, "email": email, "name": name}


def set_profile(client, u, **kw):
    body = {"display_name": u["name"], "headline": "", "industry": "", "role": "", "location": "", "skills": [], "interests": [], "collaboration_goals": [], "about": ""} | kw
    assert client.put(f"{V1}/profiles/me", headers=u["h"], json=body).status_code == 200


def connect(client, a, b):
    req = client.post(f"{V1}/connections/", headers=a["h"], json={"receiver_id": b["id"]}).json()
    assert client.patch(f"{V1}/connections/{req['id']}", headers=b["h"], json={"status": "accepted"}).status_code == 200


def test_avatar_upload_validation_and_serving(client):
    a, b = make_user(client, "Ava"), make_user(client, "Ben")
    assert client.get(f"{V1}/profiles/{a['pid']}/avatar").status_code == 404
    ok = client.put(f"{V1}/profiles/me/avatar", headers=a["h"], json={"data_url": "data:image/png;base64," + PNG})
    assert ok.status_code == 200
    r = client.get(f"{V1}/profiles/{a['pid']}/avatar")
    assert r.status_code == 200 and r.headers["content-type"] == "image/png" and r.headers["x-content-type-options"] == "nosniff"
    # a text file labelled as an image is refused, because the bytes are checked, not the label
    fake = base64.b64encode(b"<script>alert(1)</script>").decode()
    assert client.put(f"{V1}/profiles/me/avatar", headers=a["h"], json={"data_url": "data:image/png;base64," + fake}).status_code == 422
    assert client.put(f"{V1}/profiles/me/avatar", headers=a["h"], json={"data_url": "data:image/svg+xml;base64," + PNG}).status_code == 422
    big = base64.b64encode(b"\x89PNG\r\n\x1a\n" + b"0" * 160_000).decode()
    assert client.put(f"{V1}/profiles/me/avatar", headers=a["h"], json={"data_url": "data:image/png;base64," + big}).status_code == 413
    # members-only profiles do not serve their photo to logged-out visitors
    client.put(f"{V1}/account/settings", headers=a["h"], json={"profile_visibility": "members"})
    assert client.get(f"{V1}/profiles/{a['pid']}/avatar").status_code == 404
    assert client.get(f"{V1}/profiles/{a['pid']}/avatar", headers=b["h"]).status_code == 200
    assert client.delete(f"{V1}/profiles/me/avatar", headers=a["h"]).status_code == 200
    assert client.get(f"{V1}/profiles/{a['pid']}/avatar", headers=b["h"]).status_code == 404


def test_endorsements(client):
    a, b = make_user(client, "Cleo"), make_user(client, "Dev")
    set_profile(client, a, skills=["Python", "Design"])
    skill = {"skill": "python"}
    assert client.post(f"{V1}/profiles/{a['pid']}/endorsements", headers=b["h"], json=skill).status_code == 403  # not connected yet
    connect(client, a, b)
    assert client.post(f"{V1}/profiles/{a['pid']}/endorsements", headers=a["h"], json=skill).status_code == 400
    assert client.post(f"{V1}/profiles/{a['pid']}/endorsements", headers=b["h"], json={"skill": "Juggling"}).status_code == 422
    r = client.post(f"{V1}/profiles/{a['pid']}/endorsements", headers=b["h"], json=skill).json()
    assert r == {"skill": "Python", "endorsed_by_me": True, "count": 1}
    listing = client.get(f"{V1}/profiles/{a['pid']}/endorsements", headers=b["h"]).json()
    assert listing[0]["skill"] == "Python" and listing[0]["endorsed_by_me"] and listing[0]["endorsers"] == ["Dev"]
    assert any("endorsed you for Python" in n["message"] for n in client.get(f"{V1}/notifications", headers=a["h"]).json())
    assert client.post(f"{V1}/profiles/{a['pid']}/endorsements", headers=b["h"], json=skill).json()["count"] == 0


def test_recommendations_need_approval(client):
    a, b = make_user(client, "Esme"), make_user(client, "Finn")
    text = {"relationship": "Worked together on a project", "body": "Esme brought clear thinking and calm to a messy project."}
    assert client.post(f"{V1}/profiles/{a['pid']}/recommendations", headers=b["h"], json=text).status_code == 403
    connect(client, a, b)
    assert client.post(f"{V1}/profiles/{a['pid']}/recommendations", headers=b["h"], json={"body": "short"}).status_code == 422
    rec = client.post(f"{V1}/profiles/{a['pid']}/recommendations", headers=b["h"], json=text).json()
    assert rec["status"] == "pending"
    assert client.get(f"{V1}/profiles/{a['pid']}/recommendations").json() == []                      # public cannot see it
    assert len(client.get(f"{V1}/profiles/{a['pid']}/recommendations", headers=a["h"]).json()) == 1  # the owner can
    assert client.patch(f"{V1}/recommendations/{rec['id']}", headers=b["h"], json={"status": "approved"}).status_code == 404  # the author cannot self-approve
    assert client.patch(f"{V1}/recommendations/{rec['id']}", headers=a["h"], json={"status": "approved"}).status_code == 200
    public = client.get(f"{V1}/profiles/{a['pid']}/recommendations").json()
    assert public[0]["author"]["display_name"] == "Finn"
    # editing it sends it back for review
    client.post(f"{V1}/profiles/{a['pid']}/recommendations", headers=b["h"], json=text)
    assert client.get(f"{V1}/profiles/{a['pid']}/recommendations").json() == []


def test_profile_views_and_private_mode(client):
    a, b, c = make_user(client, "Gus"), make_user(client, "Hana"), make_user(client, "Ivo")
    for _ in range(2):
        client.post(f"{V1}/profiles/{a['pid']}/view", headers=b["h"])
    client.post(f"{V1}/profiles/{a['pid']}/view", headers=a["h"])  # your own visits do not count
    views = client.get(f"{V1}/profiles/me/views", headers=a["h"]).json()
    assert views["total_30d"] == 1 and views["recent"][0]["display_name"] == "Hana"
    client.put(f"{V1}/account/settings", headers=c["h"], json={"private_mode": True})
    client.post(f"{V1}/profiles/{a['pid']}/view", headers=c["h"])
    assert client.get(f"{V1}/profiles/me/views", headers=a["h"]).json()["total_30d"] == 1  # private browsing leaves no trace
    client.put(f"{V1}/account/settings", headers=a["h"], json={"private_mode": True})
    hidden = client.get(f"{V1}/profiles/me/views", headers=a["h"]).json()
    assert hidden["private_mode"] is True and hidden["recent"] == []


def test_mutual_connections_and_suggestions(client):
    a, b, c = make_user(client, "Jade"), make_user(client, "Kit"), make_user(client, "Lou")
    set_profile(client, c, headline="Illustrator", about="I draw")
    connect(client, a, b)
    connect(client, b, c)
    net = client.get(f"{V1}/profiles/{c['pid']}/network", headers=a["h"]).json()
    assert net["connections"] == 1 and net["mutual"] == 1 and net["mutual_people"] == ["Kit"]
    sug = client.get(f"{V1}/network/suggestions", headers=a["h"]).json()
    lou = next(s for s in sug if s["user_id"] == c["id"])
    assert lou["mutual"] == 1 and lou["reason"] == "1 mutual connection"
    assert all(s["user_id"] not in (a["id"], b["id"]) for s in sug)  # never yourself or people you already know


def test_privacy_visibility_and_open_to(client):
    a, b = make_user(client, "Mae"), make_user(client, "Nico")
    set_profile(client, a, headline="Cellist", about="Music and code")
    assert client.get(f"{V1}/profiles/{a['pid']}").status_code == 200
    s = client.put(f"{V1}/account/settings", headers=a["h"], json={"profile_visibility": "members", "open_to": ["Mentoring", "Collaborations"], "open_note": "Evenings only"}).json()
    assert s["profile_visibility"] == "members"
    assert client.get(f"{V1}/profiles/{a['pid']}").status_code == 404
    assert client.get(f"{V1}/profiles/{a['pid']}/showcase").status_code == 404
    assert all(p["id"] != a["pid"] for p in client.get(f"{V1}/profiles/").json())
    assert client.get(f"{V1}/profiles/{a['pid']}", headers=b["h"]).status_code == 200
    assert all(p["id"] != a["pid"] for p in client.get(f"{V1}/search?q=Cellist").json()["people"])
    assert any(p["profile_id"] == a["pid"] for p in client.get(f"{V1}/search?q=Cellist", headers=b["h"]).json()["people"])
    extras = client.get(f"{V1}/profiles/{a['pid']}/extras", headers=b["h"]).json()
    assert extras["open_to"] == ["Mentoring", "Collaborations"] and extras["open_note"] == "Evenings only"
    assert client.put(f"{V1}/account/settings", headers=a["h"], json={"open_to": ["Hiring spree"]}).status_code == 422
    assert client.put(f"{V1}/account/settings", headers=a["h"], json={"profile_visibility": "secret"}).status_code == 422


def test_change_password(client):
    a = make_user(client, "Oli")
    assert client.post(f"{V1}/account/password", headers=a["h"], json={"current_password": "nope", "new_password": "BrandNewPass1!"}).status_code == 403
    assert client.post(f"{V1}/account/password", headers=a["h"], json={"current_password": "StrongPass123!", "new_password": "short"}).status_code == 422
    assert client.post(f"{V1}/account/password", headers=a["h"], json={"current_password": "StrongPass123!", "new_password": "BrandNewPass1!"}).status_code == 200
    assert client.post(f"{V1}/auth/login", json={"email": a["email"], "password": "BrandNewPass1!"}).status_code == 200
    assert client.post(f"{V1}/auth/login", json={"email": a["email"], "password": "StrongPass123!"}).status_code == 401


def test_export_and_delete_account(client):
    a, b = make_user(client, "Pru"), make_user(client, "Quill")
    marker = f"A post I will erase {uuid4().hex}"  # unique, so leftovers from earlier runs cannot interfere
    client.post(f"{V1}/posts", headers=a["h"], json={"body": marker, "topic": ""})
    client.post(f"{V1}/messages/{b['id']}", headers=a["h"], json={"body": "hello Quill"})
    connect(client, a, b)
    exported = client.get(f"{V1}/account/export", headers=a["h"])
    assert "attachment" in exported.headers["content-disposition"]
    data = exported.json()
    assert data["account"]["email"] == a["email"] and data["posts"][0]["body"] == marker
    assert "password" not in exported.text.lower()
    assert client.post(f"{V1}/account/delete", headers=a["h"], json={"password": "StrongPass123!", "confirm": "nope"}).status_code == 422
    assert client.post(f"{V1}/account/delete", headers=a["h"], json={"password": "wrong", "confirm": "DELETE"}).status_code == 403
    assert client.post(f"{V1}/account/delete", headers=a["h"], json={"password": "StrongPass123!", "confirm": "DELETE"}).status_code == 200
    assert client.post(f"{V1}/auth/login", json={"email": a["email"], "password": "StrongPass123!"}).status_code == 401
    assert client.get(f"{V1}/auth/me", headers=a["h"]).status_code == 401
    assert client.get(f"{V1}/profiles/{a['pid']}").status_code == 404
    assert all(p["body"] != marker for p in client.get(f"{V1}/posts").json())
    assert client.get(f"{V1}/messages/{a['id']}", headers=b["h"]).status_code == 404
    assert client.get(f"{V1}/connections/", headers=b["h"]).json() == []


def test_inbox_conversations_and_unread(client):
    a, b, c = make_user(client, "Rhea"), make_user(client, "Sam"), make_user(client, "Tia")
    client.post(f"{V1}/messages/{b['id']}", headers=a["h"], json={"body": "first"})
    client.post(f"{V1}/messages/{b['id']}", headers=a["h"], json={"body": "second"})
    client.post(f"{V1}/messages/{b['id']}", headers=c["h"], json={"body": "from Tia"})
    client.post(f"{V1}/connections/", headers=c["h"], json={"receiver_id": b["id"]})
    unread = client.get(f"{V1}/inbox/unread", headers=b["h"]).json()
    assert unread["messages"] == 3 and unread["requests"] == 1 and unread["notifications"] >= 3
    convos = client.get(f"{V1}/inbox/conversations", headers=b["h"]).json()
    assert {x["display_name"]: x["unread"] for x in convos} == {"Rhea": 2, "Tia": 1}
    assert convos[0]["display_name"] == "Tia" and convos[0]["last_message"] == "from Tia"  # newest first
    client.get(f"{V1}/messages/{a['id']}", headers=b["h"])  # opening a thread marks it read
    assert client.get(f"{V1}/inbox/unread", headers=b["h"]).json()["messages"] == 1
    client.post(f"{V1}/safety/block/{c['id']}", headers=b["h"])
    assert [x["display_name"] for x in client.get(f"{V1}/inbox/conversations", headers=b["h"]).json()] == ["Rhea"]
    assert client.post(f"{V1}/notifications/read-all", headers=b["h"]).status_code == 200
    assert client.get(f"{V1}/inbox/unread", headers=b["h"]).json()["notifications"] == 0


def test_saved_and_applied_opportunities(client):
    a, b = make_user(client, "Uri"), make_user(client, "Val")
    opp = client.post(f"{V1}/opportunities", headers=a["h"], json={"title": "Design fellowship", "apply_url": "https://example.com/apply", "organizer": "Example Org"}).json()
    oid = opp["id"]
    assert client.post(f"{V1}/opportunities/{oid}/save", headers=b["h"]).json()["saved"] is True
    assert client.post(f"{V1}/opportunities/{oid}/applied", headers=b["h"]).json()["applied"] is True
    mine = client.get(f"{V1}/opportunities/mine", headers=b["h"]).json()
    assert mine[0]["saved"] and mine[0]["applied"]
    listed = next(o for o in client.get(f"{V1}/opportunities", headers=b["h"]).json() if o["id"] == oid)
    assert listed["saved"] and listed["applied"]
    anon = next(o for o in client.get(f"{V1}/opportunities").json() if o["id"] == oid)
    assert anon["saved"] is False
    client.post(f"{V1}/opportunities/{oid}/save", headers=b["h"])
    client.post(f"{V1}/opportunities/{oid}/applied", headers=b["h"])
    assert client.get(f"{V1}/opportunities/mine", headers=b["h"]).json() == []
    assert client.delete(f"{V1}/opportunities/{oid}", headers=b["h"]).status_code == 404
    assert client.delete(f"{V1}/opportunities/{oid}", headers=a["h"]).status_code == 200


def test_post_edit_delete_hashtags_and_comment_moderation(client):
    a, b = make_user(client, "Wren"), make_user(client, "Xan")
    post = client.post(f"{V1}/posts", headers=a["h"], json={"body": "Cross-field ideas #Healthcare #design", "topic": ""}).json()
    pid = post["id"]
    listed = next(p for p in client.get(f"{V1}/posts").json() if p["id"] == pid)
    assert listed["tags"] == ["healthcare", "design"]
    assert pid in [p["id"] for p in client.get(f"{V1}/posts?tag=healthcare").json()]
    assert pid not in [p["id"] for p in client.get(f"{V1}/posts?tag=finance").json()]
    assert client.get(f"{V1}/posts?tag=%25").status_code == 200  # wildcard characters are stripped
    assert client.patch(f"{V1}/posts/{pid}", headers=b["h"], json={"body": "hijack"}).status_code == 404
    assert client.patch(f"{V1}/posts/{pid}", headers=a["h"], json={"body": "Edited #design"}).json()["body"] == "Edited #design"
    com = client.post(f"{V1}/posts/{pid}/comments", headers=b["h"], json={"body": "nice one"}).json()
    other = make_user(client, "Yara")
    assert client.delete(f"{V1}/posts/comments/{com['id']}", headers=other["h"]).status_code == 404
    assert client.delete(f"{V1}/posts/comments/{com['id']}", headers=a["h"]).status_code == 200  # the post's author can remove it
    assert client.delete(f"{V1}/posts/{pid}", headers=b["h"]).status_code == 404
    assert client.delete(f"{V1}/posts/{pid}", headers=a["h"]).status_code == 200
    assert pid not in [p["id"] for p in client.get(f"{V1}/posts").json()]


def test_global_search(client):
    a = make_user(client, "Zed")
    set_profile(client, a, headline="Marine biologist", skills=["Coral surveys"])
    client.post(f"{V1}/posts", headers=a["h"], json={"body": "Coral restoration needs data people", "topic": ""})
    client.post(f"{V1}/groups", headers=a["h"], json={"name": "Coral and code", "description": "Ocean meets software"})
    client.post(f"{V1}/projects", headers=a["h"], json={"title": "Coral dashboard", "description": "d", "skills_needed": []})
    client.post(f"{V1}/opportunities", headers=a["h"], json={"title": "Coral research grant", "apply_url": "https://example.com/g"})
    r = client.get(f"{V1}/search?q=coral").json()
    assert r["people"] and r["posts"] and r["groups"] and r["projects"] and r["opportunities"]
    assert client.get(f"{V1}/search?q=%25%25").json()["people"] == []  # '%' is matched literally, not as a wildcard
    assert client.get(f"{V1}/search?q=x").status_code == 422
