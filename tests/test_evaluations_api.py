from fastapi.testclient import TestClient

from iris_ai import api


def test_evaluation_endpoints_register():
    paths = {route.path for route in api.app.routes}
    assert "/v1/evaluations" in paths
    assert "/v1/evaluations/summary" in paths


def test_evaluation_api_records_feedback_and_summary(monkeypatch, token_headers):
    class FakeStore:
        def add(self, owner_id, category, prompt, actual_output, rating,
                expected_output="", feedback=""):
            return {
                "id": 1, "owner_id": owner_id, "category": category,
                "prompt": prompt, "expected_output": expected_output,
                "actual_output": actual_output, "rating": rating,
                "feedback": feedback, "created_at": "2026-12-27T00:00:00+00:00",
            }

        def list(self, owner_id, limit=50):
            return []

        def summary(self, owner_id):
            return {"owner_id": owner_id, "total": 0, "average_rating": None,
                    "positive_count": 0, "negative_count": 0, "positive_percent": None}

    monkeypatch.setattr(api, "evaluations", FakeStore())
    client = TestClient(api.app)
    response = client.post("/v1/evaluations", json={
        "owner_id": "tester", "category": "general", "prompt": "question",
        "actual_output": "answer", "rating": 5, "feedback": "helpful",
    }, headers=token_headers("tester"))
    assert response.status_code == 200
    assert response.json()["rating"] == 5
    summary = client.get("/v1/evaluations/summary?owner_id=tester", headers=token_headers("tester"))
    assert summary.status_code == 200
    assert summary.json()["total"] == 0


def test_evaluation_api_rejects_invalid_rating(token_headers):
    client = TestClient(api.app)
    response = client.post("/v1/evaluations", json={
        "owner_id": "tester", "category": "general", "prompt": "question",
        "actual_output": "answer", "rating": 8,
    }, headers=token_headers("tester"))
    assert response.status_code == 422
