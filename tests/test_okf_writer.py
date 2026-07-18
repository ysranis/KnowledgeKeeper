# tests/test_okf_writer.py
import pytest
from pathlib import Path
from datetime import datetime, timezone
from knowledgekeeper.connectors.base import RawItem
from knowledgekeeper.pipeline.models import Signal, Proposal
from knowledgekeeper.pipeline.okf_writer import write_proposal_to_staging
from knowledgekeeper.git_ops.manager import GitManager

def _proposal(proposal_type="NEW", existing_path=None):
    item = RawItem("1", "slack", "dev", "alice", "We deprecated /v1/auth.", "",
                   datetime.now(timezone.utc))
    sig = Signal(item=item, signal_type="decision", confidence=0.9,
                 summary="Deprecate v1 auth", entities=["v1/auth"])
    return Proposal(signals=[sig], proposal_type=proposal_type,
                    concept_title="Auth API v1 Deprecated",
                    concept_domain="architecture",
                    concept_body="The /v1/auth endpoint is deprecated.",
                    existing_path=existing_path, confidence=0.9, review_lane="QUICK")

def test_write_new_proposal_creates_file(tmp_path):
    gm = GitManager(str(tmp_path))
    gm.ensure_repo()
    gm.ensure_staging_branch()
    proposal = _proposal("NEW")
    rel_path = write_proposal_to_staging(proposal, gm, str(tmp_path))
    assert rel_path.startswith("okf/")
    full = tmp_path / rel_path
    assert full.exists()
    content = full.read_text()
    assert "concept.decision" in content
    assert "The /v1/auth endpoint is deprecated." in content

def test_write_update_proposal_updates_file(tmp_path):
    gm = GitManager(str(tmp_path))
    gm.ensure_repo()
    existing = tmp_path / "okf" / "architecture" / "auth.md"
    existing.parent.mkdir(parents=True)
    existing.write_text("---\ntype: concept.decision\ntitle: Old Title\ndomain: architecture\n---\nOld body\n")
    gm.ensure_staging_branch()
    proposal = _proposal("UPDATE", "okf/architecture/auth.md")
    rel_path = write_proposal_to_staging(proposal, gm, str(tmp_path))
    content = (tmp_path / rel_path).read_text()
    assert "Auth API v1 Deprecated" in content
