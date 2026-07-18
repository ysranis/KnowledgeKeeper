from __future__ import annotations
import yaml
from knowledgekeeper.git_ops.manager import GitManager
from knowledgekeeper.okf.schema import OKFConcept


def _parse_okf_content(rel_path: str, content: str) -> OKFConcept:
    """Parse OKF frontmatter + body from raw file content (no filesystem access)."""
    if content.startswith("---"):
        parts = content.split("---", 2)
        frontmatter = yaml.safe_load(parts[1]) or {}
        body = parts[2].strip() if len(parts) > 2 else ""
    else:
        frontmatter, body = {}, content.strip()
    return OKFConcept(
        path=rel_path,
        type=frontmatter.get("type", "concept"),
        title=frontmatter.get("title", ""),
        description=frontmatter.get("description", ""),
        domain=frontmatter.get("domain", ""),
        tags=frontmatter.get("tags", []),
        confidence=frontmatter.get("confidence", "medium"),
        proposal_type=frontmatter.get("proposal_type", "NEW"),
        source_refs=frontmatter.get("source_refs", []),
        approved_by=frontmatter.get("approved_by", ""),
        approved_at=str(frontmatter.get("approved_at", "")),
        git_commit=str(frontmatter.get("git_commit", "")),
        resource=frontmatter.get("resource", ""),
        supersedes=frontmatter.get("supersedes"),
        superseded_by=frontmatter.get("superseded_by"),
        body=body,
    )


def load_existing_concepts(git: GitManager) -> list[OKFConcept]:
    """Return all OKF concepts committed to the main branch.

    Reads exclusively from the main branch git tree — never from the working
    tree or staging branch — ensuring the returned knowledge map reflects only
    approved, committed content.
    """
    repo = git.repo

    # Resolve the main branch commit; fall back to HEAD when main does not yet exist.
    try:
        commit = repo.heads["main"].commit
    except (IndexError, KeyError, ValueError):
        try:
            commit = repo.head.commit
        except Exception:
            return []

    # Locate the okf/ subtree; return empty list if it has not been committed yet.
    try:
        okf_tree = commit.tree["okf"]
    except (KeyError, IndexError):
        return []

    concepts: list[OKFConcept] = []
    for blob in okf_tree.traverse():
        if blob.type != "blob":
            continue
        if not blob.path.endswith(".md"):
            continue
        filename = blob.path.split("/")[-1]
        if filename in ("index.md", "log.md"):
            continue
        try:
            content = blob.data_stream.read().decode("utf-8")
            concept = _parse_okf_content(blob.path, content)
            concepts.append(concept)
        except Exception:
            continue

    return sorted(concepts, key=lambda c: c.path)
