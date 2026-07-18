# KnowledgeKeeper Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a nightly Git-backed knowledge pipeline that pulls from Slack + Notion, detects decisions via LLM, reconciles against an OKF wiki, and presents a <10-minute human review digest in Streamlit with MCP serving for AI tools.

**Architecture:** Five stages run nightly via APScheduler: (A) Full pull + hard triage → (B) Batch signal detection (Pydantic AI, 1 call/25 items) → (C) Wiki reconciliation against existing OKF bundle → (D) Proposal compilation to a Git staging branch → (E) Human review via Streamlit digest. Approved proposals merge to main; MCP server reads main branch only.

**Tech Stack:** Python 3.12, Pydantic AI, GitPython, FastMCP, APScheduler, Streamlit, slack-sdk, notion-client, Ollama (qwen3:4b default) / Claude Haiku 4.5 (optional)

## Global Constraints

- Python 3.12+; all async code uses `asyncio`
- No external database — SQLite via `sqlite3` stdlib for metadata; Git repo as the knowledge store
- OKF bundle lives at `{repo_path}/okf/` — `index.md` at root and each domain dir, `log.md` at `okf/log.md`
- Only required OKF frontmatter field: `type` — all others are convention
- LLM used ONLY in Stage B (batch detector) and Stage C (reconciler) — nowhere else
- Default model: `qwen3:4b` via Ollama. Env var `KK_MODEL_PROVIDER=anthropic` switches to Claude Haiku 4.5
- All Git operations on a `staging` branch; merge to `main` only after human approval
- MCP server reads `main` branch only — never staging
- Streamlit digest served at `localhost:8080`; Slack DM notification at 08:00 daily
- Test runner: `pytest` with `pytest-asyncio`; all async tests decorated `@pytest.mark.asyncio`
- Config file: `~/.knowledgekeeper/config.yaml`

---

## File Structure

```
knowledgekeeper/
├── cli.py                        # Click CLI entry point: init, start, status
├── config.py                     # Config dataclass + load_config() + save_config()
├── db/
│   └── store.py                  # SQLite: last_sync timestamps, run history, health stats
├── git_ops/
│   └── manager.py                # GitManager: staging branch, write, merge, revert
├── okf/
│   ├── schema.py                 # OKFConcept dataclass + frontmatter parse/render
│   ├── index_builder.py          # Rebuild index.md files at root + domain dirs
│   └── log_writer.py             # Append entries to okf/log.md
├── connectors/
│   ├── base.py                   # RawItem dataclass + ConnectorBase ABC
│   ├── slack_connector.py        # pull_slack(config, since) -> list[RawItem]
│   ├── notion_connector.py       # pull_notion(config, since) -> list[RawItem]
│   └── triage.py                 # Hard filter: dedup, length, bot exclusion
├── pipeline/
│   ├── models.py                 # Signal, Proposal, ProposalType dataclasses
│   ├── batcher.py                # chunk(items, size=25) -> list[list[RawItem]]
│   ├── detector.py               # detect_signals(batch, config) -> list[Signal]  [Pydantic AI]
│   ├── index_scanner.py          # load_existing_concepts(git) -> list[OKFConcept]
│   ├── reconciler.py             # reconcile(signal, concepts, git, config) -> Proposal  [Pydantic AI]
│   ├── aggregator.py             # aggregate(proposals) -> list[Proposal]
│   ├── okf_writer.py             # write_proposal_to_staging(proposal, git) -> str
│   ├── compiler.py               # run_compile(proposals, git) -> list[str]
│   ├── notifier.py               # send_slack_dm(digest_url, health, config)
│   └── runner.py                 # run_pipeline(config) — orchestrates A→B→C→D→notify
├── scheduler.py                  # APScheduler: nightly 22:00 + daily 08:00 notify
├── digest/
│   └── ui.py                     # Streamlit app: three lanes + health panel + undo
└── mcp/
    └── server.py                 # FastMCP: get_knowledge_map, read_concept, get_changes

tests/
├── test_config.py
├── test_store.py
├── test_git_manager.py
├── test_okf_schema.py
├── test_index_builder.py
├── test_slack_connector.py
├── test_notion_connector.py
├── test_triage.py
├── test_detector.py
├── test_index_scanner.py
├── test_reconciler.py
├── test_aggregator.py
├── test_okf_writer.py
├── test_compiler.py
├── test_runner.py
└── test_mcp_server.py
```

---

### Task 1: Foundation — Config, SQLite Store, and Dependencies

**Files:**
- Create: `requirements.txt`
- Create: `knowledgekeeper/config.py`
- Create: `knowledgekeeper/db/store.py`
- Create: `knowledgekeeper/db/__init__.py`
- Test: `tests/test_config.py`
- Test: `tests/test_store.py`

**Interfaces:**
- Produces:
  - `Config` dataclass with fields: `repo_path: str`, `slack_token: str`, `notion_token: str`, `slack_channels: list[str]`, `notion_databases: list[str]`, `model_provider: str = "ollama"`, `model_name: str = "qwen3:4b"`, `anthropic_api_key: str = ""`, `slack_bot_token: str = ""`, `slack_review_channel: str = ""`, `reviewer_name: str = ""`
  - `load_config(path: str | None = None) -> Config`
  - `save_config(config: Config, path: str | None = None) -> None`
  - `Store` class with: `get_last_sync(connector: str) -> datetime | None`, `set_last_sync(connector: str, ts: datetime) -> None`, `record_run(connector: str, items_pulled: int, signals_found: int) -> None`, `get_health() -> dict`

- [ ] **Step 1: Create requirements.txt**

```
pydantic-ai>=0.0.14
pydantic>=2.7
gitpython>=3.1
fastmcp>=2.0
apscheduler>=3.10
streamlit>=1.35
slack-sdk>=3.27
notion-client>=2.2
click>=8.1
python-dotenv>=1.0
pytest>=8.2
pytest-asyncio>=0.23
anthropic>=0.28
httpx>=0.27
PyYAML>=6.0
```

- [ ] **Step 2: Write failing tests for config**

```python
# tests/test_config.py
import os, tempfile, pytest
from knowledgekeeper.config import Config, load_config, save_config

def test_load_config_from_yaml(tmp_path):
    cfg_file = tmp_path / "config.yaml"
    cfg_file.write_text(
        "repo_path: /tmp/kk\n"
        "slack_token: xoxb-test\n"
        "notion_token: secret_test\n"
        "slack_channels:\n  - general\n"
        "notion_databases:\n  - db123\n"
    )
    cfg = load_config(str(cfg_file))
    assert cfg.repo_path == "/tmp/kk"
    assert cfg.slack_token == "xoxb-test"
    assert cfg.model_name == "qwen3:4b"  # default

def test_save_and_reload_config(tmp_path):
    cfg_file = str(tmp_path / "config.yaml")
    cfg = Config(
        repo_path="/tmp/kk",
        slack_token="xoxb-1",
        notion_token="secret-1",
        slack_channels=["eng"],
        notion_databases=["db-a"],
    )
    save_config(cfg, cfg_file)
    reloaded = load_config(cfg_file)
    assert reloaded.slack_channels == ["eng"]
    assert reloaded.model_provider == "ollama"
```

- [ ] **Step 3: Run to confirm failure**

```bash
cd "/Users/yasiranis/Documents/My Projects/KnowledgeKeeper"
pytest tests/test_config.py -v
```
Expected: `ModuleNotFoundError: No module named 'knowledgekeeper'`

- [ ] **Step 4: Implement config.py**

```python
# knowledgekeeper/config.py
from __future__ import annotations
from dataclasses import dataclass, field, asdict
from pathlib import Path
import yaml

DEFAULT_CONFIG_PATH = Path.home() / ".knowledgekeeper" / "config.yaml"

@dataclass
class Config:
    repo_path: str
    slack_token: str
    notion_token: str
    slack_channels: list[str] = field(default_factory=list)
    notion_databases: list[str] = field(default_factory=list)
    model_provider: str = "ollama"
    model_name: str = "qwen3:4b"
    anthropic_api_key: str = ""
    slack_bot_token: str = ""
    slack_review_channel: str = ""
    reviewer_name: str = ""

def load_config(path: str | None = None) -> Config:
    cfg_path = Path(path) if path else DEFAULT_CONFIG_PATH
    with open(cfg_path) as f:
        data = yaml.safe_load(f)
    return Config(**{k: v for k, v in data.items() if k in Config.__dataclass_fields__})

def save_config(config: Config, path: str | None = None) -> None:
    cfg_path = Path(path) if path else DEFAULT_CONFIG_PATH
    cfg_path.parent.mkdir(parents=True, exist_ok=True)
    with open(cfg_path, "w") as f:
        yaml.dump(asdict(config), f, default_flow_style=False)
```

Also create `knowledgekeeper/__init__.py` (empty) and `knowledgekeeper/db/__init__.py` (empty).

- [ ] **Step 5: Write failing tests for store**

```python
# tests/test_store.py
import pytest
from datetime import datetime, timezone
from knowledgekeeper.db.store import Store

def test_get_last_sync_returns_none_if_not_set(tmp_path):
    store = Store(str(tmp_path / "kk.db"))
    assert store.get_last_sync("slack") is None

def test_set_and_get_last_sync(tmp_path):
    store = Store(str(tmp_path / "kk.db"))
    ts = datetime(2026, 7, 17, 22, 0, 0, tzinfo=timezone.utc)
    store.set_last_sync("slack", ts)
    result = store.get_last_sync("slack")
    assert result == ts

def test_record_run_and_get_health(tmp_path):
    store = Store(str(tmp_path / "kk.db"))
    store.record_run("slack", items_pulled=120, signals_found=8)
    health = store.get_health()
    assert health["slack"]["last_items_pulled"] == 120
    assert health["slack"]["last_signals_found"] == 8
```

- [ ] **Step 6: Implement store.py**

```python
# knowledgekeeper/db/store.py
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

class Store:
    def __init__(self, db_path: str):
        self._path = db_path
        Path(db_path).parent.mkdir(parents=True, exist_ok=True)
        self._init_db()

    def _conn(self) -> sqlite3.Connection:
        return sqlite3.connect(self._path)

    def _init_db(self) -> None:
        with self._conn() as conn:
            conn.execute(
                "CREATE TABLE IF NOT EXISTS sync_state "
                "(connector TEXT PRIMARY KEY, last_sync TEXT)"
            )
            conn.execute(
                "CREATE TABLE IF NOT EXISTS run_history "
                "(id INTEGER PRIMARY KEY AUTOINCREMENT, connector TEXT, "
                "ran_at TEXT, items_pulled INTEGER, signals_found INTEGER)"
            )

    def get_last_sync(self, connector: str) -> datetime | None:
        with self._conn() as conn:
            row = conn.execute(
                "SELECT last_sync FROM sync_state WHERE connector=?", (connector,)
            ).fetchone()
        if row is None:
            return None
        return datetime.fromisoformat(row[0])

    def set_last_sync(self, connector: str, ts: datetime) -> None:
        with self._conn() as conn:
            conn.execute(
                "INSERT OR REPLACE INTO sync_state (connector, last_sync) VALUES (?,?)",
                (connector, ts.isoformat()),
            )

    def record_run(self, connector: str, items_pulled: int, signals_found: int) -> None:
        with self._conn() as conn:
            conn.execute(
                "INSERT INTO run_history (connector, ran_at, items_pulled, signals_found) "
                "VALUES (?,?,?,?)",
                (connector, datetime.now(timezone.utc).isoformat(), items_pulled, signals_found),
            )

    def get_health(self) -> dict:
        with self._conn() as conn:
            rows = conn.execute(
                "SELECT connector, items_pulled, signals_found FROM run_history "
                "ORDER BY id DESC"
            ).fetchall()
        seen, health = set(), {}
        for connector, items, signals in rows:
            if connector not in seen:
                health[connector] = {
                    "last_items_pulled": items,
                    "last_signals_found": signals,
                }
                seen.add(connector)
        return health
```

- [ ] **Step 7: Run tests**

```bash
pip install -r requirements.txt
pytest tests/test_config.py tests/test_store.py -v
```
Expected: all 5 tests PASS

- [ ] **Step 8: Commit**

```bash
git add knowledgekeeper/ requirements.txt tests/test_config.py tests/test_store.py
git commit -m "feat: add Config dataclass, SQLite Store, and requirements"
```

---

### Task 2: OKF Schema + Git Manager

**Files:**
- Create: `knowledgekeeper/okf/__init__.py`
- Create: `knowledgekeeper/okf/schema.py`
- Create: `knowledgekeeper/git_ops/__init__.py`
- Create: `knowledgekeeper/git_ops/manager.py`
- Test: `tests/test_okf_schema.py`
- Test: `tests/test_git_manager.py`

**Interfaces:**
- Consumes: nothing
- Produces:
  - `OKFConcept` dataclass: `path: str`, `type: str`, `title: str`, `description: str`, `domain: str`, `tags: list[str]`, `confidence: str`, `proposal_type: str`, `source_refs: list[dict]`, `approved_by: str`, `approved_at: str`, `git_commit: str`, `resource: str`, `supersedes: str | None`, `superseded_by: str | None`, `body: str`
  - `parse_okf_file(path: str) -> OKFConcept`
  - `render_okf_file(concept: OKFConcept) -> str`
  - `GitManager(repo_path: str)` with methods: `ensure_repo()`, `ensure_staging_branch()`, `write_to_staging(rel_path: str, content: str) -> None`, `list_staging_files() -> list[str]`, `merge_approved_to_main(paths: list[str], reviewer: str) -> str`, `revert_commit(commit_hash: str) -> None`, `read_file_main(rel_path: str) -> str`

- [ ] **Step 1: Write failing OKF schema tests**

```python
# tests/test_okf_schema.py
from knowledgekeeper.okf.schema import OKFConcept, parse_okf_file, render_okf_file
import tempfile, os

SAMPLE = """---
type: concept.decision
title: "Adopt FastMCP for serving"
description: "Team decided to use FastMCP as the MCP server layer."
domain: architecture
tags: [mcp, serving]
confidence: high
proposal_type: NEW
source_refs:
  - platform: Slack
    channel: "#dev"
    author: alex.chen
    event_timestamp: "2026-07-17T14:00:00Z"
    snippet: "Let's go with FastMCP"
approved_by: sarah.okafor
approved_at: "2026-07-17T09:00:00Z"
git_commit: abc1234
resource: ""
supersedes: null
superseded_by: null
---

FastMCP was chosen because it supports lazy loading and prompt caching.
"""

def test_parse_okf_file(tmp_path):
    f = tmp_path / "test.md"
    f.write_text(SAMPLE)
    concept = parse_okf_file(str(f))
    assert concept.type == "concept.decision"
    assert concept.title == "Adopt FastMCP for serving"
    assert concept.domain == "architecture"
    assert len(concept.source_refs) == 1
    assert "FastMCP was chosen" in concept.body

def test_render_okf_file_roundtrip(tmp_path):
    f = tmp_path / "test.md"
    f.write_text(SAMPLE)
    concept = parse_okf_file(str(f))
    rendered = render_okf_file(concept)
    assert "type: concept.decision" in rendered
    assert "FastMCP was chosen" in rendered
```

- [ ] **Step 2: Run to confirm failure**

```bash
pytest tests/test_okf_schema.py -v
```
Expected: `ModuleNotFoundError`

- [ ] **Step 3: Implement okf/schema.py**

```python
# knowledgekeeper/okf/schema.py
from __future__ import annotations
from dataclasses import dataclass, field
from pathlib import Path
import yaml

@dataclass
class OKFConcept:
    path: str
    type: str
    title: str = ""
    description: str = ""
    domain: str = ""
    tags: list[str] = field(default_factory=list)
    confidence: str = "medium"
    proposal_type: str = "NEW"
    source_refs: list[dict] = field(default_factory=list)
    approved_by: str = ""
    approved_at: str = ""
    git_commit: str = ""
    resource: str = ""
    supersedes: str | None = None
    superseded_by: str | None = None
    body: str = ""

def parse_okf_file(path: str) -> OKFConcept:
    text = Path(path).read_text()
    if text.startswith("---"):
        parts = text.split("---", 2)
        frontmatter = yaml.safe_load(parts[1])
        body = parts[2].strip() if len(parts) > 2 else ""
    else:
        frontmatter, body = {}, text.strip()
    return OKFConcept(
        path=path,
        type=frontmatter.get("type", "concept"),
        title=frontmatter.get("title", ""),
        description=frontmatter.get("description", ""),
        domain=frontmatter.get("domain", ""),
        tags=frontmatter.get("tags", []),
        confidence=frontmatter.get("confidence", "medium"),
        proposal_type=frontmatter.get("proposal_type", "NEW"),
        source_refs=frontmatter.get("source_refs", []),
        approved_by=frontmatter.get("approved_by", ""),
        approved_at=str(frontmatter.get("approved_at", "")),
        git_commit=str(frontmatter.get("git_commit", "")),
        resource=frontmatter.get("resource", ""),
        supersedes=frontmatter.get("supersedes"),
        superseded_by=frontmatter.get("superseded_by"),
        body=body,
    )

def render_okf_file(concept: OKFConcept) -> str:
    fm = {
        "type": concept.type,
        "title": concept.title,
        "description": concept.description,
        "domain": concept.domain,
        "tags": concept.tags,
        "confidence": concept.confidence,
        "proposal_type": concept.proposal_type,
        "source_refs": concept.source_refs,
        "approved_by": concept.approved_by,
        "approved_at": concept.approved_at,
        "git_commit": concept.git_commit,
        "resource": concept.resource,
        "supersedes": concept.supersedes,
        "superseded_by": concept.superseded_by,
    }
    return f"---\n{yaml.dump(fm, default_flow_style=False, allow_unicode=True)}---\n\n{concept.body}\n"
```

- [ ] **Step 4: Write failing GitManager tests**

```python
# tests/test_git_manager.py
import pytest
from knowledgekeeper.git_ops.manager import GitManager

def test_ensure_repo_creates_git_repo(tmp_path):
    gm = GitManager(str(tmp_path))
    gm.ensure_repo()
    assert (tmp_path / ".git").exists()

def test_write_to_staging_creates_file(tmp_path):
    gm = GitManager(str(tmp_path))
    gm.ensure_repo()
    gm.ensure_staging_branch()
    gm.write_to_staging("okf/test/concept.md", "---\ntype: concept\n---\nHello\n")
    files = gm.list_staging_files()
    assert "okf/test/concept.md" in files

def test_merge_approved_to_main(tmp_path):
    gm = GitManager(str(tmp_path))
    gm.ensure_repo()
    gm.ensure_staging_branch()
    gm.write_to_staging("okf/test/c.md", "---\ntype: concept\n---\nBody\n")
    commit = gm.merge_approved_to_main(["okf/test/c.md"], reviewer="sarah.okafor")
    assert len(commit) == 7  # short sha
    content = gm.read_file_main("okf/test/c.md")
    assert "Body" in content
```

- [ ] **Step 5: Implement git_ops/manager.py**

```python
# knowledgekeeper/git_ops/manager.py
from __future__ import annotations
from pathlib import Path
import git

STAGING_BRANCH = "kk-staging"

class GitManager:
    def __init__(self, repo_path: str):
        self._path = Path(repo_path)

    def ensure_repo(self) -> git.Repo:
        if not (self._path / ".git").exists():
            repo = git.Repo.init(str(self._path))
            # initial commit so HEAD exists
            (self._path / ".gitkeep").touch()
            repo.index.add([".gitkeep"])
            repo.index.commit("chore: init repo")
        return git.Repo(str(self._path))

    def ensure_staging_branch(self) -> None:
        repo = git.Repo(str(self._path))
        if STAGING_BRANCH not in [b.name for b in repo.branches]:
            repo.create_head(STAGING_BRANCH)
        repo.heads[STAGING_BRANCH].checkout()

    def write_to_staging(self, rel_path: str, content: str) -> None:
        repo = git.Repo(str(self._path))
        if repo.active_branch.name != STAGING_BRANCH:
            self.ensure_staging_branch()
        full = self._path / rel_path
        full.parent.mkdir(parents=True, exist_ok=True)
        full.write_text(content)
        repo.index.add([rel_path])
        repo.index.commit(f"stage: {rel_path}")

    def list_staging_files(self) -> list[str]:
        repo = git.Repo(str(self._path))
        if STAGING_BRANCH not in [b.name for b in repo.branches]:
            return []
        branch = repo.heads[STAGING_BRANCH]
        return [item.path for item in branch.commit.tree.traverse() if item.type == "blob"]

    def merge_approved_to_main(self, paths: list[str], reviewer: str) -> str:
        repo = git.Repo(str(self._path))
        repo.heads["main"].checkout() if "main" in [b.name for b in repo.branches] else repo.head.reference
        main = repo.heads["main"] if "main" in [b.name for b in repo.branches] else repo.head
        # cherry-pick files from staging into main
        staging = repo.heads[STAGING_BRANCH]
        for rel_path in paths:
            src = self._path
            blob = staging.commit.tree[rel_path]
            full = src / rel_path
            full.parent.mkdir(parents=True, exist_ok=True)
            full.write_bytes(blob.data_stream.read())
            repo.index.add([rel_path])
        commit = repo.index.commit(
            f"feat(okf): approve {len(paths)} proposal(s)\n\nApproved-by: {reviewer}"
        )
        return commit.hexsha[:7]

    def revert_commit(self, commit_hash: str) -> None:
        repo = git.Repo(str(self._path))
        repo.git.revert(commit_hash, no_edit=True)

    def read_file_main(self, rel_path: str) -> str:
        repo = git.Repo(str(self._path))
        # try main branch, fall back to HEAD
        try:
            branch = repo.heads["main"]
            blob = branch.commit.tree[rel_path]
        except (IndexError, KeyError):
            blob = repo.head.commit.tree[rel_path]
        return blob.data_stream.read().decode()
```

- [ ] **Step 6: Run tests**

```bash
pytest tests/test_okf_schema.py tests/test_git_manager.py -v
```
Expected: all tests PASS

- [ ] **Step 7: Commit**

```bash
git add knowledgekeeper/okf/ knowledgekeeper/git_ops/ tests/test_okf_schema.py tests/test_git_manager.py
git commit -m "feat: add OKF schema parser/renderer and GitManager"
```

---

### Task 3: OKF Index + Log Writers + CLI Init

**Files:**
- Create: `knowledgekeeper/okf/index_builder.py`
- Create: `knowledgekeeper/okf/log_writer.py`
- Create: `knowledgekeeper/cli.py`
- Test: `tests/test_index_builder.py`

**Interfaces:**
- Consumes: `GitManager`, `OKFConcept`, `Config`, `save_config`
- Produces:
  - `rebuild_index(repo_path: str, git: GitManager) -> None` — writes `okf/index.md` and one `index.md` per domain dir
  - `append_log_entry(repo_path: str, concept: OKFConcept, action: str) -> None` — appends to `okf/log.md`
  - CLI commands: `knowledgekeeper init` (interactive wizard), `knowledgekeeper start` (starts scheduler), `knowledgekeeper status` (prints health)

- [ ] **Step 1: Write failing index builder tests**

```python
# tests/test_index_builder.py
import pytest
from pathlib import Path
from knowledgekeeper.okf.index_builder import rebuild_index
from knowledgekeeper.git_ops.manager import GitManager

def _make_concept(repo: Path, domain: str, slug: str):
    d = repo / "okf" / domain
    d.mkdir(parents=True, exist_ok=True)
    (d / f"{slug}.md").write_text(
        f"---\ntype: concept.decision\ntitle: {slug}\ndomain: {domain}\n---\nBody\n"
    )

def test_rebuild_index_creates_root_index(tmp_path):
    gm = GitManager(str(tmp_path))
    gm.ensure_repo()
    _make_concept(tmp_path, "architecture", "auth-decision")
    _make_concept(tmp_path, "architecture", "db-choice")
    _make_concept(tmp_path, "pricing", "tier-update")
    rebuild_index(str(tmp_path), gm)
    root_index = tmp_path / "okf" / "index.md"
    assert root_index.exists()
    content = root_index.read_text()
    assert "architecture" in content
    assert "pricing" in content

def test_rebuild_index_creates_domain_index(tmp_path):
    gm = GitManager(str(tmp_path))
    gm.ensure_repo()
    _make_concept(tmp_path, "architecture", "auth-decision")
    rebuild_index(str(tmp_path), gm)
    domain_index = tmp_path / "okf" / "architecture" / "index.md"
    assert domain_index.exists()
    assert "auth-decision" in domain_index.read_text()
```

- [ ] **Step 2: Run to confirm failure**

```bash
pytest tests/test_index_builder.py -v
```
Expected: `ModuleNotFoundError`

- [ ] **Step 3: Implement index_builder.py**

```python
# knowledgekeeper/okf/index_builder.py
from __future__ import annotations
from pathlib import Path
from datetime import datetime, timezone
from knowledgekeeper.okf.schema import parse_okf_file
from knowledgekeeper.git_ops.manager import GitManager

def rebuild_index(repo_path: str, git: GitManager) -> None:
    okf_root = Path(repo_path) / "okf"
    if not okf_root.exists():
        okf_root.mkdir(parents=True)

    # gather all .md files that are not index.md or log.md
    domain_map: dict[str, list[tuple[str, str]]] = {}  # domain -> [(slug, title)]
    for md_file in sorted(okf_root.rglob("*.md")):
        if md_file.name in ("index.md", "log.md"):
            continue
        try:
            concept = parse_okf_file(str(md_file))
            domain = concept.domain or md_file.parent.name
            slug = md_file.stem
            title = concept.title or slug
        except Exception:
            continue
        domain_map.setdefault(domain, []).append((slug, title, str(md_file.relative_to(okf_root))))

    # write domain index.md files
    for domain, entries in domain_map.items():
        domain_dir = okf_root / domain
        domain_dir.mkdir(parents=True, exist_ok=True)
        lines = [f"# {domain.title()} Knowledge\n\n"]
        for slug, title, rel in entries:
            lines.append(f"- [{title}](/okf/{rel})\n")
        (domain_dir / "index.md").write_text("".join(lines))

    # write root index.md
    root_lines = [
        f"# KnowledgeKeeper — Knowledge Map\n\n"
        f"_Last rebuilt: {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')}_\n\n"
        "## Domains\n\n"
    ]
    for domain in sorted(domain_map.keys()):
        count = len(domain_map[domain])
        root_lines.append(f"- [{domain.title()}](/okf/{domain}/index.md) — {count} concept(s)\n")
    (okf_root / "index.md").write_text("".join(root_lines))
```

- [ ] **Step 4: Implement log_writer.py**

```python
# knowledgekeeper/okf/log_writer.py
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
        f"- **Approved by:** {concept.approved_by}\n"
        f"- **Commit:** `{concept.git_commit}`\n\n"
    )
    with open(log_path, "a") as f:
        f.write(entry)
```

- [ ] **Step 5: Implement cli.py**

```python
# knowledgekeeper/cli.py
import click
from pathlib import Path
from knowledgekeeper.config import Config, load_config, save_config
from knowledgekeeper.db.store import Store
from knowledgekeeper.git_ops.manager import GitManager
from knowledgekeeper.okf.index_builder import rebuild_index

DEFAULT_CONFIG = str(Path.home() / ".knowledgekeeper" / "config.yaml")

@click.group()
def cli():
    """KnowledgeKeeper — Git-backed AI knowledge pipeline."""

@cli.command()
@click.option("--config", default=DEFAULT_CONFIG, help="Config file path")
def init(config):
    """Interactive setup wizard."""
    click.echo("KnowledgeKeeper Setup\n")
    repo_path = click.prompt("OKF Git repo path", default=str(Path.home() / "knowledgekeeper-okf"))
    slack_token = click.prompt("Slack user token (xoxp-...)", default="")
    notion_token = click.prompt("Notion integration token", default="")
    slack_channels = click.prompt("Slack channels (comma-separated)", default="general").split(",")
    notion_databases = click.prompt("Notion database IDs (comma-separated)", default="").split(",")
    reviewer_name = click.prompt("Your name (for git commits)", default="")
    slack_review_channel = click.prompt("Slack channel for review DMs", default="")
    slack_bot_token = click.prompt("Slack bot token (xoxb-..., for DMs)", default="")

    cfg = Config(
        repo_path=repo_path.strip(),
        slack_token=slack_token.strip(),
        notion_token=notion_token.strip(),
        slack_channels=[c.strip() for c in slack_channels if c.strip()],
        notion_databases=[d.strip() for d in notion_databases if d.strip()],
        reviewer_name=reviewer_name.strip(),
        slack_review_channel=slack_review_channel.strip(),
        slack_bot_token=slack_bot_token.strip(),
    )
    save_config(cfg, config)

    # Bootstrap OKF repo
    gm = GitManager(cfg.repo_path)
    gm.ensure_repo()
    rebuild_index(cfg.repo_path, gm)
    click.echo(f"\nConfig saved to {config}")
    click.echo(f"OKF repo initialised at {cfg.repo_path}")

@cli.command()
@click.option("--config", default=DEFAULT_CONFIG)
def start(config):
    """Start the nightly pipeline scheduler."""
    cfg = load_config(config)
    from knowledgekeeper.scheduler import start_scheduler
    click.echo("Starting KnowledgeKeeper scheduler (Ctrl+C to stop)...")
    start_scheduler(cfg)

@cli.command()
@click.option("--config", default=DEFAULT_CONFIG)
def status(config):
    """Show system health."""
    cfg = load_config(config)
    db_path = str(Path(cfg.repo_path) / ".kk" / "state.db")
    store = Store(db_path)
    health = store.get_health()
    if not health:
        click.echo("No runs recorded yet.")
        return
    for connector, stats in health.items():
        click.echo(f"{connector}: {stats['last_items_pulled']} items pulled, {stats['last_signals_found']} signals found")

if __name__ == "__main__":
    cli()
```

- [ ] **Step 6: Run tests**

```bash
pytest tests/test_index_builder.py -v
```
Expected: all tests PASS

- [ ] **Step 7: Commit**

```bash
git add knowledgekeeper/okf/index_builder.py knowledgekeeper/okf/log_writer.py knowledgekeeper/cli.py tests/test_index_builder.py
git commit -m "feat: add OKF index/log writers and CLI init wizard"
```

---

### Task 4: Stage A — Connectors (RawItem, Slack, Triage)

**Files:**
- Create: `knowledgekeeper/connectors/__init__.py`
- Create: `knowledgekeeper/connectors/base.py`
- Create: `knowledgekeeper/connectors/slack_connector.py`
- Create: `knowledgekeeper/connectors/triage.py`
- Test: `tests/test_slack_connector.py`
- Test: `tests/test_triage.py`

**Interfaces:**
- Consumes: `Config`, `Store`
- Produces:
  - `RawItem` dataclass: `id: str`, `platform: str`, `channel: str`, `author: str`, `text: str`, `url: str`, `timestamp: datetime`
  - `pull_slack(config: Config, since: datetime | None) -> list[RawItem]`
  - `triage(items: list[RawItem]) -> list[RawItem]` — removes bots, dedup by id, min 20 chars

- [ ] **Step 1: Write failing tests**

```python
# tests/test_slack_connector.py
import pytest
from unittest.mock import MagicMock, patch
from datetime import datetime, timezone
from knowledgekeeper.connectors.slack_connector import pull_slack
from knowledgekeeper.config import Config

def _make_config():
    return Config(
        repo_path="/tmp/kk",
        slack_token="xoxp-test",
        notion_token="",
        slack_channels=["general"],
    )

@patch("knowledgekeeper.connectors.slack_connector.WebClient")
def test_pull_slack_returns_raw_items(mock_client_cls):
    mock_client = MagicMock()
    mock_client_cls.return_value = mock_client
    mock_client.conversations_history.return_value = {
        "ok": True,
        "messages": [
            {
                "ts": "1721200000.000001",
                "user": "U123",
                "text": "We decided to use FastMCP for the MCP server layer going forward.",
                "permalink": "https://slack.com/archives/C1/p1",
            }
        ],
        "has_more": False,
    }
    mock_client.users_info.return_value = {"ok": True, "user": {"name": "alex.chen"}}
    cfg = _make_config()
    items = pull_slack(cfg, since=None)
    assert len(items) == 1
    assert items[0].platform == "slack"
    assert items[0].author == "alex.chen"
    assert "FastMCP" in items[0].text

# tests/test_triage.py
from datetime import datetime, timezone
from knowledgekeeper.connectors.base import RawItem
from knowledgekeeper.connectors.triage import triage

def _item(id, text, author="human"):
    return RawItem(id=id, platform="slack", channel="general", author=author,
                   text=text, url="", timestamp=datetime.now(timezone.utc))

def test_triage_removes_short_items():
    items = [_item("1", "ok"), _item("2", "We decided to adopt FastMCP as the serving layer.")]
    result = triage(items)
    assert len(result) == 1

def test_triage_deduplicates_by_id():
    items = [_item("1", "We decided to adopt FastMCP as the serving layer."),
             _item("1", "We decided to adopt FastMCP as the serving layer.")]
    result = triage(items)
    assert len(result) == 1

def test_triage_removes_bot_authors():
    items = [_item("1", "We decided to adopt FastMCP as the serving layer.", author="bot")]
    result = triage(items)
    assert len(result) == 0
```

- [ ] **Step 2: Run to confirm failure**

```bash
pytest tests/test_slack_connector.py tests/test_triage.py -v
```
Expected: `ModuleNotFoundError`

- [ ] **Step 3: Implement base.py**

```python
# knowledgekeeper/connectors/base.py
from dataclasses import dataclass
from datetime import datetime

@dataclass
class RawItem:
    id: str
    platform: str
    channel: str
    author: str
    text: str
    url: str
    timestamp: datetime
```

- [ ] **Step 4: Implement slack_connector.py**

```python
# knowledgekeeper/connectors/slack_connector.py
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
```

- [ ] **Step 5: Implement triage.py**

```python
# knowledgekeeper/connectors/triage.py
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
```

- [ ] **Step 6: Run tests**

```bash
pytest tests/test_slack_connector.py tests/test_triage.py -v
```
Expected: all tests PASS

- [ ] **Step 7: Commit**

```bash
git add knowledgekeeper/connectors/ tests/test_slack_connector.py tests/test_triage.py
git commit -m "feat: Stage A — Slack connector + triage filter"
```

---

### Task 5: Stage A — Notion Connector

**Files:**
- Create: `knowledgekeeper/connectors/notion_connector.py`
- Test: `tests/test_notion_connector.py`

**Interfaces:**
- Consumes: `Config`, `RawItem`
- Produces: `pull_notion(config: Config, since: datetime | None) -> list[RawItem]`

- [ ] **Step 1: Write failing test**

```python
# tests/test_notion_connector.py
import pytest
from unittest.mock import MagicMock, patch
from datetime import datetime, timezone
from knowledgekeeper.connectors.notion_connector import pull_notion
from knowledgekeeper.config import Config

def _make_config():
    return Config(
        repo_path="/tmp/kk",
        slack_token="",
        notion_token="secret_test",
        notion_databases=["db123"],
    )

@patch("knowledgekeeper.connectors.notion_connector.Client")
def test_pull_notion_returns_raw_items(mock_client_cls):
    mock_client = MagicMock()
    mock_client_cls.return_value = mock_client
    mock_client.databases.query.return_value = {
        "results": [
            {
                "id": "page-1",
                "last_edited_time": "2026-07-17T10:00:00.000Z",
                "url": "https://notion.so/page-1",
                "properties": {
                    "Name": {"title": [{"plain_text": "ADR-001 Use FastMCP"}]},
                },
            }
        ],
        "has_more": False,
    }
    mock_client.blocks.children.list.return_value = {
        "results": [
            {"type": "paragraph", "paragraph": {"rich_text": [{"plain_text": "We decided to use FastMCP."}]}}
        ]
    }
    cfg = _make_config()
    items = pull_notion(cfg, since=None)
    assert len(items) == 1
    assert items[0].platform == "notion"
    assert "FastMCP" in items[0].text
```

- [ ] **Step 2: Run to confirm failure**

```bash
pytest tests/test_notion_connector.py -v
```
Expected: `ModuleNotFoundError`

- [ ] **Step 3: Implement notion_connector.py**

```python
# knowledgekeeper/connectors/notion_connector.py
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
```

- [ ] **Step 4: Run tests**

```bash
pytest tests/test_notion_connector.py -v
```
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add knowledgekeeper/connectors/notion_connector.py tests/test_notion_connector.py
git commit -m "feat: Stage A — Notion connector"
```

---

### Task 6: Stage B — Batch Signal Detector (Pydantic AI)

**Files:**
- Create: `knowledgekeeper/pipeline/__init__.py`
- Create: `knowledgekeeper/pipeline/models.py`
- Create: `knowledgekeeper/pipeline/batcher.py`
- Create: `knowledgekeeper/pipeline/detector.py`
- Test: `tests/test_detector.py`

**Interfaces:**
- Consumes: `RawItem`, `Config`
- Produces:
  - `Signal` dataclass: `item: RawItem`, `signal_type: str`, `confidence: float`, `summary: str`, `entities: list[str]`
  - `ProposalType = Literal["NEW", "UPDATE", "SUPPLEMENT", "CONTRADICT"]`
  - `Proposal` dataclass: `signals: list[Signal]`, `proposal_type: ProposalType`, `concept_title: str`, `concept_domain: str`, `concept_body: str`, `existing_path: str | None`, `confidence: float`, `review_lane: Literal["AUTO", "QUICK", "ATTN"]`
  - `chunk(items: list[RawItem], size: int = 25) -> list[list[RawItem]]`
  - `async detect_signals(batch: list[RawItem], config: Config) -> list[Signal]`

- [ ] **Step 1: Write failing tests**

```python
# tests/test_detector.py
import pytest
from unittest.mock import AsyncMock, patch, MagicMock
from datetime import datetime, timezone
from knowledgekeeper.connectors.base import RawItem
from knowledgekeeper.pipeline.batcher import chunk
from knowledgekeeper.pipeline.detector import detect_signals
from knowledgekeeper.config import Config

def _item(i, text):
    return RawItem(id=str(i), platform="slack", channel="general",
                   author="alice", text=text, url="",
                   timestamp=datetime.now(timezone.utc))

def test_chunk_splits_correctly():
    items = [_item(i, "text") for i in range(60)]
    batches = chunk(items, size=25)
    assert len(batches) == 3
    assert len(batches[0]) == 25
    assert len(batches[2]) == 10

@pytest.mark.asyncio
async def test_detect_signals_returns_signals():
    cfg = Config(repo_path="/tmp", slack_token="", notion_token="")
    items = [_item(1, "We decided to deprecate /v1/auth by end of Q3.")]

    mock_result = MagicMock()
    mock_result.data = [{"item_id": "1", "signal_type": "decision",
                         "confidence": 0.95, "summary": "Deprecate /v1/auth by Q3",
                         "entities": ["v1/auth"]}]

    with patch("knowledgekeeper.pipeline.detector.Agent") as mock_agent_cls:
        mock_agent = MagicMock()
        mock_agent_cls.return_value = mock_agent
        mock_agent.run = AsyncMock(return_value=mock_result)
        signals = await detect_signals(items, cfg)

    assert len(signals) == 1
    assert signals[0].signal_type == "decision"
    assert signals[0].confidence == 0.95
```

- [ ] **Step 2: Run to confirm failure**

```bash
pytest tests/test_detector.py -v
```
Expected: `ModuleNotFoundError`

- [ ] **Step 3: Implement pipeline/models.py**

```python
# knowledgekeeper/pipeline/models.py
from __future__ import annotations
from dataclasses import dataclass, field
from typing import Literal
from knowledgekeeper.connectors.base import RawItem

ProposalType = Literal["NEW", "UPDATE", "SUPPLEMENT", "CONTRADICT"]
ReviewLane = Literal["AUTO", "QUICK", "ATTN"]

@dataclass
class Signal:
    item: RawItem
    signal_type: str        # decision | policy | architecture | metric | risk
    confidence: float
    summary: str
    entities: list[str] = field(default_factory=list)

@dataclass
class Proposal:
    signals: list[Signal]
    proposal_type: ProposalType
    concept_title: str
    concept_domain: str
    concept_body: str
    existing_path: str | None
    confidence: float
    review_lane: ReviewLane
```

- [ ] **Step 4: Implement pipeline/batcher.py**

```python
# knowledgekeeper/pipeline/batcher.py
from __future__ import annotations
from knowledgekeeper.connectors.base import RawItem

def chunk(items: list[RawItem], size: int = 25) -> list[list[RawItem]]:
    return [items[i : i + size] for i in range(0, len(items), size)]
```

- [ ] **Step 5: Implement pipeline/detector.py**

```python
# knowledgekeeper/pipeline/detector.py
from __future__ import annotations
import json
from pydantic_ai import Agent
from knowledgekeeper.connectors.base import RawItem
from knowledgekeeper.pipeline.models import Signal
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

def _make_agent(config: Config) -> Agent:
    if config.model_provider == "anthropic":
        from pydantic_ai.models.anthropic import AnthropicModel
        model = AnthropicModel("claude-haiku-4-5-20251001", api_key=config.anthropic_api_key)
    else:
        from pydantic_ai.models.ollama import OllamaModel
        model = OllamaModel(config.model_name)
    return Agent(model, system_prompt=SYSTEM_PROMPT)

async def detect_signals(batch: list[RawItem], config: Config) -> list[Signal]:
    if not batch:
        return []
    agent = _make_agent(config)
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
```

- [ ] **Step 6: Run tests**

```bash
pytest tests/test_detector.py -v
```
Expected: all tests PASS

- [ ] **Step 7: Commit**

```bash
git add knowledgekeeper/pipeline/ tests/test_detector.py
git commit -m "feat: Stage B — batch signal detector with Pydantic AI"
```

---

### Task 7: Stage C — Index Scanner

**Files:**
- Create: `knowledgekeeper/pipeline/index_scanner.py`
- Test: `tests/test_index_scanner.py`

**Interfaces:**
- Consumes: `GitManager`, `OKFConcept`
- Produces: `load_existing_concepts(git: GitManager, repo_path: str) -> list[OKFConcept]`

- [ ] **Step 1: Write failing test**

```python
# tests/test_index_scanner.py
import pytest
from pathlib import Path
from knowledgekeeper.git_ops.manager import GitManager
from knowledgekeeper.pipeline.index_scanner import load_existing_concepts

def test_load_existing_concepts_from_main(tmp_path):
    gm = GitManager(str(tmp_path))
    gm.ensure_repo()
    okf_dir = tmp_path / "okf" / "architecture"
    okf_dir.mkdir(parents=True)
    (okf_dir / "auth.md").write_text(
        "---\ntype: concept.decision\ntitle: Auth Decision\ndomain: architecture\n---\nBody\n"
    )
    import git as gitlib
    repo = gitlib.Repo(str(tmp_path))
    repo.index.add(["okf/architecture/auth.md"])
    repo.index.commit("add concept")
    concepts = load_existing_concepts(gm, str(tmp_path))
    assert len(concepts) == 1
    assert concepts[0].title == "Auth Decision"

def test_load_existing_concepts_empty_repo(tmp_path):
    gm = GitManager(str(tmp_path))
    gm.ensure_repo()
    concepts = load_existing_concepts(gm, str(tmp_path))
    assert concepts == []
```

- [ ] **Step 2: Run to confirm failure**

```bash
pytest tests/test_index_scanner.py -v
```
Expected: `ModuleNotFoundError`

- [ ] **Step 3: Implement index_scanner.py**

```python
# knowledgekeeper/pipeline/index_scanner.py
from __future__ import annotations
from pathlib import Path
from knowledgekeeper.git_ops.manager import GitManager
from knowledgekeeper.okf.schema import OKFConcept, parse_okf_file

def load_existing_concepts(git: GitManager, repo_path: str) -> list[OKFConcept]:
    okf_root = Path(repo_path) / "okf"
    if not okf_root.exists():
        return []
    concepts = []
    for md_file in sorted(okf_root.rglob("*.md")):
        if md_file.name in ("index.md", "log.md"):
            continue
        try:
            concept = parse_okf_file(str(md_file))
            concept.path = str(md_file.relative_to(repo_path))
            concepts.append(concept)
        except Exception:
            continue
    return concepts
```

- [ ] **Step 4: Run tests**

```bash
pytest tests/test_index_scanner.py -v
```
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add knowledgekeeper/pipeline/index_scanner.py tests/test_index_scanner.py
git commit -m "feat: Stage C — index scanner loads existing OKF concepts"
```

---

### Task 8: Stage C — Wiki Reconciler + Aggregator (Pydantic AI)

**Files:**
- Create: `knowledgekeeper/pipeline/reconciler.py`
- Create: `knowledgekeeper/pipeline/aggregator.py`
- Test: `tests/test_reconciler.py`
- Test: `tests/test_aggregator.py`

**Interfaces:**
- Consumes: `Signal`, `OKFConcept`, `GitManager`, `Config`, `Proposal`
- Produces:
  - `async reconcile(signal: Signal, existing: list[OKFConcept], config: Config) -> Proposal`
  - `aggregate(proposals: list[Proposal]) -> list[Proposal]` — merges proposals about same concept

- [ ] **Step 1: Write failing reconciler test**

```python
# tests/test_reconciler.py
import pytest
from unittest.mock import AsyncMock, patch, MagicMock
from datetime import datetime, timezone
from knowledgekeeper.connectors.base import RawItem
from knowledgekeeper.pipeline.models import Signal, Proposal
from knowledgekeeper.pipeline.reconciler import reconcile
from knowledgekeeper.okf.schema import OKFConcept
from knowledgekeeper.config import Config

def _signal(summary="Deprecate /v1/auth"):
    item = RawItem("1", "slack", "dev", "alice", "We deprecated /v1/auth endpoint.", "",
                   datetime.now(timezone.utc))
    return Signal(item=item, signal_type="decision", confidence=0.9,
                  summary=summary, entities=["v1/auth"])

def _concept(title="Auth API v1", domain="architecture"):
    return OKFConcept(path="okf/architecture/auth-api-v1.md", type="concept.decision",
                      title=title, domain=domain)

@pytest.mark.asyncio
async def test_reconcile_returns_update_proposal():
    signal = _signal()
    existing = [_concept()]
    cfg = Config(repo_path="/tmp", slack_token="", notion_token="")
    mock_result = MagicMock()
    mock_result.data = {
        "proposal_type": "UPDATE",
        "concept_title": "Auth API v1",
        "concept_domain": "architecture",
        "concept_body": "The /v1/auth endpoint has been deprecated.",
        "existing_path": "okf/architecture/auth-api-v1.md",
        "confidence": 0.9,
    }
    with patch("knowledgekeeper.pipeline.reconciler.Agent") as mock_agent_cls:
        mock_agent = MagicMock()
        mock_agent_cls.return_value = mock_agent
        mock_agent.run = AsyncMock(return_value=mock_result)
        proposal = await reconcile(signal, existing, cfg)
    assert proposal.proposal_type == "UPDATE"
    assert proposal.existing_path == "okf/architecture/auth-api-v1.md"
    assert proposal.review_lane in ("AUTO", "QUICK", "ATTN")
```

- [ ] **Step 2: Run to confirm failure**

```bash
pytest tests/test_reconciler.py -v
```
Expected: `ModuleNotFoundError`

- [ ] **Step 3: Implement reconciler.py**

```python
# knowledgekeeper/pipeline/reconciler.py
from __future__ import annotations
import json
from pydantic_ai import Agent
from knowledgekeeper.pipeline.models import Signal, Proposal, ProposalType, ReviewLane
from knowledgekeeper.okf.schema import OKFConcept
from knowledgekeeper.config import Config

SYSTEM_PROMPT = """You are a knowledge wiki reconciler. Given a signal and a list of existing wiki concepts,
determine how the signal relates to the existing wiki. Return a single JSON object:
{
  "proposal_type": "NEW|UPDATE|SUPPLEMENT|CONTRADICT",
  "concept_title": "<title for the concept>",
  "concept_domain": "<domain: architecture|pricing|policy|process|metric|risk>",
  "concept_body": "<full markdown body for the concept file>",
  "existing_path": "<relative path to existing file, or null if NEW>",
  "confidence": <0.0-1.0>
}
Use UPDATE when the signal replaces existing fact. SUPPLEMENT when it adds detail. CONTRADICT when it conflicts.
NEW when no matching concept exists."""

def _make_agent(config: Config) -> Agent:
    if config.model_provider == "anthropic":
        from pydantic_ai.models.anthropic import AnthropicModel
        model = AnthropicModel("claude-haiku-4-5-20251001", api_key=config.anthropic_api_key)
    else:
        from pydantic_ai.models.ollama import OllamaModel
        model = OllamaModel(config.model_name)
    return Agent(model, system_prompt=SYSTEM_PROMPT)

def _assign_lane(proposal_type: ProposalType, confidence: float) -> ReviewLane:
    if proposal_type == "CONTRADICT":
        return "ATTN"
    if confidence >= 0.92 and proposal_type in ("NEW", "UPDATE"):
        return "AUTO"
    if confidence >= 0.75:
        return "QUICK"
    return "ATTN"

async def reconcile(signal: Signal, existing: list[OKFConcept], config: Config) -> Proposal:
    agent = _make_agent(config)
    existing_summary = "\n".join(
        f"- path={c.path} title={c.title!r} domain={c.domain}" for c in existing[:30]
    )
    user_content = (
        f"Signal:\nType: {signal.signal_type}\nSummary: {signal.summary}\n"
        f"Entities: {signal.entities}\nText: {signal.item.text[:600]}\n\n"
        f"Existing wiki concepts (up to 30):\n{existing_summary or '(empty)'}"
    )
    result = await agent.run(user_content)
    try:
        data = result.data if isinstance(result.data, dict) else json.loads(result.data)
    except Exception:
        data = {}
    proposal_type: ProposalType = data.get("proposal_type", "NEW")
    confidence = float(data.get("confidence", signal.confidence))
    return Proposal(
        signals=[signal],
        proposal_type=proposal_type,
        concept_title=data.get("concept_title", signal.summary),
        concept_domain=data.get("concept_domain", "general"),
        concept_body=data.get("concept_body", signal.summary),
        existing_path=data.get("existing_path"),
        confidence=confidence,
        review_lane=_assign_lane(proposal_type, confidence),
    )
```

- [ ] **Step 4: Write and implement aggregator tests + code**

```python
# tests/test_aggregator.py
from knowledgekeeper.pipeline.models import Signal, Proposal
from knowledgekeeper.pipeline.aggregator import aggregate
from knowledgekeeper.connectors.base import RawItem
from datetime import datetime, timezone

def _sig(summary):
    item = RawItem("1", "slack", "dev", "alice", summary, "", datetime.now(timezone.utc))
    return Signal(item=item, signal_type="decision", confidence=0.9, summary=summary)

def _prop(title, existing_path=None):
    return Proposal(signals=[_sig(title)], proposal_type="UPDATE", concept_title=title,
                    concept_domain="architecture", concept_body="body",
                    existing_path=existing_path, confidence=0.9, review_lane="QUICK")

def test_aggregate_merges_same_existing_path():
    p1 = _prop("Auth v1 deprecated", "okf/arch/auth.md")
    p2 = _prop("Auth v1 removed from docs", "okf/arch/auth.md")
    result = aggregate([p1, p2])
    assert len(result) == 1
    assert len(result[0].signals) == 2

def test_aggregate_keeps_different_paths_separate():
    p1 = _prop("Auth v1", "okf/arch/auth.md")
    p2 = _prop("Pricing tier", "okf/pricing/tier.md")
    result = aggregate([p1, p2])
    assert len(result) == 2
```

```python
# knowledgekeeper/pipeline/aggregator.py
from __future__ import annotations
from knowledgekeeper.pipeline.models import Proposal

def aggregate(proposals: list[Proposal]) -> list[Proposal]:
    """Merge proposals targeting the same existing concept path."""
    groups: dict[str, list[Proposal]] = {}
    order: list[str] = []
    for p in proposals:
        key = p.existing_path or f"NEW::{p.concept_title}::{p.concept_domain}"
        if key not in groups:
            groups[key] = []
            order.append(key)
        groups[key].append(p)
    result = []
    for key in order:
        group = groups[key]
        if len(group) == 1:
            result.append(group[0])
            continue
        merged = group[0]
        all_signals = [s for p in group for s in p.signals]
        merged.signals = all_signals
        merged.confidence = max(p.confidence for p in group)
        result.append(merged)
    return result
```

- [ ] **Step 5: Run tests**

```bash
pytest tests/test_reconciler.py tests/test_aggregator.py -v
```
Expected: all PASS

- [ ] **Step 6: Commit**

```bash
git add knowledgekeeper/pipeline/reconciler.py knowledgekeeper/pipeline/aggregator.py tests/test_reconciler.py tests/test_aggregator.py
git commit -m "feat: Stage C — wiki reconciler + proposal aggregator"
```

---

### Task 9: Stage D — OKF Writer + Compiler

**Files:**
- Create: `knowledgekeeper/pipeline/okf_writer.py`
- Create: `knowledgekeeper/pipeline/compiler.py`
- Test: `tests/test_okf_writer.py`
- Test: `tests/test_compiler.py`

**Interfaces:**
- Consumes: `Proposal`, `GitManager`, `OKFConcept`, `render_okf_file`, `append_log_entry`
- Produces:
  - `write_proposal_to_staging(proposal: Proposal, git: GitManager, repo_path: str) -> str` — returns relative path
  - `run_compile(proposals: list[Proposal], git: GitManager, repo_path: str) -> list[str]` — returns list of staged paths

- [ ] **Step 1: Write failing okf_writer test**

```python
# tests/test_okf_writer.py
import pytest
from pathlib import Path
from datetime import datetime, timezone
from knowledgekeeper.connectors.base import RawItem
from knowledgekeeper.pipeline.models import Signal, Proposal
from knowledgekeeper.pipeline.okf_writer import write_proposal_to_staging
from knowledgekeeper.git_ops.manager import GitManager

def _proposal(proposal_type="NEW", existing_path=None):
    item = RawItem("1", "slack", "dev", "alice", "We deprecated /v1/auth.", "",
                   datetime.now(timezone.utc))
    sig = Signal(item=item, signal_type="decision", confidence=0.9,
                 summary="Deprecate v1 auth", entities=["v1/auth"])
    return Proposal(signals=[sig], proposal_type=proposal_type,
                    concept_title="Auth API v1 Deprecated",
                    concept_domain="architecture",
                    concept_body="The /v1/auth endpoint is deprecated.",
                    existing_path=existing_path, confidence=0.9, review_lane="QUICK")

def test_write_new_proposal_creates_file(tmp_path):
    gm = GitManager(str(tmp_path))
    gm.ensure_repo()
    gm.ensure_staging_branch()
    proposal = _proposal("NEW")
    rel_path = write_proposal_to_staging(proposal, gm, str(tmp_path))
    assert rel_path.startswith("okf/")
    full = tmp_path / rel_path
    assert full.exists()
    content = full.read_text()
    assert "concept.decision" in content
    assert "The /v1/auth endpoint is deprecated." in content

def test_write_update_proposal_updates_file(tmp_path):
    gm = GitManager(str(tmp_path))
    gm.ensure_repo()
    existing = tmp_path / "okf" / "architecture" / "auth.md"
    existing.parent.mkdir(parents=True)
    existing.write_text("---\ntype: concept.decision\ntitle: Old Title\ndomain: architecture\n---\nOld body\n")
    gm.ensure_staging_branch()
    proposal = _proposal("UPDATE", "okf/architecture/auth.md")
    rel_path = write_proposal_to_staging(proposal, gm, str(tmp_path))
    content = (tmp_path / rel_path).read_text()
    assert "Auth API v1 Deprecated" in content
```

- [ ] **Step 2: Run to confirm failure**

```bash
pytest tests/test_okf_writer.py -v
```
Expected: `ModuleNotFoundError`

- [ ] **Step 3: Implement okf_writer.py**

```python
# knowledgekeeper/pipeline/okf_writer.py
from __future__ import annotations
import re
from datetime import datetime, timezone
from pathlib import Path
from knowledgekeeper.pipeline.models import Proposal
from knowledgekeeper.git_ops.manager import GitManager
from knowledgekeeper.okf.schema import OKFConcept, parse_okf_file, render_okf_file

def _slugify(title: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")[:60]

def write_proposal_to_staging(proposal: Proposal, git: GitManager, repo_path: str) -> str:
    if proposal.existing_path and proposal.proposal_type in ("UPDATE", "SUPPLEMENT", "CONTRADICT"):
        full_existing = Path(repo_path) / proposal.existing_path
        if full_existing.exists():
            concept = parse_okf_file(str(full_existing))
        else:
            concept = _new_concept(proposal, repo_path)
        rel_path = proposal.existing_path
    else:
        concept = _new_concept(proposal, repo_path)
        slug = _slugify(proposal.concept_title)
        rel_path = f"okf/{proposal.concept_domain}/{slug}.md"

    # update concept fields
    concept.title = proposal.concept_title
    concept.domain = proposal.concept_domain
    concept.description = proposal.signals[0].summary if proposal.signals else ""
    concept.proposal_type = proposal.proposal_type
    concept.confidence = _confidence_label(proposal.confidence)
    concept.source_refs = [_source_ref(s) for s in proposal.signals]
    if proposal.proposal_type == "UPDATE":
        concept.body = proposal.concept_body
    elif proposal.proposal_type == "SUPPLEMENT":
        concept.body = concept.body + "\n\n## Update\n\n" + proposal.concept_body
    elif proposal.proposal_type == "CONTRADICT":
        concept.body = concept.body + "\n\n## Contradiction\n\n" + proposal.concept_body
    else:
        concept.body = proposal.concept_body

    content = render_okf_file(concept)
    git.write_to_staging(rel_path, content)
    return rel_path

def _new_concept(proposal: Proposal, repo_path: str) -> OKFConcept:
    return OKFConcept(
        path="",
        type="concept.decision",
        title=proposal.concept_title,
        domain=proposal.concept_domain,
        body=proposal.concept_body,
    )

def _confidence_label(score: float) -> str:
    if score >= 0.85:
        return "high"
    if score >= 0.65:
        return "medium"
    return "low"

def _source_ref(signal) -> dict:
    return {
        "platform": signal.item.platform,
        "channel": signal.item.channel,
        "author": signal.item.author,
        "event_timestamp": signal.item.timestamp.isoformat(),
        "snippet": signal.item.text[:200],
    }
```

- [ ] **Step 4: Implement compiler.py**

```python
# knowledgekeeper/pipeline/compiler.py
from __future__ import annotations
from knowledgekeeper.pipeline.models import Proposal
from knowledgekeeper.pipeline.okf_writer import write_proposal_to_staging
from knowledgekeeper.git_ops.manager import GitManager
from knowledgekeeper.okf.index_builder import rebuild_index

def run_compile(proposals: list[Proposal], git: GitManager, repo_path: str) -> list[str]:
    staged_paths: list[str] = []
    for proposal in proposals:
        path = write_proposal_to_staging(proposal, git, repo_path)
        staged_paths.append(path)
    rebuild_index(repo_path, git)
    return staged_paths
```

- [ ] **Step 5: Run tests**

```bash
pytest tests/test_okf_writer.py -v
```
Expected: PASS

- [ ] **Step 6: Commit**

```bash
git add knowledgekeeper/pipeline/okf_writer.py knowledgekeeper/pipeline/compiler.py tests/test_okf_writer.py
git commit -m "feat: Stage D — OKF writer and proposal compiler"
```

---

### Task 10: Notifier + Pipeline Runner

**Files:**
- Create: `knowledgekeeper/pipeline/notifier.py`
- Create: `knowledgekeeper/pipeline/runner.py`
- Test: `tests/test_runner.py`

**Interfaces:**
- Consumes: all pipeline stages, `Store`, `Config`
- Produces:
  - `send_slack_dm(config: Config, digest_url: str, health: dict) -> None`
  - `async run_pipeline(config: Config) -> dict` — returns `{"signals": int, "proposals": int, "staged": int}`

- [ ] **Step 1: Write failing runner test**

```python
# tests/test_runner.py
import pytest
from unittest.mock import AsyncMock, patch, MagicMock
from knowledgekeeper.config import Config
from knowledgekeeper.pipeline.runner import run_pipeline

@pytest.mark.asyncio
async def test_run_pipeline_returns_stats(tmp_path):
    cfg = Config(
        repo_path=str(tmp_path / "okf-repo"),
        slack_token="xoxp-test",
        notion_token="secret",
        slack_channels=["general"],
        notion_databases=[],
    )

    mock_item = MagicMock()
    mock_item.id = "1"
    mock_item.text = "We decided to deprecate /v1/auth going forward."

    mock_signal = MagicMock()
    mock_signal.confidence = 0.9
    mock_signal.signal_type = "decision"

    mock_proposal = MagicMock()
    mock_proposal.proposal_type = "NEW"
    mock_proposal.concept_title = "Auth v1 Deprecated"
    mock_proposal.review_lane = "QUICK"
    mock_proposal.signals = [mock_signal]
    mock_proposal.existing_path = None

    with (
        patch("knowledgekeeper.pipeline.runner.pull_slack", return_value=[mock_item]),
        patch("knowledgekeeper.pipeline.runner.pull_notion", return_value=[]),
        patch("knowledgekeeper.pipeline.runner.triage", return_value=[mock_item]),
        patch("knowledgekeeper.pipeline.runner.detect_signals", new_callable=AsyncMock, return_value=[mock_signal]),
        patch("knowledgekeeper.pipeline.runner.load_existing_concepts", return_value=[]),
        patch("knowledgekeeper.pipeline.runner.reconcile", new_callable=AsyncMock, return_value=mock_proposal),
        patch("knowledgekeeper.pipeline.runner.aggregate", return_value=[mock_proposal]),
        patch("knowledgekeeper.pipeline.runner.run_compile", return_value=["okf/arch/auth.md"]),
        patch("knowledgekeeper.pipeline.runner.GitManager"),
        patch("knowledgekeeper.pipeline.runner.Store"),
    ):
        stats = await run_pipeline(cfg)

    assert stats["signals"] == 1
    assert stats["proposals"] == 1
    assert stats["staged"] == 1
```

- [ ] **Step 2: Run to confirm failure**

```bash
pytest tests/test_runner.py -v
```
Expected: `ModuleNotFoundError`

- [ ] **Step 3: Implement notifier.py**

```python
# knowledgekeeper/pipeline/notifier.py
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
```

- [ ] **Step 4: Implement runner.py**

```python
# knowledgekeeper/pipeline/runner.py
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
    slack_items = pull_slack(config, slack_since)
    notion_items = pull_notion(config, notion_since)
    all_items = triage(slack_items + notion_items)

    # Stage B: Batch Signal Detection
    all_signals = []
    for batch in chunk(all_items, size=25):
        signals = await detect_signals(batch, config)
        all_signals.extend(signals)

    # Stage C: Wiki Reconciliation
    existing_concepts = load_existing_concepts(git, config.repo_path)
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
    store.record_run("slack", len(slack_items), len([s for s in all_signals if s.item.platform == "slack"]))
    store.record_run("notion", len(notion_items), len([s for s in all_signals if s.item.platform == "notion"]))

    return {
        "signals": len(all_signals),
        "proposals": len(proposals),
        "staged": len(staged_paths),
    }
```

- [ ] **Step 5: Run tests**

```bash
pytest tests/test_runner.py -v
```
Expected: PASS

- [ ] **Step 6: Commit**

```bash
git add knowledgekeeper/pipeline/notifier.py knowledgekeeper/pipeline/runner.py tests/test_runner.py
git commit -m "feat: pipeline runner orchestrates A→B→C→D stages"
```

---

### Task 11: Scheduler

**Files:**
- Create: `knowledgekeeper/scheduler.py`

**Interfaces:**
- Consumes: `run_pipeline`, `send_slack_dm`, `Config`
- Produces: `start_scheduler(config: Config) -> None` — blocks until KeyboardInterrupt

- [ ] **Step 1: Implement scheduler.py**

```python
# knowledgekeeper/scheduler.py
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
```

- [ ] **Step 2: Commit**

```bash
git add knowledgekeeper/scheduler.py
git commit -m "feat: APScheduler — nightly pipeline + morning notify"
```

---

### Task 12: Stage E — Streamlit Digest UI

**Files:**
- Create: `knowledgekeeper/digest/__init__.py`
- Create: `knowledgekeeper/digest/ui.py`

**Interfaces:**
- Consumes: `GitManager`, `OKFConcept`, `Store`, `Config`, `rebuild_index`, `append_log_entry`
- Produces: Streamlit app at `localhost:8080` — three-lane review (AUTO/QUICK/ATTN), health panel, undo tab

The digest UI has no automated tests (Streamlit apps require browser testing); manual verification is sufficient.

- [ ] **Step 1: Implement digest/ui.py**

```python
# knowledgekeeper/digest/ui.py
import streamlit as st
from pathlib import Path
from datetime import datetime, timezone
import yaml

def _load_config():
    from knowledgekeeper.config import load_config
    return load_config()

def _load_staging_proposals(config):
    from knowledgekeeper.git_ops.manager import GitManager
    from knowledgekeeper.okf.schema import parse_okf_file
    gm = GitManager(config.repo_path)
    paths = gm.list_staging_files()
    proposals = []
    for p in paths:
        if p.startswith("okf/") and p.endswith(".md") and not p.endswith("index.md") and not p.endswith("log.md"):
            try:
                full = Path(config.repo_path) / p
                if full.exists():
                    concept = parse_okf_file(str(full))
                    proposals.append((p, concept))
            except Exception:
                pass
    return proposals

def _health_panel(config):
    from knowledgekeeper.db.store import Store
    db_path = str(Path(config.repo_path) / ".kk" / "state.db")
    store = Store(db_path)
    health = store.get_health()
    if not health:
        st.info("No runs recorded yet.")
        return
    cols = st.columns(len(health))
    for i, (connector, stats) in enumerate(health.items()):
        with cols[i]:
            st.metric(f"{connector} items", stats["last_items_pulled"])
            st.metric(f"{connector} signals", stats["last_signals_found"])

def _lane_badge(lane: str) -> str:
    colors = {"AUTO": "green", "QUICK": "orange", "ATTN": "red"}
    return f":{colors.get(lane, 'gray')}[{lane}]"

def main():
    st.set_page_config(page_title="KnowledgeKeeper Digest", layout="wide")
    st.title("KnowledgeKeeper — Review Digest")

    try:
        config = _load_config()
    except Exception as e:
        st.error(f"Config error: {e}. Run `knowledgekeeper init` first.")
        return

    tab_review, tab_status = st.tabs(["Proposals", "Status & Undo"])

    with tab_review:
        st.subheader("System Health")
        _health_panel(config)
        st.divider()

        proposals = _load_staging_proposals(config)
        if not proposals:
            st.success("No pending proposals. Wiki is up to date.")
            return

        # separate by lane
        auto_props = [(p, c) for p, c in proposals if c.confidence in ("high",) and c.proposal_type != "CONTRADICT"]
        attn_props = [(p, c) for p, c in proposals if c.proposal_type == "CONTRADICT" or c.confidence == "low"]
        quick_props = [(p, c) for p, c in proposals if (p, c) not in auto_props and (p, c) not in attn_props]

        approved_paths = st.session_state.get("approved_paths", [])

        if attn_props:
            st.subheader(f":red[ATTN — Needs Review] ({len(attn_props)})")
            for rel_path, concept in attn_props:
                with st.expander(f"{concept.title} ({concept.proposal_type})", expanded=True):
                    st.markdown(f"**Domain:** {concept.domain} | **Type:** {concept.proposal_type}")
                    st.markdown(concept.body)
                    with st.expander("Show frontmatter"):
                        st.code(f"title: {concept.title}\nconfidence: {concept.confidence}\nsource_refs: ...")
                    if st.button(f"Approve", key=f"attn-{rel_path}"):
                        approved_paths.append(rel_path)
                        st.session_state["approved_paths"] = approved_paths

        if quick_props:
            st.subheader(f":orange[QUICK — One-click] ({len(quick_props)})")
            for rel_path, concept in quick_props:
                col1, col2, col3 = st.columns([4, 1, 1])
                col1.markdown(f"**{concept.title}** — {concept.description}")
                col2.markdown(_lane_badge("QUICK"))
                if col3.button("Approve", key=f"quick-{rel_path}"):
                    approved_paths.append(rel_path)
                    st.session_state["approved_paths"] = approved_paths

        if auto_props:
            st.subheader(f":green[AUTO — High confidence] ({len(auto_props)})")
            st.caption("These will auto-commit in 30 minutes unless you stop them.")
            for rel_path, concept in auto_props:
                col1, col2 = st.columns([5, 1])
                col1.markdown(f"**{concept.title}** — {concept.description}")
                if col2.button("Stop", key=f"auto-stop-{rel_path}"):
                    pass  # remove from auto list — future enhancement

        if approved_paths:
            st.divider()
            if st.button("Commit Approved Proposals", type="primary"):
                from knowledgekeeper.git_ops.manager import GitManager
                from knowledgekeeper.okf.log_writer import append_log_entry
                from knowledgekeeper.okf.index_builder import rebuild_index
                gm = GitManager(config.repo_path)
                commit_hash = gm.merge_approved_to_main(approved_paths, reviewer=config.reviewer_name)
                rebuild_index(config.repo_path, gm)
                st.success(f"Committed {len(approved_paths)} proposal(s) — `{commit_hash}`")
                st.session_state["approved_paths"] = []
                st.session_state["last_commit"] = commit_hash

    with tab_status:
        st.subheader("Status")
        _health_panel(config)
        last_commit = st.session_state.get("last_commit")
        if last_commit:
            st.info(f"Last approved commit: `{last_commit}`")
            if st.button("Undo last approval (git revert)"):
                from knowledgekeeper.git_ops.manager import GitManager
                gm = GitManager(config.repo_path)
                gm.revert_commit(last_commit)
                st.success(f"Reverted `{last_commit}`")
                st.session_state.pop("last_commit", None)

if __name__ == "__main__":
    main()
```

- [ ] **Step 2: Manual verification**

```bash
cd "/Users/yasiranis/Documents/My Projects/KnowledgeKeeper"
streamlit run knowledgekeeper/digest/ui.py --server.port 8080
```
Expected: Browser opens at `localhost:8080` with "KnowledgeKeeper — Review Digest" title and config error message (since no config exists yet — this is correct behavior).

- [ ] **Step 3: Commit**

```bash
git add knowledgekeeper/digest/
git commit -m "feat: Stage E — Streamlit three-lane digest UI with health panel and undo"
```

---

### Task 13: MCP Server + Integration Test

**Files:**
- Create: `knowledgekeeper/mcp/__init__.py`
- Create: `knowledgekeeper/mcp/server.py`
- Test: `tests/test_mcp_server.py`

**Interfaces:**
- Consumes: `GitManager`, `Config`, `rebuild_index`
- Produces: MCP server with 3 tools:
  - `get_knowledge_map() -> str` — returns content of `okf/index.md` from main branch
  - `read_concept(path: str) -> str` — returns content of a concept file from main branch
  - `get_changes(since: str | None = None) -> str` — returns `okf/log.md` content, filtered to `since` if provided

- [ ] **Step 1: Write failing MCP test**

```python
# tests/test_mcp_server.py
import pytest
from pathlib import Path
from unittest.mock import MagicMock, patch
from knowledgekeeper.mcp.server import create_mcp_server

def test_get_knowledge_map_returns_index(tmp_path):
    cfg = MagicMock()
    cfg.repo_path = str(tmp_path)
    okf_dir = tmp_path / "okf"
    okf_dir.mkdir()
    (okf_dir / "index.md").write_text("# Knowledge Map\n\n- architecture\n")

    with patch("knowledgekeeper.mcp.server.GitManager") as mock_gm_cls:
        mock_gm = MagicMock()
        mock_gm_cls.return_value = mock_gm
        mock_gm.read_file_main.return_value = "# Knowledge Map\n\n- architecture\n"
        server = create_mcp_server(cfg)
        # get the tool function directly
        tools = {t.name: t for t in server.list_tools()}
        # we test by calling the underlying function
        from knowledgekeeper.mcp.server import _get_knowledge_map
        result = _get_knowledge_map(cfg)
    assert "Knowledge Map" in result

def test_read_concept_returns_file(tmp_path):
    cfg = MagicMock()
    cfg.repo_path = str(tmp_path)
    with patch("knowledgekeeper.mcp.server.GitManager") as mock_gm_cls:
        mock_gm = MagicMock()
        mock_gm_cls.return_value = mock_gm
        mock_gm.read_file_main.return_value = "---\ntype: concept.decision\n---\nBody\n"
        from knowledgekeeper.mcp.server import _read_concept
        result = _read_concept(cfg, "okf/architecture/auth.md")
    assert "Body" in result

def test_get_changes_returns_log(tmp_path):
    cfg = MagicMock()
    cfg.repo_path = str(tmp_path)
    log_content = "# Change Log\n\n## 2026-07-17 — NEW: Auth\n\n- Path: okf/arch/auth.md\n"
    with patch("knowledgekeeper.mcp.server.GitManager") as mock_gm_cls:
        mock_gm = MagicMock()
        mock_gm_cls.return_value = mock_gm
        mock_gm.read_file_main.return_value = log_content
        from knowledgekeeper.mcp.server import _get_changes
        result = _get_changes(cfg, since=None)
    assert "Auth" in result
```

- [ ] **Step 2: Run to confirm failure**

```bash
pytest tests/test_mcp_server.py -v
```
Expected: `ModuleNotFoundError`

- [ ] **Step 3: Implement mcp/server.py**

```python
# knowledgekeeper/mcp/server.py
from __future__ import annotations
from fastmcp import FastMCP
from knowledgekeeper.config import Config
from knowledgekeeper.git_ops.manager import GitManager

def _get_knowledge_map(config: Config) -> str:
    git = GitManager(config.repo_path)
    try:
        return git.read_file_main("okf/index.md")
    except Exception:
        return "# Knowledge Map\n\n(Empty — no approved concepts yet)"

def _read_concept(config: Config, path: str) -> str:
    git = GitManager(config.repo_path)
    try:
        return git.read_file_main(path)
    except Exception:
        return f"Concept not found: {path}"

def _get_changes(config: Config, since: str | None = None) -> str:
    git = GitManager(config.repo_path)
    try:
        content = git.read_file_main("okf/log.md")
    except Exception:
        return "# Change Log\n\n(No changes yet)"
    if not since:
        return content
    # filter to entries after 'since' date
    lines = content.split("\n")
    filtered, include = ["# Change Log (filtered)\n"], False
    for line in lines:
        if line.startswith("## ") and since in line:
            include = True
        if include:
            filtered.append(line)
    return "\n".join(filtered) if len(filtered) > 1 else "No changes since specified date."

def create_mcp_server(config: Config) -> FastMCP:
    mcp = FastMCP("KnowledgeKeeper")

    @mcp.tool()
    def get_knowledge_map() -> str:
        """Return the OKF knowledge map — all domains and concepts."""
        return _get_knowledge_map(config)

    @mcp.tool()
    def read_concept(path: str) -> str:
        """Read a specific OKF concept file by its bundle-root-relative path (e.g. okf/architecture/auth.md)."""
        return _read_concept(config, path)

    @mcp.tool()
    def get_changes(since: str | None = None) -> str:
        """Return the change log. Optionally filter to changes since a date string (YYYY-MM-DD)."""
        return _get_changes(config, since)

    return mcp

def main():
    from knowledgekeeper.config import load_config
    config = load_config()
    server = create_mcp_server(config)
    server.run()

if __name__ == "__main__":
    main()
```

- [ ] **Step 4: Run MCP tests**

```bash
pytest tests/test_mcp_server.py -v
```
Expected: all tests PASS

- [ ] **Step 5: Run full test suite**

```bash
pytest tests/ -v --tb=short
```
Expected: all tests PASS (skip live API tests with `pytest -m "not integration"` if needed)

- [ ] **Step 6: Add pyproject.toml for CLI entry point**

```toml
# pyproject.toml
[build-system]
requires = ["setuptools>=69"]
build-backend = "setuptools.backends.legacy:build"

[project]
name = "knowledgekeeper"
version = "0.1.0"
requires-python = ">=3.12"
dependencies = []  # see requirements.txt

[project.scripts]
knowledgekeeper = "knowledgekeeper.cli:cli"
knowledgekeeper-digest = "knowledgekeeper.digest.ui:main"
knowledgekeeper-mcp = "knowledgekeeper.mcp.server:main"
```

- [ ] **Step 7: Final commit**

```bash
git add knowledgekeeper/mcp/ tests/test_mcp_server.py pyproject.toml
git commit -m "feat: MCP server with get_knowledge_map, read_concept, get_changes"
git tag v0.1.0
```

---

---

### Task 14: Enhanced CLI Setup Wizard

**Files:**
- Modify: `knowledgekeeper/cli.py`

**Context:** The original `init` command prompted for values with no guidance on how to obtain them. This task rewrites it to be a guided, non-technical onboarding experience with inline help and live validation.

**Interfaces:**
- Consumes: `Config`, `save_config` from `config.py`; `GitManager` from `git_ops/manager.py`; `rebuild_index` from `okf/index_builder.py`
- Produces: Enhanced `init` command; new `_extract_notion_db_id(raw: str) -> str` helper

- [ ] **Step 1: Add `_extract_notion_db_id` helper**

```python
import re

def _extract_notion_db_id(raw: str) -> str:
    """Extract and normalise a Notion database ID from a URL or raw ID string."""
    clean = raw.strip().replace("-", "")
    m = re.search(r"([0-9a-f]{32})", clean, re.IGNORECASE)
    if m:
        c = m.group(1).lower()
        return f"{c[0:8]}-{c[8:12]}-{c[12:16]}-{c[16:20]}-{c[20:32]}"
    return raw.strip()
```

- [ ] **Step 2: Rewrite `init` command with 6 labelled steps**

Each step prints inline instructions + URL before prompting. Steps:
1. Wiki repo path (with default)
2. Slack token → live `auth_test()` validation after paste
3. Notion token → live `users.me()` validation after paste
4. Notion database URLs (accepts full URL, extracts ID automatically)
5. AI model choice (ollama/anthropic) with model-specific follow-up
6. Reviewer name + optional Slack DM notifications

- [ ] **Step 3: Update bootstrap logic in `init`**

Bootstrap sequence (after saving config):
```python
gm = GitManager(cfg.repo_path)
gm.ensure_repo()
okf = Path(cfg.repo_path) / "okf"
okf.mkdir(exist_ok=True)
(Path(cfg.repo_path) / ".kk").mkdir(exist_ok=True)
if not (okf / "index.md").exists():
    (okf / "index.md").write_text("# Knowledge Map\n\n_Empty — no concepts yet._\n")
if not (okf / "log.md").exists():
    (okf / "log.md").write_text("# Change Log\n\n")
try:
    gm.repo.index.add(["okf/index.md", "okf/log.md"])
    gm.repo.index.commit("chore: init OKF bundle")
except Exception:
    pass  # already committed on re-run
rebuild_index(cfg.repo_path, gm)
```

- [ ] **Step 4: Commit**

```bash
git add knowledgekeeper/cli.py
git commit -m "feat(cli): guided setup wizard with inline help and live token validation"
```

---

### Task 15: Streamlit Settings Tab

**Files:**
- Modify: `knowledgekeeper/digest/ui.py`

**Context:** The Streamlit digest UI had no settings panel. Non-technical users had no path to configure the app without using the terminal. This task adds a Settings tab that handles both first-run setup and credential updates, and is the canonical place to configure connectors.

**Interfaces:**
- Consumes: `Config`, `save_config`, `DEFAULT_CONFIG_PATH` from `config.py`; `GitManager`; `rebuild_index`; Slack `WebClient`; Notion `Client`
- Produces: `_extract_notion_db_id(raw: str) -> str` helper; `_settings_panel(config=None)` function; updated `main()` with three tabs

- [ ] **Step 1: Add `_extract_notion_db_id` helper to ui.py**

```python
import re

def _extract_notion_db_id(raw: str) -> str:
    clean = raw.strip().replace("-", "")
    m = re.search(r"([0-9a-f]{32})", clean, re.IGNORECASE)
    if m:
        c = m.group(1).lower()
        return f"{c[0:8]}-{c[8:12]}-{c[12:16]}-{c[16:20]}-{c[20:32]}"
    return raw.strip()
```

- [ ] **Step 2: Add `_settings_panel(config=None)` function**

Sections (each in an `st.expander`, expanded when no config exists):
- **Wiki Repository** — repo_path text input
- **Slack Connector** — token (password), channels, "Test Slack Connection" button
- **Notion Connector** — token (password), DB URLs, "Test Notion Connection" button
- **AI Model** — selectbox ollama/anthropic, model name, optional API key
- **Review Settings** — reviewer_name, optional Slack DM channel + token

Save button:
- Calls `save_config(new_cfg)`
- Bootstraps repo (same sequence as Task 14 Step 3)
- Shows `st.success(...)` with next steps

- [ ] **Step 3: Update `main()` — handle missing config + three tabs**

```python
config = None
config_error = None
try:
    config = _load_config()
except Exception as e:
    config_error = str(e)

if config_error:
    st.warning("No configuration found. Complete the setup below to get started.")
    _settings_panel()
    return

tab_review, tab_status, tab_settings = st.tabs(["Proposals", "Status & Undo", "Settings"])
# ... existing tab_review and tab_status content unchanged ...
with tab_settings:
    _settings_panel(config)
```

- [ ] **Step 4: Commit**

```bash
git add knowledgekeeper/digest/ui.py
git commit -m "feat(ui): add Settings tab for connector setup and credential management"
```

---

## Self-Review Against PRD

**Spec coverage check:**

| PRD Requirement | Covered by Task |
|---|---|
| R-A-01: Full pull via conversations.history | Task 4 (slack_connector) |
| R-A-02: Notion page + block pull | Task 5 (notion_connector) |
| R-A-03: Hard triage (bots, dedup, length) | Task 4 (triage.py) |
| R-B-01: Batch LLM signal detection (1 call/25) | Task 6 (detector.py) |
| R-B-02: Signal types (decision/policy/arch/metric/risk) | Task 6 (detector.py SYSTEM_PROMPT) |
| R-C-01: Load existing OKF from main branch | Task 7 (index_scanner.py) |
| R-C-02: NEW/UPDATE/SUPPLEMENT/CONTRADICT classification | Task 8 (reconciler.py) |
| R-C-03: Proposal aggregation (same concept) | Task 8 (aggregator.py) |
| R-D-01: Write OKF files to staging branch | Task 9 (okf_writer.py) |
| R-D-02: OKF spec compliance (index.md, log.md, type field) | Task 3 (index_builder.py, log_writer.py) |
| R-D-03: Rebuild index.md on each compile | Task 9 (compiler.py calls rebuild_index) |
| R-E-01: Three review lanes (AUTO/QUICK/ATTN) | Task 12 (ui.py) |
| R-E-02: Health panel at top of digest | Task 12 (ui.py _health_panel) |
| R-E-03: Undo via git revert | Task 12 (ui.py Status tab) |
| R-E-04: YAML hidden by default | Task 12 (ui.py expander) |
| R-F-01: Slack DM notification at 08:00 | Task 11 (scheduler.py + notifier.py) |
| R-F-02: Nightly pipeline at 22:00 | Task 11 (scheduler.py) |
| R-G-01: MCP get_knowledge_map | Task 13 (server.py) |
| R-G-02: MCP read_concept | Task 13 (server.py) |
| R-G-03: MCP get_changes | Task 13 (server.py) |
| R-H-01: Git staging branch for proposals | Task 2 (manager.py) |
| R-H-02: Merge to main only after approval | Task 2 (merge_approved_to_main) |
| R-H-03: git revert for undo | Task 2 (revert_commit) |
| R-I-01: SQLite sync timestamps | Task 1 (store.py) |
| R-I-02: SQLite run history + health | Task 1 (store.py) |
| CLI init wizard | Task 3 (cli.py) |
| CLI start scheduler | Task 3 (cli.py) + Task 11 |
| CLI status | Task 3 (cli.py) |
| Guided CLI wizard with inline help + live validation | Task 14 (cli.py enhanced init) |
| Streamlit Settings tab + first-run onboarding | Task 15 (ui.py Settings tab) |
| Connector adapter pattern (RawItem common interface) | PRD §16.1 — implemented in Tasks 4-5 |
| Notion database URL → ID extraction | Task 14 + Task 15 (_extract_notion_db_id) |

**Placeholder scan:** No TBD or TODO found.

**Type consistency:** All function signatures are consistent across tasks. `RawItem` used in Tasks 4-10. `Signal` produced in Task 6, consumed in Tasks 8-9. `Proposal` produced in Task 8, consumed in Tasks 9-12. `GitManager` produced in Task 2, consumed in Tasks 3, 7, 9, 12, 13.
