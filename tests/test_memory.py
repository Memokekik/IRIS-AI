from iris_ai.memory import MemoryStore, redact_secrets


def test_messages_survive_store_recreation(tmp_path):
    path = tmp_path / "iris.sqlite3"
    first = MemoryStore(path)
    first.save_message("chat-1", "user", "Merhaba")
    first.save_message("chat-1", "assistant", "Selam")

    second = MemoryStore(path)
    assert second.recent_messages("chat-1") == [
        {"role": "user", "content": "Merhaba"},
        {"role": "assistant", "content": "Selam"},
    ]


def test_explicit_memories_are_scoped_and_deletable(tmp_path):
    store = MemoryStore(tmp_path / "iris.sqlite3")
    saved = store.add_memory("user-a", "Yanıtları kısa tut")
    store.add_memory("user-b", "Farklı kullanıcı")

    assert [item["content"] for item in store.list_memories("user-a")] == ["Yanıtları kısa tut"]
    assert store.delete_memory("user-a", saved["id"])
    assert store.list_memories("user-a") == []
    assert len(store.list_memories("user-b")) == 1


def test_conversation_history_is_scoped_by_owner(tmp_path):
    store = MemoryStore(tmp_path / "iris.sqlite3")
    store.save_message("chat-1", "user", "A", owner_id="user-a")
    store.save_message("chat-1", "user", "B", owner_id="user-b")

    assert store.recent_messages("chat-1", owner_id="user-a") == [
        {"role": "user", "content": "A"}
    ]
    assert store.recent_messages("chat-1", owner_id="user-b") == [
        {"role": "user", "content": "B"}
    ]


def test_common_api_secrets_are_redacted():
    assert "top-secret" not in redact_secrets("api_key=top-secret")
    assert "sk-abcdefghijklmnopqrstuvwxyz" not in redact_secrets(
        "sk-abcdefghijklmnopqrstuvwxyz"
    )
