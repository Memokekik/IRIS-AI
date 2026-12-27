from fastapi.testclient import TestClient

from iris_ai import api


def test_health_is_public():
    client = TestClient(api.app)
    response = client.get("/health")
    assert response.status_code == 200


def test_configured_api_token_is_required(monkeypatch):
    monkeypatch.setenv("IRIS_API_TOKEN", "test-secret-token")
    monkeypatch.delenv("IRIS_ENV", raising=False)
    client = TestClient(api.app)

    denied = client.get("/v1/expertise/modules")
    allowed = client.get(
        "/v1/expertise/modules",
        headers={"Authorization": "Bearer test-secret-token"},
    )

    assert denied.status_code == 401
    assert allowed.status_code == 200


def test_production_without_api_token_fails_closed(monkeypatch):
    monkeypatch.delenv("IRIS_API_TOKEN", raising=False)
    monkeypatch.setenv("IRIS_ENV", "production")
    client = TestClient(api.app)

    response = client.get("/v1/expertise/modules")
    assert response.status_code == 503
