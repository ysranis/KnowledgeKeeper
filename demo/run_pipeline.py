#!/usr/bin/env python3
"""
KnowledgeKeeper — Manual Pipeline Trigger

Run this instead of waiting for the nightly scheduler.
Usage:
    python3 demo/run_pipeline.py
"""
import asyncio
import sys
import pathlib

sys.path.insert(0, str(pathlib.Path(__file__).parent.parent))

from knowledgekeeper.config import load_config
from knowledgekeeper.pipeline.runner import run_pipeline


def banner(title):
    print(f"\n{'='*60}")
    print(f"  {title}")
    print(f"{'='*60}")


async def main():
    banner("KnowledgeKeeper — Running Pipeline Now")

    try:
        cfg = load_config()
    except Exception as e:
        print(f"  ERROR loading config: {e}")
        print("  Make sure ~/.knowledgekeeper/config.yaml exists.")
        print("  See demo/SETUP.md for instructions.")
        sys.exit(1)

    print(f"  Repo:     {cfg.repo_path}")
    print(f"  Model:    {cfg.model_provider}/{cfg.model_name}")
    print(f"  Channels: {cfg.slack_channels}")
    print(f"  Notion:   {cfg.notion_databases}")
    print()
    print("  Pulling from Slack + Notion...")

    result = await run_pipeline(cfg)

    banner("Pipeline Complete")
    print(f"  Signals detected:  {result['signals']}")
    print(f"  Proposals created: {result['proposals']}")
    print(f"  Files staged:      {result['staged']}")
    print()

    if result['staged'] == 0:
        print("  No new proposals. Either no new messages were found,")
        print("  or the LLM found no knowledge signals worth storing.")
        print()
        print("  Tips:")
        print("   - Make sure you posted messages AFTER the last pipeline run")
        print("   - The triage filter removes messages under 20 characters")
        print("   - Check that your bot is invited to the Slack channels")
    else:
        print("  Proposals are waiting on kk-staging branch.")
        print("  Open the review digest to approve them:")
        print()
        print("    python3 -m streamlit run knowledgekeeper/digest/ui.py --server.port 8080")
        print()
        print("  Then visit: http://localhost:8080")


if __name__ == "__main__":
    asyncio.run(main())
