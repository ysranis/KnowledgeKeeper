# tests/test_compiler.py
import pytest
from pathlib import Path
from datetime import datetime, timezone
from knowledgekeeper.connectors.base import RawItem
from knowledgekeeper.pipeline.models import Signal, Proposal
from knowledgekeeper.pipeline.compiler import run_compile
from knowledgekeeper.git_ops.manager import GitManager


def _proposal(title: str, domain: str = "architecture", proposal_type: str = "NEW"):
    item = RawItem("1", "slack", "dev", "alice", f"Signal for {title}.", "",
                   datetime.now(timezone.utc))
    sig = Signal(item=item, signal_type="decision", confidence=0.9,
                 summary=f"Summary for {title}", entities=[])
    return Proposal(
        signals=[sig],
        proposal_type=proposal_type,
        concept_title=title,
        concept_domain=domain,
        concept_body=f"Body for {title}.",
        existing_path=None,
        confidence=0.9,
        review_lane="AUTO",
    )


def test_run_compile_returns_staged_paths(tmp_path):
    gm = GitManager(str(tmp_path))
    gm.ensure_repo()
    gm.ensure_staging_branch()
    proposals = [_proposal("API Gateway Design"), _proposal("Deploy Pipeline")]
    paths = run_compile(proposals, gm, str(tmp_path))
    assert len(paths) == 2
    for p in paths:
        assert p.startswith("okf/")
        assert (tmp_path / p).exists()


def test_run_compile_rebuilds_index(tmp_path):
    gm = GitManager(str(tmp_path))
    gm.ensure_repo()
    gm.ensure_staging_branch()
    proposals = [_proposal("Auth Decision", domain="architecture")]
    run_compile(proposals, gm, str(tmp_path))
    # root index should exist and reference the domain
    root_index = tmp_path / "okf" / "index.md"
    assert root_index.exists()
    content = root_index.read_text()
    assert "Architecture" in content


def test_run_compile_empty_proposals(tmp_path):
    gm = GitManager(str(tmp_path))
    gm.ensure_repo()
    gm.ensure_staging_branch()
    paths = run_compile([], gm, str(tmp_path))
    assert paths == []
