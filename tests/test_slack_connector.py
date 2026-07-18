import pytest
from unittest.mock import MagicMock, patch
from datetime import datetime, timezone
from knowledgekeeper.connectors.slack_connector import pull_slack
from knowledgekeeper.config import Config


def _make_config():
    return Config(
        repo_path="/tmp/kk",
        slack_token="xoxp-test",
        notion_token="",
        slack_channels=["general"],
    )


@patch("knowledgekeeper.connectors.slack_connector.WebClient")
def test_pull_slack_returns_raw_items(mock_client_cls):
    mock_client = MagicMock()
    mock_client_cls.return_value = mock_client
    mock_client.conversations_list.return_value = {
        "ok": True,
        "channels": [{"id": "C001", "name": "general"}],
        "response_metadata": {"next_cursor": ""},
    }
    mock_client.conversations_history.return_value = {
        "ok": True,
        "messages": [
            {
                "ts": "1721200000.000001",
                "user": "U123",
                "text": "We decided to use FastMCP for the MCP server layer going forward.",
                "permalink": "https://slack.com/archives/C1/p1",
            }
        ],
        "has_more": False,
    }
    mock_client.users_info.return_value = {"ok": True, "user": {"name": "alex.chen"}}
    cfg = _make_config()
    items = pull_slack(cfg, since=None)
    assert len(items) == 1
    assert items[0].platform == "slack"
    assert items[0].author == "alex.chen"
    assert "FastMCP" in items[0].text
