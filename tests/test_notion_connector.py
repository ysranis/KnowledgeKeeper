import pytest
from unittest.mock import MagicMock, patch
from datetime import datetime, timezone
from knowledgekeeper.connectors.notion_connector import pull_notion
from knowledgekeeper.config import Config


def _make_config():
    return Config(
        repo_path="/tmp/kk",
        slack_token="",
        notion_token="secret_test",
        notion_databases=["db123"],
    )


@patch("knowledgekeeper.connectors.notion_connector.Client")
def test_pull_notion_returns_raw_items(mock_client_cls):
    mock_client = MagicMock()
    mock_client_cls.return_value = mock_client
    mock_client.databases.query.return_value = {
        "results": [
            {
                "id": "page-1",
                "last_edited_time": "2026-07-17T10:00:00.000Z",
                "url": "https://notion.so/page-1",
                "properties": {
                    "Name": {"title": [{"plain_text": "ADR-001 Use FastMCP"}]},
                },
            }
        ],
        "has_more": False,
    }
    mock_client.blocks.children.list.return_value = {
        "results": [
            {"type": "paragraph", "paragraph": {"rich_text": [{"plain_text": "We decided to use FastMCP."}]}}
        ]
    }
    cfg = _make_config()
    items = pull_notion(cfg, since=None)
    assert len(items) == 1
    assert items[0].platform == "notion"
    assert "FastMCP" in items[0].text


@patch("knowledgekeeper.connectors.notion_connector.Client")
def test_pull_notion_respects_since_filter(mock_client_cls):
    """Test that pull_notion passes the since filter to the Notion API."""
    mock_client = MagicMock()
    mock_client_cls.return_value = mock_client
    mock_client.databases.query.return_value = {
        "results": [],
        "has_more": False,
    }
    cfg = _make_config()
    since_dt = datetime(2026, 7, 17, 10, 0, 0, tzinfo=timezone.utc)

    pull_notion(cfg, since=since_dt)

    # Verify that databases.query was called with a filter argument
    call_kwargs = mock_client.databases.query.call_args[1]
    assert "filter" in call_kwargs, "Filter should be passed to databases.query"
    assert call_kwargs["filter"]["timestamp"] == "last_edited_time"
    assert call_kwargs["filter"]["last_edited_time"]["after"] == since_dt.isoformat()


@patch("knowledgekeeper.connectors.notion_connector.Client")
def test_pull_notion_empty_database(mock_client_cls):
    """Test that pull_notion handles empty database results gracefully."""
    mock_client = MagicMock()
    mock_client_cls.return_value = mock_client
    mock_client.databases.query.return_value = {
        "results": [],
        "has_more": False,
    }
    cfg = _make_config()

    items = pull_notion(cfg, since=None)

    assert isinstance(items, list)
    assert len(items) == 0


@patch("knowledgekeeper.connectors.notion_connector.Client")
def test_pull_notion_missing_title_field(mock_client_cls):
    """Test that pull_notion handles pages with missing title field gracefully."""
    mock_client = MagicMock()
    mock_client_cls.return_value = mock_client
    mock_client.databases.query.return_value = {
        "results": [
            {
                "id": "page-2",
                "last_edited_time": "2026-07-17T10:00:00.000Z",
                "url": "https://notion.so/page-2",
                "properties": {
                    # No "Name" or title field present
                    "Category": {"select": {"name": "Tech"}},
                },
            }
        ],
        "has_more": False,
    }
    mock_client.blocks.children.list.return_value = {
        "results": [
            {"type": "paragraph", "paragraph": {"rich_text": [{"plain_text": "Some content here."}]}}
        ]
    }
    cfg = _make_config()

    items = pull_notion(cfg, since=None)

    assert len(items) == 1
    assert items[0].platform == "notion"
    # Title should be empty string (fallback), text should still contain block content
    assert items[0].text == "Some content here."
    assert items[0].id == "notion-page-2"
