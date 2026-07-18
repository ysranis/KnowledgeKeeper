from __future__ import annotations
from knowledgekeeper.connectors.base import RawItem

BOT_KEYWORDS = {"bot", "webhook", "app", "zapier", "github", "jira"}
MIN_LENGTH = 20


def triage(items: list[RawItem]) -> list[RawItem]:
    seen: set[str] = set()
    result: list[RawItem] = []
    for item in items:
        if item.id in seen:
            continue
        seen.add(item.id)
        if any(kw in item.author.lower() for kw in BOT_KEYWORDS):
            continue
        if len(item.text.strip()) < MIN_LENGTH:
            continue
        result.append(item)
    return result
