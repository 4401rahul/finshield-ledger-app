from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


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
