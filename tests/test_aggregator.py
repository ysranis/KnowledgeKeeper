# tests/test_aggregator.py
from knowledgekeeper.pipeline.models import Signal, Proposal
from knowledgekeeper.pipeline.aggregator import aggregate
from knowledgekeeper.connectors.base import RawItem
from datetime import datetime, timezone


def _sig(summary):
    item = RawItem("1", "slack", "dev", "alice", summary, "", datetime.now(timezone.utc))
    return Signal(item=item, signal_type="decision", confidence=0.9, summary=summary)


def _prop(title, existing_path=None):
    return Proposal(signals=[_sig(title)], proposal_type="UPDATE", concept_title=title,
                    concept_domain="architecture", concept_body="body",
                    existing_path=existing_path, confidence=0.9, review_lane="QUICK")


def test_aggregate_merges_same_existing_path():
    p1 = _prop("Auth v1 deprecated", "okf/arch/auth.md")
    p2 = _prop("Auth v1 removed from docs", "okf/arch/auth.md")
    result = aggregate([p1, p2])
    assert len(result) == 1
    assert len(result[0].signals) == 2


def test_aggregate_keeps_different_paths_separate():
    p1 = _prop("Auth v1", "okf/arch/auth.md")
    p2 = _prop("Pricing tier", "okf/pricing/tier.md")
    result = aggregate([p1, p2])
    assert len(result) == 2
