from fastapi.testclient import TestClient

from backend.app.main import app


client = TestClient(app)


def test_root_endpoint():

    response = client.get("/")

    assert response.status_code == 200

    data = response.json()

    assert data["success"] is True
    assert data["application"] == "DataSphere AI"


def test_health_endpoint():

    response = client.get("/api/v1/health")

    assert response.status_code == 200

    data = response.json()

    assert data["status"] == "healthy"
    assert data["application"] == "DataSphere AI"


def test_readiness_endpoint():

    response = client.get("/api/v1/health/ready")

    assert response.status_code == 200

    data = response.json()

    assert data["success"] is True