from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_root_and_headers():
    response = client.get("/")
    assert response.status_code == 200
    assert response.json()["service"] == "finshield-ledger"
    assert response.headers["x-content-type-options"] == "nosniff"
    assert response.headers["cross-origin-resource-policy"] == "same-origin"


def test_health_endpoint():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_summary_endpoint():
    response = client.get("/api/v1/summary")
    assert response.status_code == 200
    data = response.json()
    assert "net_balance" in data
    assert "transaction_count" in data
    assert response.headers["cache-control"] == "no-store"
