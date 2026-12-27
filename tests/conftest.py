import pytest

from iris_ai.auth import issue_access_token


@pytest.fixture(autouse=True)
def configure_test_auth_secret(monkeypatch):
    monkeypatch.setenv("IRIS_AUTH_SECRET", "test-only-signing-secret-at-least-32-bytes")
    monkeypatch.setenv("IRIS_ENV", "test")


@pytest.fixture
def token_headers():
    def build(owner_id="tester"):
        token, _ = issue_access_token(owner_id)
        return {"Authorization": f"Bearer {token}"}
    return build
