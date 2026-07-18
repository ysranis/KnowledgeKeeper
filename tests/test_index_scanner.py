import pytest
from pathlib import Path
from knowledgekeeper.git_ops.manager import GitManager
from knowledgekeeper.pipeline.index_scanner import load_existing_concepts


def test_load_existing_concepts_from_main(tmp_path):
    gm = GitManager(str(tmp_path))
    gm.ensure_repo()
    okf_dir = tmp_path / "okf" / "architecture"
    okf_dir.mkdir(parents=True)
    (okf_dir / "auth.md").write_text(
        "---\ntype: concept.decision\ntitle: Auth Decision\ndomain: architecture\n---\nBody\n"
    )
    import git as gitlib
    repo = gitlib.Repo(str(tmp_path))
    repo.index.add(["okf/architecture/auth.md"])
    repo.index.commit("add concept")
    concepts = load_existing_concepts(gm, str(tmp_path))
    assert len(concepts) == 1
    assert concepts[0].title == "Auth Decision"


def test_load_existing_concepts_empty_repo(tmp_path):
    gm = GitManager(str(tmp_path))
    gm.ensure_repo()
    concepts = load_existing_concepts(gm, str(tmp_path))
    assert concepts == []
