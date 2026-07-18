# knowledgekeeper/pipeline/okf_writer.py
from __future__ import annotations
import re
from datetime import datetime, timezone
from pathlib import Path
from knowledgekeeper.pipeline.models import Proposal
from knowledgekeeper.git_ops.manager import GitManager
from knowledgekeeper.okf.schema import OKFConcept, parse_okf_file, render_okf_file


def _slugify(title: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")[:60]


def write_proposal_to_staging(proposal: Proposal, git: GitManager, repo_path: str) -> str:
    if proposal.existing_path and proposal.proposal_type in ("UPDATE", "SUPPLEMENT", "CONTRADICT"):
        full_existing = Path(repo_path) / proposal.existing_path
        if full_existing.exists():
            concept = parse_okf_file(str(full_existing))
        else:
            concept = _new_concept(proposal, repo_path)
        rel_path = proposal.existing_path
    else:
        concept = _new_concept(proposal, repo_path)
        slug = _slugify(proposal.concept_title)
        rel_path = f"okf/{proposal.concept_domain}/{slug}.md"

    # update concept fields
    concept.title = proposal.concept_title
    concept.domain = proposal.concept_domain
    concept.description = proposal.signals[0].summary if proposal.signals else ""
    concept.proposal_type = proposal.proposal_type
    concept.confidence = _confidence_label(proposal.confidence)
    concept.source_refs = [_source_ref(s) for s in proposal.signals]
    if proposal.proposal_type == "UPDATE":
        concept.body = proposal.concept_body
    elif proposal.proposal_type == "SUPPLEMENT":
        concept.body = concept.body + "\n\n## Update\n\n" + proposal.concept_body
    elif proposal.proposal_type == "CONTRADICT":
        concept.body = concept.body + "\n\n## Contradiction\n\n" + proposal.concept_body
    else:
        concept.body = proposal.concept_body

    content = render_okf_file(concept)
    git.write_to_staging(rel_path, content)
    return rel_path


def _new_concept(proposal: Proposal, repo_path: str) -> OKFConcept:
    return OKFConcept(
        path="",
        type="concept.decision",
        title=proposal.concept_title,
        domain=proposal.concept_domain,
        body=proposal.concept_body,
    )


def _confidence_label(score: float) -> str:
    if score >= 0.85:
        return "high"
    if score >= 0.65:
        return "medium"
    return "low"


def _source_ref(signal) -> dict:
    return {
        "platform": signal.item.platform,
        "channel": signal.item.channel,
        "author": signal.item.author,
        "event_timestamp": signal.item.timestamp.isoformat(),
        "snippet": signal.item.text[:200],
    }
