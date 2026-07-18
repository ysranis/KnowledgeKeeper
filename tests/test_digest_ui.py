"""
Tests for knowledgekeeper/digest/ui.py

Streamlit apps are not unit-testable in the traditional sense.
These tests verify:
1. The module imports cleanly (no syntax errors, no missing deps at import time).
2. The pure helper function _lane_badge() returns the correct colored badge strings.
"""
import importlib
import pytest


# ---------------------------------------------------------------------------
# 1. Import smoke test
# ---------------------------------------------------------------------------

def test_digest_ui_module_imports():
    """digest/ui.py must be importable without raising an exception."""
    mod = importlib.import_module("knowledgekeeper.digest.ui")
    assert mod is not None


def test_digest_package_imports():
    """knowledgekeeper.digest package __init__ must be importable."""
    mod = importlib.import_module("knowledgekeeper.digest")
    assert mod is not None


# ---------------------------------------------------------------------------
# 2. _lane_badge helper — pure function, no Streamlit runtime needed
# ---------------------------------------------------------------------------

def _get_lane_badge():
    mod = importlib.import_module("knowledgekeeper.digest.ui")
    return mod._lane_badge


def test_lane_badge_auto():
    badge = _get_lane_badge()("AUTO")
    assert badge == ":green[AUTO]"


def test_lane_badge_quick():
    badge = _get_lane_badge()("QUICK")
    assert badge == ":orange[QUICK]"


def test_lane_badge_attn():
    badge = _get_lane_badge()("ATTN")
    assert badge == ":red[ATTN]"


def test_lane_badge_unknown_falls_back_to_gray():
    badge = _get_lane_badge()("UNKNOWN")
    assert badge == ":gray[UNKNOWN]"


# ---------------------------------------------------------------------------
# 3. Proposal lane-separation logic (extracted / replicated inline)
# ---------------------------------------------------------------------------

class _FakeConcept:
    """Minimal stand-in for OKFConcept to test lane-separation logic."""
    def __init__(self, confidence: str, proposal_type: str):
        self.confidence = confidence
        self.proposal_type = proposal_type


def _classify(proposals):
    """Mirror of the lane-separation logic in ui.py main()."""
    auto_props  = [(p, c) for p, c in proposals if c.confidence == "high" and c.proposal_type != "CONTRADICT"]
    attn_props  = [(p, c) for p, c in proposals if c.proposal_type == "CONTRADICT" or c.confidence == "low"]
    quick_props = [(p, c) for p, c in proposals if (p, c) not in auto_props and (p, c) not in attn_props]
    return auto_props, attn_props, quick_props


def test_classify_high_confidence_non_contradict_goes_to_auto():
    concept = _FakeConcept(confidence="high", proposal_type="NEW")
    proposals = [("okf/arch/foo.md", concept)]
    auto, attn, quick = _classify(proposals)
    assert len(auto) == 1
    assert len(attn) == 0
    assert len(quick) == 0


def test_classify_contradict_goes_to_attn():
    concept = _FakeConcept(confidence="high", proposal_type="CONTRADICT")
    proposals = [("okf/arch/foo.md", concept)]
    auto, attn, quick = _classify(proposals)
    assert len(auto) == 0
    assert len(attn) == 1
    assert len(quick) == 0


def test_classify_low_confidence_goes_to_attn():
    concept = _FakeConcept(confidence="low", proposal_type="UPDATE")
    proposals = [("okf/arch/foo.md", concept)]
    auto, attn, quick = _classify(proposals)
    assert len(auto) == 0
    assert len(attn) == 1
    assert len(quick) == 0


def test_classify_medium_confidence_non_contradict_goes_to_quick():
    concept = _FakeConcept(confidence="medium", proposal_type="NEW")
    proposals = [("okf/arch/foo.md", concept)]
    auto, attn, quick = _classify(proposals)
    assert len(auto) == 0
    assert len(attn) == 0
    assert len(quick) == 1


def test_classify_mixed_batch():
    p1 = ("okf/a.md", _FakeConcept("high", "NEW"))
    p2 = ("okf/b.md", _FakeConcept("high", "CONTRADICT"))
    p3 = ("okf/c.md", _FakeConcept("medium", "UPDATE"))
    p4 = ("okf/d.md", _FakeConcept("low", "SUPPLEMENT"))
    auto, attn, quick = _classify([p1, p2, p3, p4])
    assert len(auto) == 1   # p1
    assert len(attn) == 2   # p2 (CONTRADICT) + p4 (low confidence)
    assert len(quick) == 1  # p3
