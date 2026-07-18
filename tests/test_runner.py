import pytest
from unittest.mock import AsyncMock, patch, MagicMock
from knowledgekeeper.config import Config
from knowledgekeeper.pipeline.runner import run_pipeline


@pytest.mark.asyncio
async def test_run_pipeline_returns_stats(tmp_path):
    cfg = Config(
        repo_path=str(tmp_path / "okf-repo"),
        slack_token="xoxp-test",
        notion_token="secret",
        slack_channels=["general"],
        notion_databases=[],
    )

    mock_item = MagicMock()
    mock_item.id = "1"
    mock_item.text = "We decided to deprecate /v1/auth going forward."

    mock_signal = MagicMock()
    mock_signal.confidence = 0.9
    mock_signal.signal_type = "decision"

    mock_proposal = MagicMock()
    mock_proposal.proposal_type = "NEW"
    mock_proposal.concept_title = "Auth v1 Deprecated"
    mock_proposal.review_lane = "QUICK"
    mock_proposal.signals = [mock_signal]
    mock_proposal.existing_path = None

    with (
        patch("knowledgekeeper.pipeline.runner.pull_slack", return_value=[mock_item]),
        patch("knowledgekeeper.pipeline.runner.pull_notion", return_value=[]),
        patch("knowledgekeeper.pipeline.runner.triage", return_value=[mock_item]),
        patch("knowledgekeeper.pipeline.runner.detect_signals", new_callable=AsyncMock, return_value=[mock_signal]),
        patch("knowledgekeeper.pipeline.runner.load_existing_concepts", return_value=[]),
        patch("knowledgekeeper.pipeline.runner.reconcile", new_callable=AsyncMock, return_value=mock_proposal),
        patch("knowledgekeeper.pipeline.runner.aggregate", return_value=[mock_proposal]),
        patch("knowledgekeeper.pipeline.runner.run_compile", return_value=["okf/arch/auth.md"]),
        patch("knowledgekeeper.pipeline.runner.GitManager"),
        patch("knowledgekeeper.pipeline.runner.Store"),
    ):
        stats = await run_pipeline(cfg)

    assert stats["signals"] == 1
    assert stats["proposals"] == 1
    assert stats["staged"] == 1
