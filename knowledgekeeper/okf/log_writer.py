from __future__ import annotations
from pathlib import Path
from datetime import datetime, timezone
from knowledgekeeper.okf.schema import OKFConcept


def append_log_entry(repo_path: str, concept: OKFConcept, action: str) -> None:
    log_path = Path(repo_path) / "okf" / "log.md"
    if not log_path.exists():
        log_path.parent.mkdir(parents=True, exist_ok=True)
        log_path.write_text("# KnowledgeKeeper Change Log\n\n")
    ts = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    entry = (
        f"## {ts} — {action}: {concept.title}\n\n"
        f"- **Path:** `{concept.path}`\n"
        f"- **Type:** {concept.type}\n"
        f"- **Domain:** {concept.domain}\n"
        f"- **Approved by:** {concept.approved_by or '—'}\n"
        f"- **Commit:** `{concept.git_commit or 'pending'}`\n\n"
    )
    with open(log_path, "a") as f:
        f.write(entry)
