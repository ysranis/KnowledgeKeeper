import pytest
from datetime import datetime, timezone
from knowledgekeeper.db.store import Store


def test_get_last_sync_returns_none_if_not_set(tmp_path):
    store = Store(str(tmp_path / "kk.db"))
    assert store.get_last_sync("slack") is None


def test_set_and_get_last_sync(tmp_path):
    store = Store(str(tmp_path / "kk.db"))
    ts = datetime(2026, 7, 17, 22, 0, 0, tzinfo=timezone.utc)
    store.set_last_sync("slack", ts)
    result = store.get_last_sync("slack")
    assert result == ts


def test_record_run_and_get_health(tmp_path):
    store = Store(str(tmp_path / "kk.db"))
    store.record_run("slack", items_pulled=120, signals_found=8)
    health = store.get_health()
    assert health["slack"]["last_items_pulled"] == 120
    assert health["slack"]["last_signals_found"] == 8
