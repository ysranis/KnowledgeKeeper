# KnowledgeKeeper — Video Demo Kit

This folder contains everything you need to record a compelling product demo.

## What's Inside

| File / Folder | Purpose |
|---|---|
| `SETUP.md` | One-time Slack + Notion connection setup |
| `DEMO_SCRIPT.md` | Full word-for-word video script with camera cues |
| `run_pipeline.py` | Trigger the pipeline manually (no need to wait for nightly cron) |
| `cycle1/MESSAGES.md` | Exact messages to post + what the LLM detects + MD files created |
| `cycle2/MESSAGES.md` | Same for Cycle 2 (updates + new concepts) |
| `cycle3/MESSAGES.md` | Same for Cycle 3 (contradictions + pivots) |

## Demo Story

You are the Head of Platform at **Synapse Labs**, a small AI startup.
Your team makes decisions in Slack and Notion all day.
KnowledgeKeeper automatically turns those conversations into a living, versioned knowledge wiki —
and serves it to your AI coding tools via MCP.

## Three-Cycle Arc

| Cycle | What Happens | Wiki Result |
|---|---|---|
| Cycle 1 | Team posts 5 foundational decisions (DB, auth, cache, pricing, frontend) | 5 NEW wiki entries created |
| Cycle 2 | Team refines decisions (auth tightened, pricing changed, new concepts) | 2 UPDATE + 1 SUPPLEMENT + 2 NEW |
| Cycle 3 | Major pivots — database and frontend replaced | 2 CONTRADICT + 1 SUPPLEMENT + 2 NEW |

## Quick Start (after SETUP.md is done)

```bash
# Terminal 1 — run a pipeline cycle
cd "/Users/yasiranis/Documents/My Projects/KnowledgeKeeper"
source venv/bin/activate
python3 demo/run_pipeline.py

# Terminal 2 — review digest UI
python3 -m streamlit run knowledgekeeper/digest/ui.py --server.port 8080
```

## Recording Order

1. Record SETUP section once (do not re-record)
2. Record Cycle 1 end-to-end
3. Record Cycle 2 end-to-end (pick up from the same wiki repo)
4. Record Cycle 3 end-to-end
5. Record MCP demo (final payoff)
