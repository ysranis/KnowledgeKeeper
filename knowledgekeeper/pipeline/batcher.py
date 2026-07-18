from __future__ import annotations
from knowledgekeeper.connectors.base import RawItem


def chunk(items: list[RawItem], size: int = 25) -> list[list[RawItem]]:
    return [items[i : i + size] for i in range(0, len(items), size)]
