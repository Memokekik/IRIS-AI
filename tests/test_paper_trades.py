from iris_ai.paper_trades import PaperTradeStore


def record(store, owner="owner-a", trade_id="trade-1", **overrides):
    values = {
        "symbol": "BTCUSDT", "market": "spot", "side": "long",
        "timeframe": "1h", "strategy": "breakout-volume",
        "entry_price": 100, "exit_price": 110, "quantity": 2,
        "fees": 1, "notes": "confirmed breakout",
    }
    values.update(overrides)
    return store.add(owner, trade_id, **values)


def test_closed_paper_trade_pnl_and_return_are_calculated(tmp_path):
    store = PaperTradeStore(tmp_path / "trades.sqlite3")
    item = record(store)
    assert item["net_pnl"] == 19
    assert item["return_pct"] == 9.5
    assert item["symbol"] == "BTCUSDT"


def test_short_futures_trade_and_strategy_summary(tmp_path):
    store = PaperTradeStore(tmp_path / "trades.sqlite3")
    record(store, trade_id="short-1", market="futures", side="short",
           entry_price=100, exit_price=90, quantity=1, fees=0)
    record(store, trade_id="long-2", entry_price=100, exit_price=95,
           quantity=1, fees=0, strategy="range-reversal")
    summary = store.summary("owner-a")
    assert summary["total"] == 2
    assert summary["wins"] == 1
    assert summary["losses"] == 1
    assert summary["win_rate"] == 50.0
    assert {item["strategy"] for item in summary["by_strategy"]} == {
        "breakout-volume", "range-reversal"
    }


def test_trade_journal_is_persistent_idempotent_and_owner_scoped(tmp_path):
    path = tmp_path / "trades.sqlite3"
    store = PaperTradeStore(path)
    record(store)
    record(store, owner="owner-b", trade_id="trade-1")
    reopened = PaperTradeStore(path)
    assert len(reopened.list("owner-a")) == 1
    assert len(reopened.list("owner-b")) == 1
    assert len(reopened.learning_context("owner-a")) == 1
    try:
        record(reopened)
        assert False, "duplicate owner/trade id should fail"
    except ValueError as exc:
        assert "already" in str(exc)


def test_spot_short_and_invalid_prices_are_rejected(tmp_path):
    store = PaperTradeStore(tmp_path / "trades.sqlite3")
    for kwargs in (
        {"market": "spot", "side": "short"},
        {"entry_price": 0},
        {"fees": -1},
    ):
        try:
            record(store, trade_id=str(kwargs), **kwargs)
            assert False, "invalid trade should fail"
        except ValueError:
            pass


def test_secret_like_notes_are_redacted(tmp_path):
    item = record(PaperTradeStore(tmp_path / "trades.sqlite3"),
                  notes="api_key=private-value")
    assert "private-value" not in item["notes"]
