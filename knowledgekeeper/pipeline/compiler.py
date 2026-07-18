# knowledgekeeper/pipeline/compiler.py
from __future__ import annotations
from knowledgekeeper.pipeline.models import Proposal
from knowledgekeeper.pipeline.okf_writer import write_proposal_to_staging
from knowledgekeeper.git_ops.manager import GitManager
from knowledgekeeper.okf.index_builder import rebuild_index


def run_compile(proposals: list[Proposal], git: GitManager, repo_path: str) -> list[str]:
    staged_paths: list[str] = []
    for proposal in proposals:
        path = write_proposal_to_staging(proposal, git, repo_path)
        staged_paths.append(path)
    rebuild_index(repo_path, git)
    return staged_paths
