from __future__ import annotations
import json
from pydantic_ai import Agent
from pydantic_ai.models.ollama import OllamaModel
from pydantic_ai.models.anthropic import AnthropicModel
from knowledgekeeper.connectors.base import RawItem
from knowledgekeeper.pipeline.models import Signal
from knowledgekeeper.config import Config

SIGNAL_TYPES = "decision | policy | architecture | metric | risk"

SYSTEM_PROMPT = f"""You are a knowledge signal detector. Given a batch of messages from Slack or Notion,
identify which ones contain knowledge signals worth storing: decisions, policies, architecture choices,
metrics, or risks. Return ONLY a JSON array. Each element: {{
  "item_id": "<id>",
  "signal_type": "{SIGNAL_TYPES}",
  "confidence": <0.0-1.0>,
  "summary": "<one sentence>",
  "entities": ["<entity name>"]
}}
If an item has no signal, omit it. If none have signals, return []."""


def _make_agent(config: Config) -> Agent:
    if config.model_provider == "anthropic":
        model = AnthropicModel("claude-haiku-4-5-20251001", api_key=config.anthropic_api_key)
    else:
        model = OllamaModel(config.model_name)
    return Agent(model, system_prompt=SYSTEM_PROMPT)


async def detect_signals(batch: list[RawItem], config: Config) -> list[Signal]:
    if not batch:
        return []
    agent = _make_agent(config)
    item_map = {item.id: item for item in batch}
    user_content = "\n\n".join(
        f"[{item.id}] ({item.platform}/{item.channel}) {item.author}: {item.text[:500]}"
        for item in batch
    )
    result = await agent.run(user_content)
    try:
        raw = result.data if isinstance(result.data, list) else json.loads(result.data)
    except Exception:
        return []
    signals = []
    for entry in raw:
        item_id = str(entry.get("item_id", ""))
        if item_id not in item_map:
            continue
        signals.append(Signal(
            item=item_map[item_id],
            signal_type=entry.get("signal_type", "decision"),
            confidence=float(entry.get("confidence", 0.5)),
            summary=entry.get("summary", ""),
            entities=entry.get("entities", []),
        ))
    return signals
