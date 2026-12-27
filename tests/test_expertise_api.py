from fastapi.testclient import TestClient

from iris_ai.api import app


client = TestClient(app)


def test_expertise_catalog_endpoint(token_headers):
    response = client.get("/v1/expertise/modules", headers=token_headers())
    assert response.status_code == 200
    assert {item["module_id"] for item in response.json()} == {
        "crypto_analysis", "research", "emergency_reference"
    }


def test_expertise_route_endpoint(token_headers):
    response = client.post(
        "/v1/expertise/route",
        json={"question": "Bitcoin destek direnç formasyon analizi"},
        headers=token_headers(),
    )
    assert response.status_code == 200
    assert response.json()["module_id"] == "crypto_analysis"


def test_expertise_ask_uses_selected_module_prompt(token_headers):
    response = client.post(
        "/v1/expertise/ask",
        json={"question": "Bitcoin grafiği ve hacim analizi"},
        headers=token_headers(),
    )
    assert response.status_code == 200
    payload = response.json()
    assert payload["module_id"] == "crypto_analysis"
    assert payload["reply"]
    assert payload["provider"]
