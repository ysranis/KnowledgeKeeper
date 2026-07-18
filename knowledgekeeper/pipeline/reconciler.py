# knowledgekeeper/pipeline/reconciler.py
from __future__ import annotations
import json
from pydantic_ai import Agent
from knowledgekeeper.pipeline.models import Signal, Proposal, ProposalType, ReviewLane
from knowledgekeeper.okf.schema import OKFConcept
from knowledgekeeper.config import Config

SYSTEM_PROMPT = """You are a knowledge wiki reconciler. Given a signal and a list of existing wiki concepts,
determine how the signal relates to the existing wiki. Return a single JSON object:
{
  "proposal_type": "NEW|UPDATE|SUPPLEMENT|CONTRADICT",
  "concept_title": "<title for the concept>",
  "concept_domain": "<domain: architecture|pricing|policy|process|metric|risk>",
  "concept_body": "<full markdown body for the concept file>",
  "existing_path": "<relative path to existing file, or null if NEW>",
  "confidence": <0.0-1.0>
}
Use UPDATE when the signal replaces existing fact. SUPPLEMENT when it adds detail. CONTRADICT when it conflicts.
NEW when no matching concept exists."""


def _make_agent(config: Config) -> Agent:
    if config.model_provider == "anthropic":
        from pydantic_ai.models.anthropic import AnthropicModel
        model = AnthropicModel("claude-haiku-4-5-20251001", api_key=config.anthropic_api_key)
    else:
        import os
        from pydantic_ai.models.ollama import OllamaModel
        from pydantic_ai.providers.ollama import OllamaProvider
        base_url = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
        model = OllamaModel(config.model_name, provider=OllamaProvider(base_url=base_url))
    return Agent(model, system_prompt=SYSTEM_PROMPT)


def _assign_lane(proposal_type: ProposalType, confidence: float) -> ReviewLane:
    if proposal_type == "CONTRADICT":
        return "ATTN"
    if confidence >= 0.92 and proposal_type in ("NEW", "UPDATE"):
        return "AUTO"
    if confidence >= 0.75:
        return "QUICK"
    return "ATTN"


async def reconcile(signal: Signal, existing: list[OKFConcept], config: Config) -> Proposal:
    agent = _make_agent(config)
    existing_summary = "\n".join(
        f"- path={c.path} title={c.title!r} domain={c.domain}" for c in existing[:30]
    )
    user_content = (
        f"Signal:\nType: {signal.signal_type}\nSummary: {signal.summary}\n"
        f"Entities: {signal.entities}\nText: {signal.item.text[:600]}\n\n"
        f"Existing wiki concepts (up to 30):\n{existing_summary or '(empty)'}"
    )
    result = await agent.run(user_content)
    try:
        data = result.data if isinstance(result.data, dict) else json.loads(result.data)
    except Exception:
        data = {}
    proposal_type: ProposalType = data.get("proposal_type", "NEW")
    confidence = float(data.get("confidence", signal.confidence))
    return Proposal(
        signals=[signal],
        proposal_type=proposal_type,
        concept_title=data.get("concept_title", signal.summary),
        concept_domain=data.get("concept_domain", "general"),
        concept_body=data.get("concept_body", signal.summary),
        existing_path=data.get("existing_path"),
        confidence=confidence,
        review_lane=_assign_lane(proposal_type, confidence),
    )
