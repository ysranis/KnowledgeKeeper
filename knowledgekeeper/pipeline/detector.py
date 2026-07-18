from __future__ import annotations
import json
from pydantic_ai import Agent
from knowledgekeeper.connectors.base import RawItem
from knowledgekeeper.pipeline.models import Signal
from knowledgekeeper.pipeline.llm import make_agent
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


async def detect_signals(batch: list[RawItem], config: Config) -> list[Signal]:
    if not batch:
        return []
    agent = make_agent(config, SYSTEM_PROMPT)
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
