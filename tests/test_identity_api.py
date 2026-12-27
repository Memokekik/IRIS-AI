from fastapi.testclient import TestClient

from iris_ai import api


def test_identity_endpoint_exposes_iris_signature():
    client = TestClient(api.app)
    response = client.get("/v1/identity")
    assert response.status_code == 200
    payload = response.json()
    assert payload["name"] == "IRIS"
    assert "Doğrula" in payload["signature"]
