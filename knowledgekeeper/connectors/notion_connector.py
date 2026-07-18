from __future__ import annotations
from datetime import datetime, timezone
from notion_client import Client
from knowledgekeeper.connectors.base import RawItem
from knowledgekeeper.config import Config


def pull_notion(config: Config, since: datetime | None) -> list[RawItem]:
    client = Client(auth=config.notion_token)
    items: list[RawItem] = []
    for db_id in config.notion_databases:
        kwargs: dict = {"database_id": db_id, "page_size": 100}
        if since:
            kwargs["filter"] = {
                "timestamp": "last_edited_time",
                "last_edited_time": {"after": since.isoformat()},
            }
        has_more, cursor = True, None
        while has_more:
            if cursor:
                kwargs["start_cursor"] = cursor
            resp = client.databases.query(**kwargs)
            for page in resp.get("results", []):
                text = _extract_page_text(client, page)
                title = _extract_title(page)
                ts_str = page.get("last_edited_time", "")
                ts = datetime.fromisoformat(ts_str.replace("Z", "+00:00")) if ts_str else datetime.now(timezone.utc)
                items.append(RawItem(
                    id=f"notion-{page['id']}",
                    platform="notion",
                    channel=db_id,
                    author="notion",
                    text=f"{title}\n\n{text}".strip(),
                    url=page.get("url", ""),
                    timestamp=ts,
                ))
            has_more = resp.get("has_more", False)
            cursor = resp.get("next_cursor")
    return items


def _extract_title(page: dict) -> str:
    for prop in page.get("properties", {}).values():
        if prop.get("type") == "title":
            parts = prop.get("title", [])
            return "".join(p.get("plain_text", "") for p in parts)
    return ""


def _extract_page_text(client: Client, page: dict) -> str:
    blocks = client.blocks.children.list(block_id=page["id"])
    texts = []
    for block in blocks.get("results", []):
        btype = block.get("type", "")
        content = block.get(btype, {})
        rich = content.get("rich_text", [])
        texts.append("".join(r.get("plain_text", "") for r in rich))
    return "\n".join(t for t in texts if t.strip())
