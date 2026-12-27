from iris_ai.evaluations import EvaluationStore
from iris_ai.memory import redact_secrets


def test_evaluations_are_persistent_and_owner_scoped(tmp_path):
    path = tmp_path / "iris.sqlite3"
    store = EvaluationStore(path)
    store.add("owner-a", "general", "question", "answer", 5, feedback="clear")
    store.add("owner-a", "general", "question 2", "answer 2", 2)
    store.add("owner-b", "general", "other", "other answer", 4)

    reopened = EvaluationStore(path)
    assert len(reopened.list("owner-a")) == 2
    assert len(reopened.list("owner-b")) == 1
    summary = reopened.summary("owner-a")
    assert summary == {
        "owner_id": "owner-a", "total": 2, "average_rating": 3.5,
        "positive_count": 1, "negative_count": 1, "positive_percent": 50.0,
    }


def test_evaluation_validation_and_secret_redaction(tmp_path):
    store = EvaluationStore(tmp_path / "iris.sqlite3")
    try:
        store.add("owner", "general", "q", "a", 6)
        assert False, "invalid rating should fail"
    except ValueError:
        pass
    item = store.add("owner", "general", "api_key=top-secret", "answer", 5)
    assert "top-secret" not in item["prompt"]


def test_empty_evaluation_summary(tmp_path):
    summary = EvaluationStore(tmp_path / "iris.sqlite3").summary("owner")
    assert summary["total"] == 0
    assert summary["average_rating"] is None
    assert summary["positive_percent"] is None


def test_learning_context_is_explicit_bounded_and_owner_scoped(tmp_path):
    store = EvaluationStore(tmp_path / "iris.sqlite3")
    store.add("owner-a", "general", "prompt-a", "actual-a", 2,
              expected_output="expected-a", feedback="make it concise")
    store.add("owner-a", "general", "prompt-b", "actual-b", 5)
    store.add("owner-b", "general", "private prompt", "private answer", 5,
              feedback="other owner")
    context = store.learning_context("owner-a", limit=5)
    assert len(context) == 1
    assert context[0]["prompt"] == "prompt-a"
    assert context[0]["feedback"] == "make it concise"
    assert "private prompt" not in str(context)
