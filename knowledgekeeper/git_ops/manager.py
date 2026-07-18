from __future__ import annotations
from pathlib import Path
import git

STAGING_BRANCH = "kk-staging"


class GitManager:
    def __init__(self, repo_path: str):
        self._path = Path(repo_path)
        self._repo: git.Repo | None = None

    @property
    def repo(self) -> git.Repo:
        if self._repo is None:
            self._repo = git.Repo(str(self._path))
        return self._repo

    def ensure_repo(self) -> git.Repo:
        if not (self._path / ".git").exists():
            repo = git.Repo.init(str(self._path))
            if repo.active_branch.name != "main":
                repo.active_branch.rename("main")
            # initial commit so HEAD exists
            (self._path / ".gitkeep").touch()
            repo.index.add([".gitkeep"])
            repo.index.commit("chore: init repo")
            self._repo = repo
        else:
            self._repo = git.Repo(str(self._path))
        return self._repo

    def ensure_staging_branch(self) -> None:
        if STAGING_BRANCH not in [b.name for b in self.repo.branches]:
            self.repo.create_head(STAGING_BRANCH)
        self.repo.heads[STAGING_BRANCH].checkout()

    def write_to_staging(self, rel_path: str, content: str) -> None:
        if self.repo.active_branch.name != STAGING_BRANCH:
            self.ensure_staging_branch()
        full = self._path / rel_path
        full.parent.mkdir(parents=True, exist_ok=True)
        full.write_text(content)
        self.repo.index.add([rel_path])
        self.repo.index.commit(f"stage: {rel_path}")

    def commit_to_staging(self, rel_paths: list[str], message: str) -> None:
        """Stage and commit already-written files to the staging branch."""
        if self.repo.active_branch.name != STAGING_BRANCH:
            self.ensure_staging_branch()
        self.repo.index.add(rel_paths)
        self.repo.index.commit(message)

    def list_staging_files(self) -> list[str]:
        if STAGING_BRANCH not in [b.name for b in self.repo.branches]:
            return []
        branch = self.repo.heads[STAGING_BRANCH]
        return [item.path for item in branch.commit.tree.traverse() if item.type == "blob"]

    def merge_approved_to_main(self, paths: list[str], reviewer: str) -> str:
        self.repo.heads["main"].checkout()
        staging = self.repo.heads[STAGING_BRANCH]
        for rel_path in paths:
            blob = staging.commit.tree[rel_path]
            full = self._path / rel_path
            full.parent.mkdir(parents=True, exist_ok=True)
            full.write_bytes(blob.data_stream.read())
            self.repo.index.add([rel_path])
        commit = self.repo.index.commit(
            f"feat(okf): approve {len(paths)} proposal(s)\n\nApproved-by: {reviewer}"
        )
        return commit.hexsha[:7]

    def commit_to_main(self, rel_paths: list[str], message: str) -> None:
        """Stage and commit already-written files to the main branch."""
        if self.repo.active_branch.name != "main":
            self.repo.heads["main"].checkout()
        self.repo.index.add(rel_paths)
        self.repo.index.commit(message)

    def revert_commit(self, commit_hash: str) -> None:
        self.repo.git.revert(commit_hash, no_edit=True)

    def read_file_main(self, rel_path: str) -> str:
        repo = self.repo
        # try main branch, fall back to HEAD
        try:
            branch = repo.heads["main"]
            blob = branch.commit.tree[rel_path]
        except (IndexError, KeyError):
            blob = repo.head.commit.tree[rel_path]
        return blob.data_stream.read().decode()

    def read_file_staging(self, rel_path: str) -> str:
        repo = self.repo
        branch = repo.heads[STAGING_BRANCH]
        blob = branch.commit.tree[rel_path]
        return blob.data_stream.read().decode()
