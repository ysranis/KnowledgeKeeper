from __future__ import annotations
from pathlib import Path
from knowledgekeeper.git_ops.manager import GitManager
from knowledgekeeper.okf.schema import OKFConcept, parse_okf_file


def load_existing_concepts(git: GitManager, repo_path: str) -> list[OKFConcept]:
    okf_root = Path(repo_path) / "okf"
    if not okf_root.exists():
        return []
    concepts = []
    for md_file in sorted(okf_root.rglob("*.md")):
        if md_file.name in ("index.md", "log.md"):
            continue
        try:
            concept = parse_okf_file(str(md_file))
            concept.path = str(md_file.relative_to(repo_path))
            concepts.append(concept)
        except Exception:
            continue
    return concepts
