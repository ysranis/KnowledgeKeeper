from __future__ import annotations
from datetime import datetime, timezone
from slack_sdk import WebClient
from knowledgekeeper.connectors.base import RawItem
from knowledgekeeper.config import Config

BOT_SUBTYPES = {"bot_message", "app_mention", "channel_join", "channel_leave"}


def pull_slack(config: Config, since: datetime | None) -> list[RawItem]:
    client = WebClient(token=config.slack_token)
    oldest = str(since.timestamp()) if since else None
    items: list[RawItem] = []
    user_cache: dict[str, str] = {}

    for channel_name in config.slack_channels:
        # resolve channel ID by name
        channel_id = _resolve_channel(client, channel_name)
        if not channel_id:
            continue
        cursor = None
        while True:
            kwargs = {"channel": channel_id, "limit": 200}
            if oldest:
                kwargs["oldest"] = oldest
            if cursor:
                kwargs["cursor"] = cursor
            resp = client.conversations_history(**kwargs)
            for msg in resp.get("messages", []):
                if msg.get("subtype") in BOT_SUBTYPES:
                    continue
                uid = msg.get("user", "")
                if uid not in user_cache:
                    try:
                        info = client.users_info(user=uid)
                        user_cache[uid] = info["user"]["name"]
                    except Exception:
                        user_cache[uid] = uid
                items.append(RawItem(
                    id=f"slack-{channel_id}-{msg['ts']}",
                    platform="slack",
                    channel=channel_name,
                    author=user_cache.get(uid, uid),
                    text=msg.get("text", ""),
                    url=msg.get("permalink", ""),
                    timestamp=datetime.fromtimestamp(float(msg["ts"]), tz=timezone.utc),
                ))
            if not resp.get("has_more"):
                break
            cursor = resp.get("response_metadata", {}).get("next_cursor")
    return items


def _resolve_channel(client: WebClient, name: str) -> str | None:
    clean = name.lstrip("#")
    cursor = None
    while True:
        kwargs = {"types": "public_channel,private_channel", "limit": 200}
        if cursor:
            kwargs["cursor"] = cursor
        resp = client.conversations_list(**kwargs)
        for ch in resp.get("channels", []):
            if ch["name"] == clean:
                return ch["id"]
        if not resp.get("response_metadata", {}).get("next_cursor"):
            return None
        cursor = resp["response_metadata"]["next_cursor"]
