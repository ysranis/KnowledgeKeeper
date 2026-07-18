from datetime import datetime, timezone
from knowledgekeeper.connectors.base import RawItem
from knowledgekeeper.connectors.triage import triage


def _item(id, text, author="human"):
    return RawItem(id=id, platform="slack", channel="general", author=author,
                   text=text, url="", timestamp=datetime.now(timezone.utc))


def test_triage_removes_short_items():
    items = [_item("1", "ok"), _item("2", "We decided to adopt FastMCP as the serving layer.")]
    result = triage(items)
    assert len(result) == 1


def test_triage_deduplicates_by_id():
    items = [_item("1", "We decided to adopt FastMCP as the serving layer."),
             _item("1", "We decided to adopt FastMCP as the serving layer.")]
    result = triage(items)
    assert len(result) == 1


def test_triage_removes_bot_authors():
    items = [_item("1", "We decided to adopt FastMCP as the serving layer.", author="bot")]
    result = triage(items)
    assert len(result) == 0
