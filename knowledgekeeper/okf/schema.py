from __future__ import annotations
from dataclasses import dataclass, field
from pathlib import Path
import yaml


@dataclass
class OKFConcept:
    path: str
    type: str
    title: str = ""
    description: str = ""
    domain: str = ""
    tags: list[str] = field(default_factory=list)
    confidence: str = "medium"
    proposal_type: str = "NEW"
    source_refs: list[dict] = field(default_factory=list)
    approved_by: str = ""
    approved_at: str = ""
    git_commit: str = ""
    resource: str = ""
    supersedes: str | None = None
    superseded_by: str | None = None
    body: str = ""


def parse_okf_file(path: str) -> OKFConcept:
    text = Path(path).read_text()
    if text.startswith("---"):
        parts = text.split("---", 2)
        frontmatter = yaml.safe_load(parts[1])
        body = parts[2].strip() if len(parts) > 2 else ""
    else:
        frontmatter, body = {}, text.strip()
    return OKFConcept(
        path=path,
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


def render_okf_file(concept: OKFConcept) -> str:
    fm = {
        "type": concept.type,
        "title": concept.title,
        "description": concept.description,
        "domain": concept.domain,
        "tags": concept.tags,
        "confidence": concept.confidence,
        "proposal_type": concept.proposal_type,
        "source_refs": concept.source_refs,
        "approved_by": concept.approved_by,
        "approved_at": concept.approved_at,
        "git_commit": concept.git_commit,
        "resource": concept.resource,
        "supersedes": concept.supersedes,
        "superseded_by": concept.superseded_by,
    }
    return f"---\n{yaml.dump(fm, default_flow_style=False, allow_unicode=True)}---\n\n{concept.body}\n"
