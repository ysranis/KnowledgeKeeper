import pytest
from knowledgekeeper.git_ops.manager import GitManager

def test_ensure_repo_creates_git_repo(tmp_path):
    gm = GitManager(str(tmp_path))
    gm.ensure_repo()
    assert (tmp_path / ".git").exists()

def test_write_to_staging_creates_file(tmp_path):
    gm = GitManager(str(tmp_path))
    gm.ensure_repo()
    gm.ensure_staging_branch()
    gm.write_to_staging("okf/test/concept.md", "---\ntype: concept\n---\nHello\n")
    files = gm.list_staging_files()
    assert "okf/test/concept.md" in files

def test_merge_approved_to_main(tmp_path):
    gm = GitManager(str(tmp_path))
    gm.ensure_repo()
    gm.ensure_staging_branch()
    gm.write_to_staging("okf/test/c.md", "---\ntype: concept\n---\nBody\n")
    commit = gm.merge_approved_to_main(["okf/test/c.md"], reviewer="sarah.okafor")
    assert len(commit) == 7  # short sha
    content = gm.read_file_main("okf/test/c.md")
    assert "Body" in content

def test_revert_commit(tmp_path):
    import git as gitpython
    gm = GitManager(str(tmp_path))
    repo = gitpython.Repo.init(str(tmp_path))
    # Create master/main with initial commit
    (tmp_path / ".gitkeep").touch()
    repo.index.add([".gitkeep"])
    repo.index.commit("chore: init repo")
    # Create staging branch and write a file
    repo.create_head("kk-staging")
    repo.heads["kk-staging"].checkout()
    (tmp_path / "okf" / "test").mkdir(parents=True, exist_ok=True)
    (tmp_path / "okf" / "test" / "revert.md").write_text("---\ntype: concept\n---\nOriginal\n")
    repo.index.add(["okf/test/revert.md"])
    repo.index.commit("stage: okf/test/revert.md")
    # Now merge to master
    repo.heads["master"].checkout()
    gm.merge_approved_to_main(["okf/test/revert.md"], reviewer="test.user")
    # Verify file exists on master
    content_before = gm.read_file_main("okf/test/revert.md")
    assert "Original" in content_before
    # Get the commit SHA to revert
    full_sha = repo.heads["master"].commit.hexsha
    # Revert the commit
    repo.heads["master"].checkout()
    gm.revert_commit(full_sha)
    # Verify a revert commit was created
    revert_msg = repo.heads["master"].commit.message
    assert "Revert" in revert_msg
