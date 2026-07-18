from __future__ import annotations
import asyncio
from apscheduler.schedulers.blocking import BlockingScheduler
from knowledgekeeper.config import Config
from knowledgekeeper.pipeline.runner import run_pipeline
from knowledgekeeper.pipeline.notifier import send_slack_dm

PIPELINE_HOUR = 22
PIPELINE_MINUTE = 0
NOTIFY_HOUR = 8
NOTIFY_MINUTE = 0
DIGEST_URL = "http://localhost:8080"

def _run_pipeline_sync(config: Config) -> None:
    print("[scheduler] Starting nightly pipeline...")
    try:
        stats = asyncio.run(run_pipeline(config))
        print(f"[scheduler] Pipeline complete: {stats}")
    except Exception as e:
        print(f"[scheduler] Pipeline error: {e}")

def _send_notify(config: Config) -> None:
    from pathlib import Path
    from knowledgekeeper.db.store import Store
    db_path = str(Path(config.repo_path) / ".kk" / "state.db")
    store = Store(db_path)
    health = store.get_health()
    send_slack_dm(config, DIGEST_URL, health)
    print("[scheduler] Morning notification sent.")

def start_scheduler(config: Config) -> None:
    scheduler = BlockingScheduler(timezone="UTC")
    scheduler.add_job(
        _run_pipeline_sync, "cron",
        hour=PIPELINE_HOUR, minute=PIPELINE_MINUTE,
        args=[config], id="nightly_pipeline"
    )
    scheduler.add_job(
        _send_notify, "cron",
        hour=NOTIFY_HOUR, minute=NOTIFY_MINUTE,
        args=[config], id="morning_notify"
    )
    print(f"[scheduler] Pipeline at {PIPELINE_HOUR:02d}:{PIPELINE_MINUTE:02d} UTC, notify at {NOTIFY_HOUR:02d}:{NOTIFY_MINUTE:02d} UTC")
    try:
        scheduler.start()
    except KeyboardInterrupt:
        print("[scheduler] Stopped.")
