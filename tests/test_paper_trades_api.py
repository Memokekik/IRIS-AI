from fastapi.testclient import TestClient

from iris_ai import api


def test_paper_trade_learning_routes_are_registered():
    paths = {route.path for route in api.app.routes}
    assert "/v1/learning/paper-trades" in paths
    assert "/v1/learning/paper-trades/summary" in paths


def test_paper_trade_learning_api_is_authenticated_owner_scoped(monkeypatch, token_headers):
    from iris_ai.paper_trades import PaperTradeStore
    import tempfile
    from pathlib import Path

    store = PaperTradeStore(Path(tempfile.mkdtemp()) / "paper.sqlite3")
    monkeypatch.setattr(api, "paper_trades", store)
    client = TestClient(api.app)
    payload = {
        "owner_id": "alice", "trade_id": "demo-001", "symbol": "BTCUSDT",
        "market": "spot", "side": "long", "timeframe": "1h",
        "strategy": "breakout-volume", "entry_price": 100,
        "exit_price": 110, "quantity": 1, "fees": 0.5,
    }
    denied = client.post("/v1/learning/paper-trades", json=payload)
    assert denied.status_code == 401
    spoofed = client.post("/v1/learning/paper-trades", json=payload,
                          headers=token_headers("mallory"))
    assert spoofed.status_code == 403
    created = client.post("/v1/learning/paper-trades", json=payload,
                          headers=token_headers("alice"))
    assert created.status_code == 200
    assert created.json()["net_pnl"] == 9.5
    summary = client.get("/v1/learning/paper-trades/summary?owner_id=alice",
                         headers=token_headers("alice"))
    assert summary.status_code == 200
    assert summary.json()["total"] == 1
