from __future__ import annotations
from dataclasses import dataclass, field
from typing import Literal
from knowledgekeeper.connectors.base import RawItem

ProposalType = Literal["NEW", "UPDATE", "SUPPLEMENT", "CONTRADICT"]
ReviewLane = Literal["AUTO", "QUICK", "ATTN"]


@dataclass
class Signal:
    item: RawItem
    signal_type: str        # decision | policy | architecture | metric | risk
    confidence: float
    summary: str
    entities: list[str] = field(default_factory=list)


@dataclass
class Proposal:
    signals: list[Signal]
    proposal_type: ProposalType
    concept_title: str
    concept_domain: str
    concept_body: str
    existing_path: str | None
    confidence: float
    review_lane: ReviewLane
