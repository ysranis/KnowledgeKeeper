import pytest
from pathlib import Path
from knowledgekeeper.okf.index_builder import rebuild_index
from knowledgekeeper.git_ops.manager import GitManager


def _make_concept(repo: Path, domain: str, slug: str):
    d = repo / "okf" / domain
    d.mkdir(parents=True, exist_ok=True)
    (d / f"{slug}.md").write_text(
        f"---\ntype: concept.decision\ntitle: {slug}\ndomain: {domain}\n---\nBody\n"
    )


def test_rebuild_index_creates_root_index(tmp_path):
    gm = GitManager(str(tmp_path))
    gm.ensure_repo()
    _make_concept(tmp_path, "architecture", "auth-decision")
    _make_concept(tmp_path, "architecture", "db-choice")
    _make_concept(tmp_path, "pricing", "tier-update")
    rebuild_index(str(tmp_path), gm)
    root_index = tmp_path / "okf" / "index.md"
    assert root_index.exists()
    content = root_index.read_text()
    assert "architecture" in content
    assert "pricing" in content


def test_rebuild_index_creates_domain_index(tmp_path):
    gm = GitManager(str(tmp_path))
    gm.ensure_repo()
    _make_concept(tmp_path, "architecture", "auth-decision")
    rebuild_index(str(tmp_path), gm)
    domain_index = tmp_path / "okf" / "architecture" / "index.md"
    assert domain_index.exists()
    assert "auth-decision" in domain_index.read_text()
