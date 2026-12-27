from fastapi.testclient import TestClient

from iris_ai import api


def test_voice_routes_registered():
    paths = {route.path for route in api.app.routes}
    assert "/v1/voice/wake" in paths
    assert "/v1/voice/command" in paths


def test_wake_endpoint(token_headers):
    client = TestClient(api.app)
    response = client.post("/v1/voice/wake", json={"transcript": "IRIS, merhaba"}, headers=token_headers())
    assert response.status_code == 200
    assert response.json()["detected"] is True
    assert response.json()["command"] == "merhaba"
    assert response.json()["audio_recorded"] is False


def test_voice_command_calls_core(monkeypatch, token_headers):
    class FakeResponse:
        reply = "Merhaba, nasıl yardımcı olayım?"
        conversation_id = "conversation-1"
        provider = "mock"

    async def fake_chat(request):
        assert request.message == "Bana yardımcı ol"
        return FakeResponse()

    monkeypatch.setattr(api.core, "chat", fake_chat)
    client = TestClient(api.app)
    response = client.post("/v1/voice/command", json={
        "transcript": "IRIS, Bana yardımcı ol",
        "conversation_id": "conversation-1",
    }, headers=token_headers())
    assert response.status_code == 200
    assert response.json()["reply"] == "Merhaba, nasıl yardımcı olayım?"
    assert response.json()["audio_recorded_by_server"] is False


def test_voice_command_rejects_empty_after_wake(token_headers):
    client = TestClient(api.app)
    response = client.post("/v1/voice/command", json={"transcript": "IRIS"}, headers=token_headers())
    assert response.status_code == 422
