# tests/test_reconciler.py
import pytest
from unittest.mock import AsyncMock, patch, MagicMock
from datetime import datetime, timezone
from knowledgekeeper.connectors.base import RawItem
from knowledgekeeper.pipeline.models import Signal, Proposal
from knowledgekeeper.pipeline.reconciler import reconcile
from knowledgekeeper.okf.schema import OKFConcept
from knowledgekeeper.config import Config


def _signal(summary="Deprecate /v1/auth"):
    item = RawItem("1", "slack", "dev", "alice", "We deprecated /v1/auth endpoint.", "",
                   datetime.now(timezone.utc))
    return Signal(item=item, signal_type="decision", confidence=0.9,
                  summary=summary, entities=["v1/auth"])


def _concept(title="Auth API v1", domain="architecture"):
    return OKFConcept(path="okf/architecture/auth-api-v1.md", type="concept.decision",
                      title=title, domain=domain)


@pytest.mark.asyncio
async def test_reconcile_returns_update_proposal():
    signal = _signal()
    existing = [_concept()]
    cfg = Config(repo_path="/tmp", slack_token="", notion_token="")
    mock_result = MagicMock()
    mock_result.data = {
        "proposal_type": "UPDATE",
        "concept_title": "Auth API v1",
        "concept_domain": "architecture",
        "concept_body": "The /v1/auth endpoint has been deprecated.",
        "existing_path": "okf/architecture/auth-api-v1.md",
        "confidence": 0.9,
    }
    with patch("knowledgekeeper.pipeline.reconciler.Agent") as mock_agent_cls:
        mock_agent = MagicMock()
        mock_agent_cls.return_value = mock_agent
        mock_agent.run = AsyncMock(return_value=mock_result)
        proposal = await reconcile(signal, existing, cfg)
    assert proposal.proposal_type == "UPDATE"
    assert proposal.existing_path == "okf/architecture/auth-api-v1.md"
    assert proposal.review_lane in ("AUTO", "QUICK", "ATTN")
