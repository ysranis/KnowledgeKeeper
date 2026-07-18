import pytest
import git as gitlib
from pathlib import Path
from knowledgekeeper.git_ops.manager import GitManager
from knowledgekeeper.pipeline.index_scanner import load_existing_concepts

CONCEPT_CONTENT = (
    "---\ntype: concept.decision\ntitle: Auth Decision\ndomain: architecture\n---\nBody\n"
)


def _init_main_repo(tmp_path: Path) -> gitlib.Repo:
    """Initialise a repo whose default branch is called 'main'."""
    repo = gitlib.Repo.init(str(tmp_path), initial_branch="main")
    (tmp_path / ".gitkeep").touch()
    repo.index.add([".gitkeep"])
    repo.index.commit("chore: init repo")
    return repo


# ---------------------------------------------------------------------------
# Core correctness: only committed files on main are returned
# ---------------------------------------------------------------------------

def test_load_existing_concepts_returns_committed_concept(tmp_path):
    """A concept committed to main is returned by load_existing_concepts."""
    repo = _init_main_repo(tmp_path)

    okf_dir = tmp_path / "okf" / "architecture"
    okf_dir.mkdir(parents=True)
    (okf_dir / "auth.md").write_text(CONCEPT_CONTENT)
    repo.index.add(["okf/architecture/auth.md"])
    repo.index.commit("add concept")

    gm = GitManager(str(tmp_path))
    concepts = load_existing_concepts(gm)
    assert len(concepts) == 1
    assert concepts[0].title == "Auth Decision"
    assert concepts[0].path == "okf/architecture/auth.md"


def test_load_existing_concepts_ignores_working_tree_files(tmp_path):
    """A file that exists only in the working tree (not committed) is NOT returned."""
    repo = _init_main_repo(tmp_path)

    # Commit one concept to main.
    committed_dir = tmp_path / "okf" / "architecture"
    committed_dir.mkdir(parents=True)
    (committed_dir / "auth.md").write_text(CONCEPT_CONTENT)
    repo.index.add(["okf/architecture/auth.md"])
    repo.index.commit("add committed concept")

    # Create a second file only in the working tree — NOT staged or committed.
    uncommitted_content = (
        "---\ntype: concept\ntitle: Ghost Concept\ndomain: product\n---\nUncommitted\n"
    )
    (committed_dir / "ghost.md").write_text(uncommitted_content)

    gm = GitManager(str(tmp_path))
    concepts = load_existing_concepts(gm)

    titles = [c.title for c in concepts]
    assert "Auth Decision" in titles, "committed concept must be returned"
    assert "Ghost Concept" not in titles, "uncommitted working-tree file must NOT be returned"
    assert len(concepts) == 1


def test_load_existing_concepts_skips_index_and_log(tmp_path):
    """index.md and log.md under okf/ are always skipped."""
    repo = _init_main_repo(tmp_path)

    okf_dir = tmp_path / "okf"
    okf_dir.mkdir(parents=True)
    (okf_dir / "index.md").write_text("---\ntype: index\ntitle: Index\n---\n")
    (okf_dir / "log.md").write_text("---\ntype: log\ntitle: Log\n---\n")
    concept_dir = okf_dir / "architecture"
    concept_dir.mkdir()
    (concept_dir / "auth.md").write_text(CONCEPT_CONTENT)

    repo.index.add(["okf/index.md", "okf/log.md", "okf/architecture/auth.md"])
    repo.index.commit("add files")

    gm = GitManager(str(tmp_path))
    concepts = load_existing_concepts(gm)
    assert len(concepts) == 1
    assert concepts[0].title == "Auth Decision"


def test_load_existing_concepts_empty_repo(tmp_path):
    """A repo with no okf/ tree on main returns an empty list."""
    gm = GitManager(str(tmp_path))
    gm.ensure_repo()
    concepts = load_existing_concepts(gm)
    assert concepts == []


def test_load_existing_concepts_no_okf_dir(tmp_path):
    """A repo with commits but no okf/ directory returns an empty list."""
    repo = _init_main_repo(tmp_path)
    gm = GitManager(str(tmp_path))
    concepts = load_existing_concepts(gm)
    assert concepts == []
