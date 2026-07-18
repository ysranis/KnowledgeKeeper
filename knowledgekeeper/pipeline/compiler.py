# knowledgekeeper/pipeline/compiler.py
from __future__ import annotations
from pathlib import Path
from knowledgekeeper.pipeline.models import Proposal
from knowledgekeeper.pipeline.okf_writer import write_proposal_to_staging
from knowledgekeeper.git_ops.manager import GitManager
from knowledgekeeper.okf.index_builder import rebuild_index


def run_compile(proposals: list[Proposal], git: GitManager, repo_path: str) -> list[str]:
    staged_paths: list[str] = []
    git.ensure_staging_branch()
    for proposal in proposals:
        path = write_proposal_to_staging(proposal, git, repo_path)
        staged_paths.append(path)
    rebuild_index(repo_path, git)
    # commit rebuilt index files to staging so MCP reads them after merge
    okf_root = Path(repo_path) / "okf"
    index_files = [
        str(f.relative_to(Path(repo_path)))
        for f in okf_root.rglob("index.md")
        if f.exists()
    ]
    if index_files:
        git.commit_to_staging(index_files, "chore(index): rebuild OKF index")
    return staged_paths
