from iris_ai.knowledge import KnowledgeStore, chunk_text


def test_chunking_covers_text_and_respects_limits():
    source = "kelime " * 400
    chunks = chunk_text(source, chunk_size=100, overlap=20)
    assert len(chunks) > 1
    assert all(0 < len(chunk) <= 100 for chunk in chunks)
    assert "kelime" in "".join(chunks)


def test_documents_persist_and_search_is_owner_scoped(tmp_path):
    path = tmp_path / "knowledge.sqlite3"
    store = KnowledgeStore(path)
    created = store.add_document("user-a", "IRIS rehberi", "Binance spot analizinde hacim ve formasyon takibi önemlidir.")
    store.add_document("user-b", "Gizli belge", "Binance spot farklı kullanıcı verisi.")
    recreated = KnowledgeStore(path)

    results = recreated.search("user-a", "Binance hacim")
    assert results
    assert results[0]["document_id"] == created["id"]
    assert all(item["title"] != "Gizli belge" for item in results)
    assert recreated.search("user-a", "olmayan kelime") == []


def test_document_delete_removes_its_chunks(tmp_path):
    store = KnowledgeStore(tmp_path / "knowledge.sqlite3")
    created = store.add_document("user-a", "Silinecek", "özel bilgi deneme metni")
    assert store.delete_document("user-a", created["id"])
    assert store.list_documents("user-a") == []
    assert store.search("user-a", "özel bilgi") == []


def test_empty_chunks_and_secret_redaction(tmp_path):
    assert chunk_text("   ") == []
    store = KnowledgeStore(tmp_path / "knowledge.sqlite3")
    item = store.add_document("user-a", "Notlar", "api_key=top-secret önemli içerik")
    found = store.search("user-a", "önemli")
    assert found and "top-secret" not in found[0]["content"]
    assert item["chunk_count"] == 1
