from iris_ai.tasks import TaskStore


def test_task_create_persist_and_owner_scope(tmp_path):
    path = tmp_path / "tasks.sqlite3"
    store = TaskStore(path)
    created = store.create_task(
        "owner-a", "Haftalık analiz", "Piyasa tarama planı",
        ["Verileri al", "Formasyonları tara"], priority="high",
    )
    reopened = TaskStore(path)
    assert reopened.get_task("owner-a", created["id"])["steps"] == ["Verileri al", "Formasyonları tara"]
    assert reopened.list_tasks("owner-b") == []
    assert reopened.get_task("owner-b", created["id"]) is None


def test_task_status_transitions_and_terminal_states(tmp_path):
    store = TaskStore(tmp_path / "tasks.sqlite3")
    task = store.create_task("owner", "Rapor hazırla")
    task = store.update_status("owner", task["id"], "in_progress")
    assert task["status"] == "in_progress"
    task = store.update_status("owner", task["id"], "completed")
    assert task["status"] == "completed"
    try:
        store.update_status("owner", task["id"], "planned")
    except ValueError:
        pass
    else:
        raise AssertionError("completed tasks must be terminal")


def test_task_cancel_and_delete_are_owner_scoped(tmp_path):
    store = TaskStore(tmp_path / "tasks.sqlite3")
    task = store.create_task("owner-a", "İptal edilecek")
    assert store.update_status("owner-b", task["id"], "cancelled") is None
    assert store.update_status("owner-a", task["id"], "cancelled")["status"] == "cancelled"
    assert not store.delete_task("owner-b", task["id"])
    assert store.delete_task("owner-a", task["id"])


def test_task_validation(tmp_path):
    store = TaskStore(tmp_path / "tasks.sqlite3")
    for kwargs in ({"owner_id": " ", "title": "x"}, {"owner_id": "u", "title": "x", "priority": "urgent"}):
        try:
            store.create_task(**kwargs)
        except ValueError:
            pass
        else:
            raise AssertionError("invalid task input should fail")
