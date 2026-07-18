#!/usr/bin/env python3
"""
KnowledgeKeeper — Local Happy-Path Test
Run this script to exercise the full pipeline with synthetic data.
No real Slack or Notion credentials required.

Usage:
  python3 scripts/run_test.py

Prerequisites:
  pip3 install -e .              (install the package)
  ollama pull qwen3:4b           (if using Ollama)
  export ANTHROPIC_API_KEY=...   (if using Anthropic Claude)
"""
import sys, os, asyncio, pathlib, shutil
sys.path.insert(0, str(pathlib.Path(__file__).parent.parent))

# ─── CONFIG ───────────────────────────────────────────────────────────────────
WIKI_REPO  = pathlib.Path.home() / "kk-test-wiki"
CONFIG_DIR = pathlib.Path.home() / ".knowledgekeeper"
CONFIG_FILE = CONFIG_DIR / "config.yaml"
DB_PATH    = WIKI_REPO / ".kk" / "state.db"

# ─── SYNTHETIC SOURCE DATA ────────────────────────────────────────────────────
# Simulates what would come from Slack + Notion after triage.
# These represent real engineering-team conversations about architecture decisions.
SYNTHETIC_MESSAGES = [
    {
        "id": "slack-001",
        "platform": "slack",
        "channel": "engineering",
        "author": "alex.chen",
        "text": (
            "Team — we've decided to use FastMCP as our MCP server framework going forward. "
            "Evaluated LangChain MCP and raw JSON-RPC. FastMCP wins on simplicity and "
            "Python-native tooling. ADR to follow."
        ),
        "url": "https://team.slack.com/archives/C001/p001",
    },
    {
        "id": "slack-002",
        "platform": "slack",
        "channel": "engineering",
        "author": "priya.nair",
        "text": (
            "Agreed on GitPython over subprocess for all git operations. "
            "Cleaner API, better error handling, no shell injection risk. "
            "Switching all existing subprocess calls this sprint."
        ),
        "url": "https://team.slack.com/archives/C001/p002",
    },
    {
        "id": "notion-001",
        "platform": "notion",
        "channel": "",
        "author": "alex.chen",
        "text": (
            "Architecture Decision: Pydantic AI chosen for LLM integration layer. "
            "Provides structured JSON extraction with automatic retry and multi-provider "
            "support (Ollama for local dev, Anthropic Claude for production). "
            "Decision approved by platform team 2026-07-10."
        ),
        "url": "https://notion.so/Pydantic-AI-ADR",
    },
    {
        "id": "slack-003",
        "platform": "slack",
        "channel": "product",
        "author": "sarah.okafor",
        "text": (
            "We are deprecating the old keyword-search connector in favour of full-pull. "
            "Recall matters more than precision for knowledge capture. "
            "Costs less than $0.10/day at current volumes."
        ),
        "url": "https://team.slack.com/archives/C002/p003",
    },
    {
        "id": "notion-002",
        "platform": "notion",
        "channel": "",
        "author": "sarah.okafor",
        "text": (
            "OKF Policy: All architecture decisions must be reviewed by at least "
            "one platform engineer before merging to the knowledge wiki. "
            "Review SLA: 48 hours."
        ),
        "url": "https://notion.so/Review-Policy",
    },
]


def banner(title):
    print(f"\n{'='*60}")
    print(f"  {title}")
    print(f"{'='*60}")


def step(msg):
    print(f"  ▶ {msg}")


def ok(msg):
    print(f"  ✓ {msg}")


def fail(msg):
    print(f"  ✗ {msg}")
    sys.exit(1)


# ─── STEP 0: SETUP ───────────────────────────────────────────────────────────
banner("Step 0: Setup")

# Detect LLM provider
model_provider = os.environ.get("KK_MODEL_PROVIDER", "ollama")
anthropic_key  = os.environ.get("ANTHROPIC_API_KEY", "")
if model_provider == "anthropic" and not anthropic_key:
    fail("KK_MODEL_PROVIDER=anthropic but ANTHROPIC_API_KEY is not set.")

step(f"LLM provider: {model_provider}")

# Clean previous test run
if WIKI_REPO.exists():
    step(f"Removing old test wiki at {WIKI_REPO}")
    shutil.rmtree(WIKI_REPO)

WIKI_REPO.mkdir(parents=True)
ok(f"Created fresh wiki repo at {WIKI_REPO}")

# Write config
from knowledgekeeper.config import Config, save_config
CONFIG_DIR.mkdir(exist_ok=True)
cfg = Config(
    repo_path=str(WIKI_REPO),
    slack_token="xoxb-test-not-used",
    notion_token="secret-test-not-used",
    slack_channels=["engineering", "product"],
    notion_databases=["test-db"],
    model_provider=model_provider,
    model_name="qwen3:4b" if model_provider == "ollama" else "claude-haiku-4-5-20251001",
    anthropic_api_key=anthropic_key,
    reviewer_name="Sarah Okafor",
    slack_bot_token="",
    slack_review_channel="",
)
save_config(cfg, str(CONFIG_FILE))
ok(f"Config written to {CONFIG_FILE}")

# Bootstrap OKF git repo
from knowledgekeeper.git_ops.manager import GitManager
gm = GitManager(str(WIKI_REPO))
gm.ensure_repo()
okf = WIKI_REPO / "okf"
okf.mkdir(exist_ok=True)
(okf / "index.md").write_text("# Knowledge Map\n\n_Empty — no concepts yet._\n")
(okf / "log.md").write_text("# Change Log\n\n")
(WIKI_REPO / ".kk").mkdir(exist_ok=True)
gm.repo.index.add(["okf/index.md", "okf/log.md"])
gm.repo.index.commit("chore: init OKF bundle")
ok(f"Git repo initialised on branch: {gm.repo.active_branch.name}")


# ─── STEP 1: STAGE A — TRIAGE ────────────────────────────────────────────────
banner("Step 1: Stage A — Triage")

from datetime import datetime, timezone
from knowledgekeeper.connectors.base import RawItem
from knowledgekeeper.connectors.triage import triage

now = datetime.now(timezone.utc)
raw = [
    RawItem(id=m["id"], platform=m["platform"], channel=m["channel"],
            author=m["author"], text=m["text"], url=m["url"], timestamp=now)
    for m in SYNTHETIC_MESSAGES
]
items = triage(raw)
ok(f"{len(raw)} raw messages → {len(items)} after triage (dedup + length filter)")
for it in items:
    print(f"    [{it.platform}/{it.channel or 'notion'}] {it.text[:65]}...")


# ─── STEP 2: STAGE B — LLM SIGNAL DETECTION ──────────────────────────────────
banner("Step 2: Stage B — LLM Signal Detection")

from knowledgekeeper.pipeline.batcher import chunk
from knowledgekeeper.pipeline.detector import detect_signals

step(f"Sending {len(items)} items to LLM in batches of 25...")
step(f"Using model: {cfg.model_provider}/{cfg.model_name}")

all_signals = []
async def run_detection():
    for batch in chunk(items, size=25):
        signals = await detect_signals(batch, cfg)
        all_signals.extend(signals)

try:
    asyncio.run(run_detection())
    ok(f"Detected {len(all_signals)} signal(s)")
    for s in all_signals:
        print(f"    [{s.signal_type}] {s.summary[:70]} (conf={s.confidence:.2f})")
except Exception as e:
    fail(f"Stage B failed: {e}\n\n"
         f"  If using Ollama: make sure it's running (ollama serve) and qwen3:4b is pulled.\n"
         f"  If using Anthropic: set ANTHROPIC_API_KEY and KK_MODEL_PROVIDER=anthropic.")


# ─── STEP 3: STAGE C — WIKI RECONCILIATION ───────────────────────────────────
banner("Step 3: Stage C — Wiki Reconciliation")

from knowledgekeeper.pipeline.index_scanner import load_existing_concepts
from knowledgekeeper.pipeline.reconciler import reconcile
from knowledgekeeper.pipeline.aggregator import aggregate

existing = load_existing_concepts(gm)
step(f"Existing concepts on main: {len(existing)}")

proposals = []
async def run_reconciliation():
    for signal in all_signals:
        proposal = await reconcile(signal, existing, cfg)
        proposals.append(proposal)

try:
    asyncio.run(run_reconciliation())
    proposals[:] = aggregate(proposals)
    ok(f"{len(proposals)} proposal(s) after reconciliation + aggregation")
    for p in proposals:
        print(f"    [{p.proposal_type}/{p.review_lane}] {p.concept_title} ({p.concept_domain})")
except Exception as e:
    fail(f"Stage C failed: {e}")


# ─── STEP 4: STAGE D — COMPILE TO STAGING ────────────────────────────────────
banner("Step 4: Stage D — Compile to Staging Branch")

from knowledgekeeper.pipeline.compiler import run_compile

staged = run_compile(proposals, gm, str(WIKI_REPO))
ok(f"Staged {len(staged)} file(s) on kk-staging branch:")
for p in staged:
    print(f"    {p}")

staging_files = gm.list_staging_files()
ok(f"Staging branch git tree: {len(staging_files)} file(s) total")


# ─── STEP 5: AUTO-APPROVE ALL (for test) ─────────────────────────────────────
banner("Step 5: Auto-Approve All Proposals (test mode)")

commit_sha = gm.merge_approved_to_main(staged, reviewer="Sarah Okafor")
ok(f"Merged {len(staged)} file(s) to main — commit: {commit_sha}")

from knowledgekeeper.okf.log_writer import append_log_entry
from knowledgekeeper.okf.schema import OKFConcept
from knowledgekeeper.okf.index_builder import rebuild_index

for i, proposal in enumerate(proposals):
    concept = OKFConcept(
        path=staged[i], type="concept.decision",
        title=proposal.concept_title, domain=proposal.concept_domain,
        body=proposal.concept_body, git_commit=commit_sha,
        approved_by="Sarah Okafor",
    )
    append_log_entry(str(WIKI_REPO), concept, proposal.proposal_type)

rebuild_index(str(WIKI_REPO), gm)
to_commit = ["okf/log.md"] + [
    str(f.relative_to(WIKI_REPO))
    for f in (WIKI_REPO / "okf").rglob("index.md") if f.exists()
]
gm.commit_to_main(to_commit, f"chore: update log and index after approval {commit_sha}")
ok("log.md and index.md committed to main")


# ─── STEP 6: MCP VERIFICATION ────────────────────────────────────────────────
banner("Step 6: MCP Server Verification")

from knowledgekeeper.mcp.server import _get_knowledge_map, _read_concept, _get_changes

knowledge_map = _get_knowledge_map(cfg)
ok("get_knowledge_map() — root index:")
print()
print(knowledge_map)

concept_content = _read_concept(cfg, staged[0])
ok(f"read_concept({staged[0]}):")
print()
print(concept_content[:400])
if len(concept_content) > 400:
    print("  ... (truncated)")

changes = _get_changes(cfg)
ok("get_changes() — audit log:")
print()
print(changes[:500])
if len(changes) > 500:
    print("  ... (truncated)")


# ─── DONE ─────────────────────────────────────────────────────────────────────
banner("✅ ALL STAGES PASSED")
print(f"""
What was created:
  Wiki repo:  {WIKI_REPO}
  Config:     {CONFIG_FILE}
  DB:         {DB_PATH}

Next steps:
  1. Open the Streamlit digest UI:
       streamlit run knowledgekeeper/digest/ui.py --server.port 8080

  2. Run the MCP server (for Claude Code / Cursor / Windsurf):
       python3 -m knowledgekeeper.mcp.server

  3. Add this to your Claude Code MCP config (~/.claude/claude_desktop_config.json):
       {{
         "mcpServers": {{
           "knowledgekeeper": {{
             "command": "python3",
             "args": ["-m", "knowledgekeeper.mcp.server"]
           }}
         }}
       }}

  4. Run the full scheduler (nightly at 22:00):
       knowledgekeeper start

  5. Browse your wiki:
       ls {WIKI_REPO}/okf/
""")
