from fastapi.testclient import TestClient

from iris_ai import api


def test_agents_endpoint_is_registered():
    paths = {route.path for route in api.app.routes}
    assert "/v1/agents/run" in paths


def test_agents_endpoint_returns_bounded_analysis(monkeypatch, token_headers):
    async def fake_run(owner_id, request):
        return {
            "owner_id": owner_id,
            "status": "analysis_only",
            "agents": [{"role": "reviewer", "content": "reviewed"}],
            "summary": "reviewed",
            "executed_actions": [],
        }

    monkeypatch.setattr(api.agents, "run", fake_run)
    client = TestClient(api.app)
    response = client.post(
        "/v1/agents/run",
        json={"owner_id": "test-owner", "request": "Analyze this safely"},
        headers=token_headers("test-owner"),
    )
    assert response.status_code == 200
    assert response.json()["status"] == "analysis_only"
    assert response.json()["executed_actions"] == []
