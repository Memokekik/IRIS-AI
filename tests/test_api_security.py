from fastapi.testclient import TestClient

from iris_ai import api


def test_health_is_public():
    client = TestClient(api.app)
    assert client.get("/health").status_code == 200


def test_application_api_requires_signed_bearer_token(token_headers):
    client = TestClient(api.app)
    denied = client.get("/v1/expertise/modules")
    allowed = client.get("/v1/expertise/modules", headers=token_headers("tester"))
    assert denied.status_code == 401
    assert allowed.status_code == 200


def test_owner_id_cannot_be_spoofed(token_headers):
    client = TestClient(api.app)
    response = client.post("/v1/evaluations", json={
        "owner_id": "victim-account",
        "category": "general",
        "prompt": "test",
        "actual_output": "test",
        "rating": 5,
    }, headers=token_headers("attacker-account"))
    assert response.status_code == 403


def test_openapi_marks_only_auth_bootstrap_routes_public():
    client = TestClient(api.app)
    schema = client.get("/openapi.json").json()
    assert schema["paths"]["/v1/auth/register"]["post"].get("security") == []
    assert schema["paths"]["/v1/auth/login"]["post"].get("security") == []
    assert schema["paths"]["/v1/memories"]["get"]["security"] == [{"BearerAuth": []}]
