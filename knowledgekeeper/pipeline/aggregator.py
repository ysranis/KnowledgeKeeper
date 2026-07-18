# knowledgekeeper/pipeline/aggregator.py
from __future__ import annotations
from knowledgekeeper.pipeline.models import Proposal


def aggregate(proposals: list[Proposal]) -> list[Proposal]:
    """Merge proposals targeting the same existing concept path."""
    groups: dict[str, list[Proposal]] = {}
    order: list[str] = []
    for p in proposals:
        key = p.existing_path or f"NEW::{p.concept_title}::{p.concept_domain}"
        if key not in groups:
            groups[key] = []
            order.append(key)
        groups[key].append(p)
    result = []
    for key in order:
        group = groups[key]
        if len(group) == 1:
            result.append(group[0])
            continue
        merged = group[0]
        all_signals = [s for p in group for s in p.signals]
        merged.signals = all_signals
        merged.confidence = max(p.confidence for p in group)
        result.append(merged)
    return result
