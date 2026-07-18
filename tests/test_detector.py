import pytest
from unittest.mock import AsyncMock, patch, MagicMock
from datetime import datetime, timezone
from knowledgekeeper.connectors.base import RawItem
from knowledgekeeper.pipeline.batcher import chunk
from knowledgekeeper.pipeline.detector import detect_signals
from knowledgekeeper.config import Config


def _item(i, text):
    return RawItem(id=str(i), platform="slack", channel="general",
                   author="alice", text=text, url="",
                   timestamp=datetime.now(timezone.utc))


def test_chunk_splits_correctly():
    items = [_item(i, "text") for i in range(60)]
    batches = chunk(items, size=25)
    assert len(batches) == 3
    assert len(batches[0]) == 25
    assert len(batches[2]) == 10


@pytest.mark.asyncio
async def test_detect_signals_returns_signals():
    cfg = Config(repo_path="/tmp", slack_token="", notion_token="")
    items = [_item(1, "We decided to deprecate /v1/auth by end of Q3.")]

    mock_result = MagicMock()
    mock_result.data = [{"item_id": "1", "signal_type": "decision",
                         "confidence": 0.95, "summary": "Deprecate /v1/auth by Q3",
                         "entities": ["v1/auth"]}]

    with patch("knowledgekeeper.pipeline.detector.Agent") as mock_agent_cls, \
         patch("knowledgekeeper.pipeline.detector.OllamaModel") as mock_ollama_cls:
        mock_agent = MagicMock()
        mock_agent_cls.return_value = mock_agent
        mock_agent.run = AsyncMock(return_value=mock_result)
        signals = await detect_signals(items, cfg)

    assert len(signals) == 1
    assert signals[0].signal_type == "decision"
    assert signals[0].confidence == 0.95
