from __future__ import annotations
from knowledgekeeper.config import Config


def send_slack_dm(config: Config, digest_url: str, health: dict) -> None:
    if not config.slack_bot_token or not config.slack_review_channel:
        return
    try:
        from slack_sdk import WebClient
        client = WebClient(token=config.slack_bot_token)
        health_lines = "\n".join(
            f"• {k}: {v['last_items_pulled']} items, {v['last_signals_found']} signals"
            for k, v in health.items()
        )
        text = (
            f"*KnowledgeKeeper Digest Ready* :brain:\n\n"
            f"{health_lines}\n\n"
            f"<{digest_url}|Open Review Digest>"
        )
        client.chat_postMessage(channel=config.slack_review_channel, text=text)
    except Exception as e:
        print(f"[notifier] Failed to send Slack DM: {e}")
