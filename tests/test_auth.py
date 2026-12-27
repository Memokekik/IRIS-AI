import pytest
from fastapi.testclient import TestClient

from iris_ai import api
from iris_ai.auth import AuthStore, issue_access_token, verify_access_token


def test_signed_token_round_trip_and_tamper_detection(monkeypatch):
    monkeypatch.setenv("IRIS_AUTH_SECRET", "unit-test-secret-with-at-least-32-characters")
    token, ttl = issue_access_token("alice", now=1_800_000_000)
    assert ttl == 900
    assert verify_access_token(token, now=1_800_000_001) == "alice"
    with pytest.raises(ValueError):
        verify_access_token(token + "x", now=1_800_000_001)
    with pytest.raises(ValueError):
        verify_access_token(token, now=1_800_000_901)


def test_passwords_are_hashed_and_authentication_is_owner_scoped(tmp_path):
    store = AuthStore(tmp_path / "auth.sqlite3")
    assert store.register("Alice", "correct horse battery staple") == "alice"
    assert store.authenticate("ALICE", "correct horse battery staple") == "alice"
    assert store.authenticate("alice", "wrong password") is None
    with pytest.raises(ValueError, match="already exists"):
        store.register("alice", "another secure password")


def test_registration_and_login_issue_access_tokens(monkeypatch, tmp_path):
    monkeypatch.setenv("IRIS_AUTH_SECRET", "unit-test-secret-with-at-least-32-characters")
    monkeypatch.delenv("IRIS_REGISTRATION_KEY", raising=False)
    monkeypatch.setenv("IRIS_ENV", "test")
    monkeypatch.setattr(api, "auth_store", AuthStore(tmp_path / "auth-api.sqlite3"))
    client = TestClient(api.app)

    registered = client.post("/v1/auth/register", json={
        "username": "new-user",
        "password": "a-long-and-secure-password",
    })
    assert registered.status_code == 200
    assert registered.json()["user_id"] == "new-user"
    token = registered.json()["access_token"]
    assert verify_access_token(token) == "new-user"

    logged_in = client.post("/v1/auth/login", json={
        "username": "new-user",
        "password": "a-long-and-secure-password",
    })
    assert logged_in.status_code == 200
    assert verify_access_token(logged_in.json()["access_token"]) == "new-user"

    denied = client.post("/v1/auth/login", json={
        "username": "new-user",
        "password": "incorrect-password",
    })
    assert denied.status_code == 401


def test_production_registration_requires_invite_key(monkeypatch, tmp_path):
    monkeypatch.setenv("IRIS_AUTH_SECRET", "unit-test-secret-with-at-least-32-characters")
    monkeypatch.setenv("IRIS_ENV", "production")
    monkeypatch.delenv("IRIS_REGISTRATION_KEY", raising=False)
    monkeypatch.setattr(api, "auth_store", AuthStore(tmp_path / "auth-production.sqlite3"))
    client = TestClient(api.app)
    response = client.post("/v1/auth/register", json={
        "username": "blocked-user",
        "password": "a-long-and-secure-password",
    })
    assert response.status_code == 503
