import pytest
from fastapi.testclient import TestClient
from app.core.config import settings
from app.main import app

V1 = "/api/v1"

@pytest.fixture(scope="module")
def client():
    with TestClient(app) as c:
        yield c

def test_stats_are_real_counts(client):
    d = client.get(f"{V1}/public/stats").json()
    assert set(d) >= {"members", "profiles", "industries", "posts", "opportunities", "gigs"} and all(isinstance(v, int) and v >= 0 for v in d.values())

def test_investor_enquiry_and_admin_read(client):
    assert client.post(f"{V1}/public/investor-interest", json={"name": "A", "email": "nope"}).status_code == 422
    assert client.post(f"{V1}/public/investor-interest", json={"name": "Ira Investor", "email": "Ira@Fund.example", "organisation": "Fund", "message": "Keen to talk."}).status_code == 201
    settings.admin_secret = ""
    assert client.get(f"{V1}/public/investor-interest", headers={"X-Admin-Secret": ""}).status_code == 403
    settings.admin_secret = "adm"
    assert client.get(f"{V1}/public/investor-interest", headers={"X-Admin-Secret": "bad"}).status_code == 403
    rows = client.get(f"{V1}/public/investor-interest", headers={"X-Admin-Secret": "adm"}).json()
    settings.admin_secret = ""
    assert rows[0]["email"] == "ira@fund.example"
