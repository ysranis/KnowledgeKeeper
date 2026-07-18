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
