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
    gm = GitManager(str(tmp_path))
    gm.ensure_repo()  # creates main branch via ensure_repo
    gm.ensure_staging_branch()
    gm.write_to_staging("okf/test/revert.md", "---\ntype: concept\n---\nOriginal\n")
    gm.merge_approved_to_main(["okf/test/revert.md"], reviewer="test.user")
    content_before = gm.read_file_main("okf/test/revert.md")
    assert "Original" in content_before
    full_sha = gm.repo.heads["main"].commit.hexsha
    gm.revert_commit(full_sha)
    revert_msg = gm.repo.heads["main"].commit.message
    assert "Revert" in revert_msg
