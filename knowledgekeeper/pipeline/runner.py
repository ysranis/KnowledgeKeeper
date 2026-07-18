from __future__ import annotations
import asyncio
from pathlib import Path
from datetime import datetime, timezone
from knowledgekeeper.config import Config
from knowledgekeeper.db.store import Store
from knowledgekeeper.git_ops.manager import GitManager
from knowledgekeeper.connectors.slack_connector import pull_slack
from knowledgekeeper.connectors.notion_connector import pull_notion
from knowledgekeeper.connectors.triage import triage
from knowledgekeeper.pipeline.batcher import chunk
from knowledgekeeper.pipeline.detector import detect_signals
from knowledgekeeper.pipeline.index_scanner import load_existing_concepts
from knowledgekeeper.pipeline.reconciler import reconcile
from knowledgekeeper.pipeline.aggregator import aggregate
from knowledgekeeper.pipeline.compiler import run_compile


async def run_pipeline(config: Config) -> dict:
    db_path = str(Path(config.repo_path) / ".kk" / "state.db")
    store = Store(db_path)
    git = GitManager(config.repo_path)
    git.ensure_repo()

    # Stage A: Full Pull
    slack_since = store.get_last_sync("slack")
    notion_since = store.get_last_sync("notion")
    slack_items = await asyncio.to_thread(pull_slack, config, slack_since)
    notion_items = await asyncio.to_thread(pull_notion, config, notion_since)
    all_items = triage(slack_items + notion_items)

    # Stage B: Batch Signal Detection
    all_signals = []
    for batch in chunk(all_items, size=25):
        signals = await detect_signals(batch, config)
        all_signals.extend(signals)

    # Stage C: Wiki Reconciliation
    existing_concepts = load_existing_concepts(git)
    proposals = []
    for signal in all_signals:
        proposal = await reconcile(signal, existing_concepts, config)
        proposals.append(proposal)
    proposals = aggregate(proposals)

    # Stage D: Compile to staging
    git.ensure_staging_branch()
    staged_paths = run_compile(proposals, git, config.repo_path)

    # Update sync timestamps
    now = datetime.now(timezone.utc)
    store.set_last_sync("slack", now)
    store.set_last_sync("notion", now)
    store.record_run(
        "slack",
        len(slack_items),
        len([s for s in all_signals if s.item.platform == "slack"]),
    )
    store.record_run(
        "notion",
        len(notion_items),
        len([s for s in all_signals if s.item.platform == "notion"]),
    )

    return {
        "signals": len(all_signals),
        "proposals": len(proposals),
        "staged": len(staged_paths),
    }
