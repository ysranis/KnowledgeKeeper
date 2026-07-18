# KnowledgeKeeper
## The GitOps Context Pipeline for AI-Native Engineering Teams

---

| Field | Value |
|---|---|
| **Version** | 2.0 — Architecture Rebuild |
| **Status** | DRAFT — In Review |
| **Date** | July 2026 |
| **Author** | Yasir (AI PM Portfolio) |
| **Classification** | Public — Portfolio & OSS |
| **Stack** | Python · Pydantic AI · slack-sdk · notion-client · jira · OKF v0.1 · GitPython · FastMCP · Streamlit · APScheduler |
| **Licence** | Apache 2.0 |
| **OKF Spec** | [GoogleCloudPlatform/knowledge-catalog](https://github.com/GoogleCloudPlatform/knowledge-catalog/blob/main/okf/SPEC.md) |

---

## Executive Summary

KnowledgeKeeper is a local-first, open-source GitOps context pipeline that gives AI coding tools — Claude Code, Cursor, Windsurf — accurate, human-approved knowledge about your organisation, structured as an OKF bundle and optimised for precision and cost.

Every night it pulls **everything** your team produced since the last sync from Slack, Notion, and Jira. It runs that corpus through a three-stage AI analysis pipeline: a cheap batch scan identifies what matters, a reconciliation pass maps each signal against your existing knowledge wiki to determine whether it is a new concept or a change to something already known, and a proposal compiler groups the results into a structured review. The next morning, a Slack DM delivers the digest. A reviewer spends under ten minutes approving proposals. Everything approved lands in a Git-native OKF bundle — every fact with a commit hash, a timestamp, and a reviewer's name. The MCP server exposes that bundle to every AI IDE the team uses.

The result: AI tools that give accurate, current, cited answers about your team's decisions — without missing important signals, without creating duplicate wiki entries, and without a review process that burns people out.

---

## 1. The Problem

### 1.1 Pain A — Context Drift: AI Answers Go Stale

AI coding assistants are only as good as the context they receive at runtime. Teams discover this the hard way.

> *"Pull requests per author are up 20% after adopting AI coding tools. But incidents per pull request are up 23.5%, and change failure rates have risen approximately 30%."*
> — [The New Stack, *Context is AI Coding's Real Bottleneck in 2026*](https://thenewstack.io/context-is-ai-codings-real-bottleneck-in-2026/)

The cause is **context drift** — the progressive divergence between the documented context AI tools are operating on and the actual state of the codebase and organisation. Teams first encounter it at the three-to-six month mark: the `.cursorrules` file still references a testing framework the team abandoned in sprint 14. The Notion page Claude Code is reading says the pricing tier is $99/month — it changed to $149 in June. Nobody updated the context file because nobody owns that job.

The productivity gains from AI coding assistants are real. But they are being systematically eroded by stale context. A 19% productivity loss from the context gap has been measured and named. This is not a retrieval problem. It is a maintenance problem.

### 1.2 Pain B — The Governance Void: Nobody Knows What the AI Knows

As AI agents move from suggestion to action — writing code, creating Jira tickets, drafting documentation — a critical question is emerging: *"What exactly does our AI know, and who approved it?"*

Today's answer is: nobody knows. The `.cursorrules` file was written by one engineer in a hurry. The Notion MCP connector dumps raw pages nobody curated. The RAG pipeline was set up six months ago and has never been audited. There is no audit trail, no approval record, no way to roll back if the AI was operating on wrong information.

**82% of IT and data leaders now agree that prompt engineering alone is no longer sufficient to power AI at scale.** Context governance is the gap nobody has filled with a practical, lightweight tool.

### 1.3 Pain C — Token Waste: Raw Context Dumps Are Expensive and Noisy

The naive approach to giving AI tools organisational context is dumping everything into the context window. This has two compounding problems.

**Cost**: Injecting thousands of tokens of raw, unstructured data into every AI session is expensive. Anthropic's prompt caching offers up to 80% cost reduction on repeated context — but only if the context is structured with a stable static prefix. Raw dumps cannot be cached reliably.

**Quality**: Raw Slack exports contain emoji reactions, bot messages, and social chatter alongside the two sentences that contain an architecture decision. The signal-to-noise ratio of raw context dumps degrades AI answer quality significantly.

**Communication through email, chat, and meetings consumes 57–60% of the average knowledge worker's day** (Atlassian, [State of Teams 2026](https://www.atlassian.com/blog/state-of-teams-2026)). Of that, the fraction that constitutes durable organisational knowledge is a small percentage. The rest is noise — and KnowledgeKeeper's job is to find that percentage automatically.

---

## 2. Market Opportunity

### 2.1 The Numbers

| Market | 2026 Value | Forecast | CAGR | Source |
|---|---|---|---|---|
| AI Coding Assistant Tools | $12.8B | $30.1B by 2032 | 27% | [ideaplan.io](https://www.ideaplan.io/blog/ai-coding-assistant-market-share-2026) |
| MCP SDK Downloads | 97M/month | — | 970× in 18 months | [digitalapplied.com](https://www.digitalapplied.com/blog/mcp-97-million-downloads-model-context-protocol-mainstream) |
| Enterprise AI Teams with MCP | 78% of teams | — | — | [mcpmanager.ai](https://mcpmanager.ai/blog/mcp-adoption-statistics/) |
| Knowledge Worker Time Lost | 25% of working day | 2.4B hrs/year (Fortune 500) | — | [Atlassian 2026](https://www.atlassian.com/blog/state-of-teams-2026) |

**70% of engineers now use 2–4 AI coding tools simultaneously** (Augment Code, 2026). Every tool in that stack needs the same organisational context — and today every team manages it separately for each tool, duplicating effort and multiplying drift.

### 2.2 Why Now

Three forces converged in mid-2026:

1. **MCP is the industry standard.** 97M monthly SDK downloads. Supported by Claude Code, Cursor, Windsurf, VS Code, GitHub Copilot, and ChatGPT. Building on MCP is building on established infrastructure.
2. **OKF was just published.** Google Cloud released the Open Knowledge Format (v0.1) on June 12, 2026 under Apache 2.0. KnowledgeKeeper implements OKF as its knowledge representation — an emerging open standard with growing community momentum.
3. **Context drift is a named, documented problem.** The engineering community has identified and quantified it. KnowledgeKeeper is the first open-source tool to solve it with a governance-first, full-coverage architecture.

---

## 3. Target Users & Personas

### Persona 1 — Alex Chen, Senior Platform Engineer (Builder & System Owner)

**Background**: 31 years old. Senior Platform Engineer at a 40-person B2B SaaS startup. Owns internal developer tooling. Uses Claude Code daily.

**The incident**: In a code review last month, Alex noticed Claude had suggested using `/v1/auth` — the endpoint the team deprecated in February. The `.cursorrules` file hadn't been updated after the migration. Three PRs had been reviewed without catching it. One had merged.

**Goal**: Set up a system once, maintain it with minimal ongoing effort, and have every AI tool the team uses automatically receive accurate, current context that nobody has to manually maintain.

**Quote**: *"I've seen Claude reference a deprecated endpoint three times this month. I know exactly why — nobody updated the rules file after the migration. I just don't want that to be my job manually forever."*

**What he needs**: Simple setup under 30 minutes. Git history he can inspect. Works simultaneously with Claude Code and Cursor without separate configuration. System health visibility so he knows when something breaks.

---

### Persona 2 — Sarah Okafor, Head of Product (Daily Reviewer & Human Gate)

**Background**: 34 years old. Head of Product at a 25-person fintech startup. Owns the Notion workspace and the product changelog. Is the de facto human memory of the organisation.

**The incident**: The AI assistant answered a customer query with the old pricing tier. The customer screenshot it and sent it to sales. Sarah had to write a correction email. The AI was reading a Notion page she hadn't updated because she had no system to catch decisions as they happened.

**Goal**: A morning notification that tells her what changed yesterday. A review interface she can action in under 10 minutes. Confidence that what the AI knows was approved by a real person.

**Quote**: *"I'm the human memory of this company and I'm going to burn out if nothing changes. I need a system that's almost as paranoid about capturing decisions as I am — but doesn't require me to be on Slack 24/7 to catch them."*

**What she needs**: A notification that comes to her, not a URL she has to remember. A review UI that shows her the point, not raw YAML. An undo mechanism. No technical knowledge required.

---

### Shared Job-to-be-Done

> *"When a team member asks our AI tool a question about how we work, what we've decided, or what our current architecture looks like — I want the answer to be accurate, and I want to be able to point to who approved that answer and when."*

---

## 4. Competitive Analysis

### 4.1 Landscape

| Tool | Full Coverage | Wiki Reconciliation | Human Gate | Git Audit | MCP | Cost Optimised | Privacy |
|---|---|---|---|---|---|---|---|
| Notion MCP (official) | ❌ Raw pages | ❌ None | ❌ None | ❌ None | ✅ | ❌ Full dump | ✅ |
| Slack MCP (official) | ❌ Raw messages | ❌ None | ❌ None | ❌ None | ✅ | ❌ Full dump | ✅ |
| Cursor Memories | ❌ Session only | ❌ None | ❌ None | ❌ None | ❌ Cursor only | ⚠️ | ⚠️ |
| Custom RAG Pipeline | ⚠️ Manual setup | ❌ None | ❌ None | ❌ None | ❌ Custom | ❌ | ✅ |
| Mem0 | ❌ Conversation memory | ❌ None | ❌ None | ❌ None | ⚠️ Via API | ⚠️ | ❌ Cloud |
| Glean | ✅ 100+ connectors | ❌ Search only | ❌ None | ❌ None | ❌ | ❌ | ❌ Cloud |
| Context7 | ❌ Library docs only | ❌ None | ❌ None | ❌ None | ✅ | ✅ | ✅ |
| **KnowledgeKeeper** | ✅ Full pull since sync | ✅ Signal vs wiki | ✅ Daily review | ✅ Per fact | ✅ OKF+lazy load | ✅ 80% cache | ✅ Local |

### 4.2 Where KnowledgeKeeper Wins

- **Full coverage**: Pulls everything since last sync — no missed decisions because they weren't in a search query
- **Wiki reconciliation**: The only tool that maps new signals against existing knowledge to determine whether a signal is a new concept or a change to something already known
- **Human gate with context**: The only tool where every AI-proposed knowledge update is shown to a human alongside what the wiki currently says, before anything is committed
- **Git audit trail**: Every approved fact has a commit hash, a reviewer name, and a timestamp. Roll back with `git revert`.
- **OKF compliance**: Implements Google Cloud's Open Knowledge Format (v0.1, Apache 2.0, June 2026) — portable, vendor-neutral, AI-consumable
- **Cross-IDE**: One MCP server. Works simultaneously with Claude Code, Cursor, Windsurf, and any MCP-compatible client

### 4.3 Where KnowledgeKeeper Loses (Honest Assessment)

| Dimension | Reality |
|---|---|
| Connector breadth at launch | v1 ships with 3 connectors (Slack, Notion, Jira). Glean has 100+. |
| Zero-setup for individuals | Cursor Memories requires no setup. KnowledgeKeeper requires 20–30 minutes. Worth it for teams; too much friction for individuals. |
| Real-time updates | By design, KnowledgeKeeper is nightly batch. Mem0 and Zep update in real-time. For org-level knowledge (decisions, policies), 24-hour latency is acceptable. For ephemeral conversation context, it is not. |
| Production maturity | Glean and Mem0 are enterprise-grade with SLAs. KnowledgeKeeper is v0 open-source. |
| No multimodal | Text only. Audio transcripts, images, and video are out of scope for v1. |

### 4.4 The Unoccupied Position

No tool in the market combines: full-coverage nightly pull + AI signal detection + wiki reconciliation + human governance gate + Git audit trail + OKF-structured MCP serving in a single open-source package. KnowledgeKeeper occupies that position.

---

## 5. Solution Design

### 5.1 OKF: The Knowledge Representation Layer

KnowledgeKeeper implements **Google Cloud's Open Knowledge Format (OKF v0.1)** as its knowledge representation. Understanding OKF correctly is fundamental to the product's design.

**What OKF actually is** ([spec](https://github.com/GoogleCloudPlatform/knowledge-catalog/blob/main/okf/SPEC.md)): a directory of Markdown files with YAML frontmatter. That's it. No SDK. No database. No runtime dependency. Any text editor can read it. Any git repo can host it. Any AI model can ingest it verbatim.

**The only required field** in every OKF concept file is `type`. Everything else is convention.

**Key OKF files** (per Google's spec):
- `index.md` at each directory level — human and AI navigation entry point, enabling **progressive disclosure** (AI reads the map before reading the territory, keeping context windows lean)
- `log.md` at the bundle root — chronological history of all changes, newest first
- Individual concept files — one per piece of knowledge

**Cross-linking** uses standard Markdown links, paths relative to bundle root: `[label](/okf/architecture/auth_endpoint_v2.md)`

**The `resource` field** is a URI identifying the real asset a concept describes (e.g. the actual API endpoint, the Jira project URL, the Notion page URL). Used for tangible assets, absent for abstract concepts.

**Google's core best practice**: *"Keep it true, not big. A small bundle that is current beats a large one that is half stale. Manage it like code: keep the bundle in version control, review changes in pull requests, and the history is part of the value."*

KnowledgeKeeper automates the keeping-it-current part. The human gate is the review-changes-in-pull-requests equivalent.

### 5.2 The OKF Bundle Structure

```
okf-repo/
├── index.md                      ← ROOT: human + AI entry point
├── log.md                        ← CHRONOLOGICAL: all approved changes
│
└── okf/
    ├── architecture/
    │   ├── index.md              ← DOMAIN INDEX: lists all architecture concepts
    │   ├── auth_endpoint_v2.md
    │   └── database_strategy.md
    ├── product/
    │   ├── index.md
    │   ├── pricing_growth_tier.md
    │   └── launch_criteria_q3.md
    ├── operations/
    │   ├── index.md
    │   └── deployment_runbook.md
    └── team/
        ├── index.md
        └── ownership_map.md
```

**Root `index.md`** (the MCP server's first response):

```markdown
# KnowledgeKeeper · Team Knowledge Bundle

Last updated: 2026-07-17  ·  Approved by: sarah.okafor  ·  14 concepts

## Architecture  (5 concepts)
- [Auth Endpoint Migration v1→v2](/okf/architecture/auth_endpoint_v2.md) — deprecated Jul 2026
- [Database Strategy](/okf/architecture/database_strategy.md) — PostgreSQL decision Jul 2026
- → [View all](/okf/architecture/index.md)

## Product  (4 concepts)
- [Growth Tier Pricing](/okf/product/pricing_growth_tier.md) — $149/mo since Jun 2026
- [Q3 Launch Criteria](/okf/product/launch_criteria_q3.md)
- → [View all](/okf/product/index.md)

## Operations  (3 concepts)
- [Deployment Runbook](/okf/operations/deployment_runbook.md)
- → [View all](/okf/operations/index.md)

## Team  (2 concepts)
- [Ownership Map](/okf/team/ownership_map.md)
- → [View all](/okf/team/index.md)
```

**`log.md`** (audit trail + MCP-queryable history):

```markdown
# Change Log

## 2026-07-17  ·  sarah.okafor  ·  commit a3f8c2d

### Added
- `/okf/architecture/auth_endpoint_v2.md` — v1/auth deprecated (Slack #dev-infra, alex.chen)

### Updated
- `/okf/product/pricing_growth_tier.md` — Price $99→$149 (Slack #product + Notion: Q2 Review)

### Rejected
- sprint_15_launch_date — ambiguous phrasing, deferred for confirmation

---

## 2026-07-16  ·  yasir.anis  ·  commit b7d4a91
...
```

### 5.3 OKF Concept Frontmatter Schema

```yaml
---
# ── OKF Standard Fields ────────────────────────────────────────
type: concept.architecture       # REQUIRED. Only required field per OKF spec.
title: "Auth Endpoint Migration — v1/auth deprecated, migrate to v2/auth-secure"
description: "The /v1/auth endpoint is deprecated as of 17 Jul 2026. All clients must use /v2/auth-secure."
resource: "https://api.internal/v2/auth-secure"   # URI of the real asset (omit for abstract concepts)
tags: [authentication, api, deprecation, breaking-change]
timestamp: 2026-07-17T16:30:00Z

# ── KnowledgeKeeper Governance Fields (OKF extension) ──────────
domain: architecture             # architecture | product | operations | team
confidence: high                 # high | medium (low never reaches production)
source_refs:
  - platform: Slack
    channel: "#dev-infra"
    author: alex.chen
    event_timestamp: "2026-07-17T14:10:00Z"
    snippet: "Heads up — deprecating /v1/auth by Friday. Use /v2/auth-secure."
  - platform: Notion
    page_title: "API Gateway Route Mapping"
    resource: "https://notion.so/..."
    updated_at: "2026-07-17T15:45:00Z"
approved_by: sarah.okafor
approved_at: 2026-07-17T09:02:00Z
git_commit: a3f8c2d
proposal_type: NEW               # NEW | UPDATE | SUPPLEMENT | CONTRADICT (set at review time)
supersedes: null                 # concept id this replaces (if UPDATE)
superseded_by: null              # set when this concept is later superseded
---

# Auth Endpoint Migration — v1/auth → v2/auth-secure

The legacy endpoint `/v1/auth` is officially deprecated as of 17 July 2026.
All client integrations must use `/v2/auth-secure` before end of business Friday 19 July 2026.

## What Changed
- `/v1/auth` returns `410 Gone` after 19 July 2026
- Replacement: `/v2/auth-secure` (RS256 JWT — upgraded from HS256)
- Gateway config already deployed

## Migration Checklist
- [ ] Update `AUTH_ENDPOINT` env var in all services
- [ ] Verify JWT format compatibility (RS256 not HS256)
- [ ] Update integration tests

## Related
- [API Gateway Route Mapping](/okf/architecture/api_gateway_routes.md)
- [Cryptographic Handshake Spec](/okf/architecture/crypto_handshake.md)
```

### 5.4 The Four-Stage Pipeline (Architecture Overview)

```
┌─────────────────────────────────────────────────────────────────────┐
│  STAGE A — FULL PULL + HARD TRIAGE                                  │
│  Pure Python · Zero LLM cost · Runs at 22:00 nightly               │
│                                                                     │
│  Slack:  channels.history() on ALL configured channels since        │
│          last_sync. No keyword filtering — everything comes in.     │
│  Notion: All pages where last_edited_time > last_sync              │
│  Jira:   All issues where updated > last_sync (JQL)               │
│                                                                     │
│  Hard discard (microseconds):                                       │
│  • Slack: bots, <10 words, emoji-only, join/leave system events    │
│  • Notion: archived, no body, zero-edit template pages             │
│  • Jira: auto-system comments, zero-text field-only updates        │
│                                                                     │
│  Volume reduction: ~50-60% discarded                               │
└──────────────────────────────┬──────────────────────────────────────┘
                               │ Raw corpus (cleaned)
                               ▼
┌─────────────────────────────────────────────────────────────────────┐
│  STAGE B — BATCH SIGNAL DETECTION                                   │
│  1 LLM call per 25 items · ~$0.02 total daily run (Haiku)          │
│                                                                     │
│  Items chunked into batches of 25.                                  │
│  One LLM call per batch:                                            │
│  "Here are 25 messages from your team. Identify which ones         │
│   represent a decision, policy change, architecture choice,        │
│   process update, or significant project status change.            │
│   Return the indices and a one-line reason for each."              │
│                                                                     │
│  Volume reduction: ~80-90% discarded                               │
│  Output: Signal list — the actual decisions in the corpus          │
└──────────────────────────────┬──────────────────────────────────────┘
                               │ Signals only (~10-20 items)
                               ▼
┌─────────────────────────────────────────────────────────────────────┐
│  STAGE C — WIKI RECONCILIATION                                      │
│  1 LLM call per signal · Full context awareness                    │
│                                                                     │
│  For each signal:                                                   │
│  1. Semantic match against existing index.md entries               │
│  2. Load top 1-3 potentially related existing OKF files            │
│  3. LLM determines relationship type:                              │
│                                                                     │
│     NEW ────── No existing concept matches → draft full OKF file  │
│     UPDATE ─── Signal changes a value in existing concept          │
│                → generate diff: old value vs proposed new value    │
│     SUPPLEMENT  Signal adds detail to existing concept             │
│                → generate exact paragraph/section to append        │
│     CONTRADICT  Signal conflicts with existing concept             │
│                → surface both versions, human must adjudicate      │
│                                                                     │
│  4. LLM generates the specific proposal for human review           │
│  Output: Structured proposals with existing wiki context attached  │
└──────────────────────────────┬──────────────────────────────────────┘
                               │ Proposals (not raw signals)
                               ▼
┌─────────────────────────────────────────────────────────────────────┐
│  STAGE D — PROPOSAL COMPILER                                        │
│  Pure Python · No LLM                                              │
│                                                                     │
│  • Aggregate: multiple signals about same topic → one proposal     │
│  • Assign review lane:                                             │
│      AUTO   confidence ≥ 0.92 + corroborated + UPDATE only        │
│      QUICK  confidence 0.75-0.91 or NEW concepts                   │
│      ATTN   CONTRADICT, confidence < 0.75, or ambiguous            │
│  • Write proposed OKF changes to knowledge-staging branch          │
│  • Update log.md on staging with pending proposals                 │
│  • Send Slack DM notification to reviewer                          │
└──────────────────────────────┬──────────────────────────────────────┘
                               │ Slack DM sent to reviewer
                               ▼
┌─────────────────────────────────────────────────────────────────────┐
│  STAGE E — HUMAN REVIEW DIGEST                                      │
│  Streamlit UI · Three-lane design · Target: under 10 minutes       │
│                                                                     │
│  AUTO lane:   4 items → reviewer scans 1-line summary, trusts     │
│               or flags. 15 seconds total.                          │
│  QUICK lane:  3-5 cards → one-line proposal + source, one-click  │
│               approve. 10-15 seconds each.                         │
│  ATTN lane:   1-3 items → full diff with existing wiki context.   │
│               60-90 seconds each.                                  │
│                                                                     │
│  Actions: Approve · Edit & Approve · Defer · Reject (with reason) │
│  On commit: Git merge staging→main, index.md + log.md refreshed   │
└──────────────────────────────┬──────────────────────────────────────┘
                               │ Merged, human-approved OKF bundle on main
                               ▼
┌─────────────────────────────────────────────────────────────────────┐
│  MCP SERVER (Lazy Loading + Progressive Disclosure)                 │
│                                                                     │
│  Tool 1: get_knowledge_map → returns root index.md                 │
│          AI reads the map, finds relevant concepts                  │
│          Static — cached for the whole session                     │
│                                                                     │
│  Tool 2: read_concept(path) → returns specific OKF file           │
│          Only loaded when AI identifies a relevant concept          │
│          Dynamic tail — not cached, loaded per question            │
│                                                                     │
│  Tool 3: get_changes(since?) → returns log.md or filtered slice   │
│          AI can answer "what changed this week?"                   │
│                                                                     │
│  Compatible: Claude Code · Cursor · Windsurf · VS Code            │
└─────────────────────────────────────────────────────────────────────┘
```

### 5.5 Stage A — Full Pull in Detail

The shift from targeted search to full pull is the most important architectural change. Targeted queries miss decisions phrased in ways we didn't anticipate. Full pull misses nothing.

**Slack**: Use `conversations.history()` on all configured channels with `oldest=last_sync_timestamp`. Not `search.messages()`. Every message in the channel window comes in. The batch analysis in Stage B decides what matters — not the search query.

**Notion**: Use the Notion API filter `{last_edited_time: {after: last_sync_timestamp}}` across all configured pages and databases. Every page touched since last sync comes in.

**Jira**: Use JQL: `project in (CONFIGURED_PROJECTS) AND updated >= "last_sync_date" ORDER BY updated DESC`. Every issue touched since last sync comes in.

Volume expectation for a 40-person team over 24 hours:
- Slack: 200–800 raw messages → 80–320 after hard triage → 15–40 signals after Stage B
- Notion: 5–20 page updates → 4–15 after triage → 3–8 signals after Stage B
- Jira: 10–40 issue updates → 8–30 after triage → 4–12 signals after Stage B
- **Total signals entering Stage C**: typically 20–60 items
- **Total proposals entering digest**: typically 8–15 (after aggregation)

### 5.6 Stage B — Batch Signal Detection in Detail

The batch scan is designed to be cheap and fast. One LLM call covers 25 items.

**Input to LLM** (example batch, Slack messages):

```
You are analysing messages from a software team's Slack workspace.
Identify which messages represent organisational knowledge:
decisions made, policies set, architecture choices, process changes,
or significant project status updates. Ignore: greetings, reactions,
casual conversation, status updates without decisions.

Messages:
[0] alex.chen #dev-infra: "standup in 5"
[1] alex.chen #dev-infra: "Heads up — deprecating /v1/auth by Friday.
    All clients switch to /v2/auth-secure. Gateway config is updated."
[2] sarah.okafor #general: "👍"
[3] james.lee #product: "We confirmed the Growth tier is $149/month
    from June 1st. Sarah can you update the spec?"
[4] bot #ci: "Build #441 passed"
...

Return JSON: {"signals": [{"index": N, "reason": "one-line reason"}]}
```

**Output**:
```json
{
  "signals": [
    {"index": 1, "reason": "Architecture decision: /v1/auth deprecated, migration to /v2/auth-secure"},
    {"index": 3, "reason": "Policy confirmation: Growth tier pricing set at $149/month from June 1st"}
  ]
}
```

Items 0, 2, 4 are discarded. The LLM correctly identifies the two decisions in 25 messages in one API call.

### 5.7 Stage C — Wiki Reconciliation in Detail

For each signal identified in Stage B, the reconciler loads the relevant context from the existing OKF bundle and asks the LLM to determine the relationship.

**Step 1 — Semantic index scan**: The reconciler reads `index.md` and all domain `index.md` files (lightweight — just the concept titles and tags). It runs a fast string similarity + keyword match to identify potentially related existing concepts.

**Step 2 — Load candidates**: The top 1–3 candidate OKF files are loaded in full.

**Step 3 — LLM relationship classification**:

```
Signal: "We confirmed Growth tier is $149/month from June 1st"

Existing concept loaded:
  /okf/product/pricing_growth_tier.md
  title: "Growth Tier Pricing"
  content: "Current price: $99/month (valid since Jan 2026)"

Question: Does this signal (a) add new knowledge, (b) update a value in the
existing concept, (c) add supplementary detail, or (d) contradict the
existing concept in a way that requires human adjudication?
```

**Output**:
```json
{
  "relationship": "UPDATE",
  "existing_concept": "/okf/product/pricing_growth_tier.md",
  "change_summary": "Price updated from $99/month to $149/month, effective June 1 2026",
  "proposed_diff": {
    "field": "Current price",
    "old": "$99/month (valid since Jan 2026)",
    "new": "$149/month (valid since Jun 1 2026)"
  },
  "confidence": 0.91
}
```

The compiler uses this to generate not a new file but a targeted update to the existing file — with a diff the reviewer can evaluate in 15 seconds.

**The four proposal types and their digest treatment**:

| Type | What it means | Digest treatment |
|---|---|---|
| `NEW` | No existing concept matches. This is a genuinely new piece of knowledge. | QUICK lane if confidence ≥ 0.75; ATTN lane if below |
| `UPDATE` | Signal clearly changes a specific value in an existing concept. | AUTO lane if confidence ≥ 0.92 + corroborated; QUICK lane otherwise |
| `SUPPLEMENT` | Signal adds detail that doesn't change any existing fact. | AUTO lane if confidence ≥ 0.92; QUICK lane otherwise |
| `CONTRADICT` | Signal conflicts with existing concept. Human must adjudicate. | Always ATTN lane, regardless of confidence |

### 5.8 Stage E — The Digest UI (Human Review, Under 10 Minutes)

The digest is delivered to the reviewer as a **Slack DM** from a KnowledgeKeeper bot at the configured time (default: 08:00):

```
🧠 KnowledgeKeeper · Daily Digest Ready
17 Jul 2026 · 9 proposals waiting

  ✅ 4 auto-approved (minor wiki updates, high confidence, corroborated)
  📋 3 need quick review  (~2 min)
  ⚠️  2 need your attention  (~4 min)

  [Open Digest →]  http://localhost:8080/digest/2026-07-17
```

The link opens directly to today's digest. No navigation, no homepage.

**The three-lane layout**:

```
┌─────────────────────────────────────────────────────────────────┐
│  SYSTEM HEALTH                                                   │
│  Last run: 17 Jul 22:01 · ✅ All connectors OK                  │
│  Slack: 312 msgs → 28 signals → 4 proposals                    │
│  Notion: 8 pages → 5 signals → 3 proposals                     │
│  Jira: 22 issues → 8 signals → 2 proposals                     │
│  Next run: Tonight 22:00                                        │
└─────────────────────────────────────────────────────────────────┘

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
  ✅ AUTO-APPROVED · 4 items · Will commit in 30 min
  Minor updates to existing wiki, high confidence, 2+ sources each.
  [Review all 4 →]  [Stop auto-commit →]
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
  📋 QUICK REVIEW · 3 items
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

  📄 NEW  Auth Endpoint Migration  [architecture]
  "/v1/auth deprecated → /v2/auth-secure by Friday"
  alex.chen · Slack #dev-infra · 14:10 yesterday
                                    [✅ Approve]  [❌ Skip]

  📄 NEW  Q3 OKR Refresh  [product]
  "3 new OKRs confirmed for Q3 in product meeting"
  sarah.okafor · Notion · 11:00 yesterday
                                    [✅ Approve]  [❌ Skip]

  📝 SUPPLEMENT  Deployment Runbook  [operations]
  "+ Added: Redis cache flush step before DB migration"
  james.lee · Jira #OPS-22 · 09:30 yesterday
                                    [✅ Approve]  [❌ Skip]

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
  ⚠️  NEEDS ATTENTION · 2 items
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

  ⚠️ CONTRADICT  Database Strategy  [architecture]

  CURRENT WIKI SAYS:          │  SIGNAL SAYS:
  ──────────────────────────  │  ──────────────────────────────
  "Evaluating MongoDB for     │  alex.chen · #engineering
   events store (Q2 trial)"  │  "Let's go with Postgres instead
                              │   — we pulled the plug on Mongo"
  approved: yasir · Jun 2    │  timestamp: 14:30 yesterday

  Is this a final decision to switch to PostgreSQL?
  [✅ Yes — Update Wiki to PostgreSQL]
  [✏️  Edit before approving]
  [⏸  Defer — needs team confirmation]
  [❌  Reject — this was informal, not a final decision]
```

**Time breakdown**:
- System health: glance, 5 seconds
- Auto-approved: read summary, trust it, 15 seconds
- Quick review (3 items × 12 seconds): 36 seconds
- Needs attention (2 items × 90 seconds): 3 minutes
- **Total: under 5 minutes** for this typical digest

**Undo mechanism**: Every approval is a tagged git commit. The Status tab shows:

```
Recent approvals:
  2026-07-17  09:02  sarah.okafor  7 approved, 1 rejected, 1 deferred
                                   [↩ Undo this approval]
```

Undo triggers a `git revert`, regenerates `index.md` and `log.md`, notifies reviewer with confirmation, and returns reverted concepts to tomorrow's digest as proposals.

### 5.9 MCP Server — Three Tools, Progressive Disclosure

The MCP server exposes three tools, following OKF's progressive disclosure pattern:

**Tool 1: `get_knowledge_map`**
Returns the root `index.md`. This is the AI's entry point — a lightweight map of all concepts (~2–5KB). Served as the **static cached prefix** in every session. The AI reads this to understand what knowledge is available before asking any question.

**Tool 2: `read_concept(path)`**
Takes an OKF file path (e.g. `/okf/architecture/auth_endpoint_v2.md`) and returns the full concept file. Only called when the AI has identified a specific concept it needs from the map. This is the **dynamic tail** — loaded on demand per question, not per session.

**Tool 3: `get_changes(since?)`**
Returns `log.md` or a filtered slice of it (e.g., `since=2026-07-10`). Answers "what changed this week?" questions without loading individual concept files.

**Session flow example**:
1. Session starts → `get_knowledge_map` called → root `index.md` cached for session
2. User: *"Which auth endpoint should I use?"*
3. AI sees `auth_endpoint_v2.md` in the architecture section → calls `read_concept("/okf/architecture/auth_endpoint_v2.md")`
4. Full concept loaded. AI answers: *"Use `/v2/auth-secure`. `/v1/auth` was deprecated 17 Jul 2026, approved by sarah.okafor (commit a3f8c2d). Returns 410 Gone after 19 Jul."*
5. Next question in same session → `index.md` already cached → no re-fetch → 80% token cost saving on prefix

### 5.10 Cold Start Onboarding

On day one there is no existing wiki. Every signal is NEW. The reconciliation step has nothing to compare against. Two mechanisms address this:

**Option A — Seed import during `knowledgekeeper init`**:
```
Do you have an existing wiki to import?
  (1) Import from Notion workspace
  (2) Import from Confluence space
  (3) Import from local folder (Markdown or text files)
  (4) Start fresh

→ Importing from Notion: 23 pages found.
  Running one-time OKF conversion...
  ✅ 14 concepts created as seed OKF files.
  Your first sync will now reconcile against these 14 concepts.
```

**Option B — First-run guidance** if starting fresh:
```
⚠ First sync detected. Your wiki is empty so all signals will be
  proposed as NEW concepts. Expect 20-35 items today — larger than
  normal. This only happens once. After this week, typical daily
  digests will be 5-10 items.
```

After the first week of approvals, the OKF bundle has enough content that most subsequent signals will be reconciled as UPDATEs or SUPPLEMENTs rather than NEWs — dramatically reducing digest volume and making it genuinely a 5-minute morning habit.

---

## 6. Model Selection

### What the pipeline actually needs

The LLM is used in exactly two places in the pipeline:

| Stage | Task | LLM requirement |
|---|---|---|
| Stage B — Batch Signal Detection | Classify 25 items at once: which are decisions? | Cheap, fast, reliable JSON output, good at categorisation |
| Stage C — Wiki Reconciliation | One signal + existing OKF file → relationship type + specific change proposal | Nuanced reasoning, structured output, reliable diffs |

Everything else — hard triage, proposal compilation, Git operations, MCP serving — is pure Python with no LLM.

### Model recommendation: two-tier config

**Default (local-first, privacy-preserving):** `qwen3:4b` via Ollama

Keeps the product honest to its zero-data-egress positioning. For teams where data sovereignty is a hard requirement, this is non-negotiable.

**Recommended for quality:** Claude Haiku 4.5

The cost reality: Stage B + Stage C combined process ~60 items per day at ~800 tokens input + ~200 tokens output per call = roughly 60,000 tokens per day. At Claude Haiku pricing ($0.25/M input, $1.25/M output) that is approximately **$0.02–0.05 per day**, or under **$1.50 per month**.

For under $2/month, Claude Haiku 4.5 provides dramatically better signal detection and reconciliation quality than a 4B parameter local model — fewer misses in Stage B, more accurate diffs in Stage C, and less reviewer fatigue in the digest.

The human gate catches errors regardless of which model is used. But better model quality means less noise in the digest, which directly determines whether Sarah keeps using the product after week two.

```yaml
# config.yaml — model configuration
llm:
  provider: ollama            # 'ollama' | 'anthropic' | 'openai'
  model: qwen3:4b             # local default
  # Upgrade: provider: anthropic, model: claude-haiku-4-5
  # Cost: ~$1.50/month for typical team. Significantly better quality.
```

**The OKF Compiler (Stage D) uses no LLM** — it is a deterministic transformation from structured JSON proposals to OKF Markdown files. Never add an LLM to a step that can be done deterministically.

---

## 7. Functional Requirements

### 7.1 Full Pull — Stage A

| ID | Requirement | Acceptance Criterion |
|---|---|---|
| R-A-01 | Slack connector must use `conversations.history()` on all configured channels since `last_sync` — not `search.messages()` | Code review confirms API endpoint; no search queries used |
| R-A-02 | Notion connector must fetch all pages where `last_edited_time > last_sync` across configured workspaces | Test: edit a Notion page, verify it appears in next extraction run |
| R-A-03 | Jira connector must use JQL `updated >= last_sync_date` on configured projects | JQL verified against test Jira instance; all updated issues retrieved |
| R-A-04 | Hard triage must discard Slack bot messages, messages < 10 words, system event subtypes, and emoji-only content before any LLM processing | Test suite with 50 labelled fixtures; 0 false negatives on known noise |
| R-A-05 | `last_sync` timestamp must be updated in SQLite only after a successful full run completes — never on partial failure | Test: simulate connector failure; verify `last_sync` not updated; next run re-fetches from same window |
| R-A-06 | All connector API calls must implement exponential backoff retry (3 attempts, 2/4/8 second delays) and log failures to SQLite | Verified with mocked rate-limit responses |

### 7.2 Batch Signal Detection — Stage B

| ID | Requirement | Acceptance Criterion |
|---|---|---|
| R-B-01 | Items must be chunked into batches of 25 before being sent to the LLM | Batch size configurable in `config.yaml`; default 25; max 50 |
| R-B-02 | LLM output must be a valid JSON array of `{index, reason}` objects, validated against Pydantic schema | Malformed responses trigger automatic retry with explicit JSON schema reminder in prompt; max 3 retries |
| R-B-03 | Stage B cost must not exceed $0.10 per extraction run for a 40-person team's 24-hour message volume | Logged token usage per run in SQLite; alert if threshold exceeded |
| R-B-04 | Stage B results must be stored in SQLite `signal_log` with: source reference, batch index, reason, timestamp | Table schema verified; all fields populated after test run |

### 7.3 Wiki Reconciliation — Stage C

| ID | Requirement | Acceptance Criterion |
|---|---|---|
| R-C-01 | Reconciler must search existing OKF `index.md` files before classifying any signal — never create a NEW proposal without checking for existing concepts | Test: run reconciliation with a signal matching an existing concept; verify UPDATE/SUPPLEMENT/CONTRADICT returned, not NEW |
| R-C-02 | Each signal must be classified as exactly one of: `NEW`, `UPDATE`, `SUPPLEMENT`, or `CONTRADICT` | Pydantic schema enforces enum; invalid values rejected |
| R-C-03 | `UPDATE` proposals must include a structured diff: `{field, old_value, new_value}` | Test: pricing change signal → diff shows old price vs new price |
| R-C-04 | `CONTRADICT` proposals must always be assigned to the ATTN lane — never auto-approved | Code-level assertion: if `proposal_type == CONTRADICT` then `lane = ATTN` |
| R-C-05 | Multiple signals about the same topic (same entity, same 24-hour window) must be aggregated into one proposal with multiple `source_refs` | Test: 3 Slack messages about same decision → 1 proposal with 3 source_refs |
| R-C-06 | Confidence score must be stored per proposal and used to assign review lane | Lane logic: confidence ≥ 0.92 + corroborated + UPDATE/SUPPLEMENT → AUTO; 0.75–0.91 or NEW → QUICK; CONTRADICT or < 0.75 → ATTN |

### 7.4 Proposal Compiler — Stage D

| ID | Requirement | Acceptance Criterion |
|---|---|---|
| R-D-01 | All proposed OKF files must be written to `knowledge-staging` branch — never directly to `main` | GitPython branch assertion on every write; exception if branch is `main` |
| R-D-02 | Every OKF file must validate against the KnowledgeKeeper OKF schema before being written | Pydantic validation on write; invalid files logged and skipped |
| R-D-03 | `UPDATE` proposals must modify the existing OKF file (not create a new one) and set `supersedes` on the old version if the change is a factual replacement | Test: update pricing concept → same file modified, old values preserved in `log.md` |
| R-D-04 | Compiler must regenerate `index.md` files (root and domain-level) after every staging branch write | File modification timestamp verified after each write |
| R-D-05 | Compiler must send Slack DM notification to configured reviewer when digest is ready | Slack API webhook call verified in test; DM contains correct item counts per lane |

### 7.5 Digest UI — Stage E

| ID | Requirement | Acceptance Criterion |
|---|---|---|
| R-E-01 | Digest UI must be available at `http://localhost:8080` within 10 seconds of `knowledgekeeper start` | Startup test: curl returns 200 within 10s |
| R-E-02 | System health panel must be the first element on the digest page, showing: last run time, per-connector stats (pulled/signals/proposals), and next run time | Visual inspection test with fixture data |
| R-E-03 | Auto-approved items must be committed automatically 30 minutes after the Slack DM is sent, unless the reviewer clicks "Stop auto-commit" | Timer verified in test; auto-commit fires at t+30min; cancellable |
| R-E-04 | Each QUICK lane card must show: proposal type badge, concept title, one-line summary, source author + platform + timestamp, and exactly two buttons: Approve and Skip | Visual inspection; no YAML visible in quick lane by default |
| R-E-05 | Each ATTN lane card must show: proposal type badge, side-by-side view of existing wiki content vs proposed change, full source context, and four action buttons: Approve / Edit & Approve / Defer / Reject | Visual inspection with CONTRADICT fixture |
| R-E-06 | Reject action must log rejection with optional free-text reason to `approval_log` SQLite table; reasons must be visible in the Status tab under "Rejection History" | SQLite `approval_log` table verified; Status tab renders rejection log sorted by date |
| R-E-07 | Approve action must trigger Git merge of approved items only (not deferred or rejected) from `knowledge-staging` to `main` in a single atomic commit | GitPython test: verify only approved items in commit; deferred items remain on staging |
| R-E-08 | Post-commit, `index.md` (root and domain-level) and `log.md` must regenerate from `main` branch content within 5 seconds | File modification timestamp checked after commit |
| R-E-09 | Undo mechanism: Status tab must show last 7 approved digests with an "Undo" button per digest that triggers `git revert` and notifies reviewer | Test: approve a digest, undo it, verify concepts return to staging as proposals |
| R-E-10 | Cold start mode: if `main` branch has zero OKF files, UI must show first-run warning and offer seed import | Test: empty repo → warning displayed; import flow tested with fixture Notion export |

### 7.6 MCP Server

| ID | Requirement | Acceptance Criterion |
|---|---|---|
| R-M-01 | Server must expose exactly three tools: `get_knowledge_map`, `read_concept(path)`, `get_changes(since?)` | MCP inspector shows exactly 3 tools |
| R-M-02 | `get_knowledge_map` must return root `index.md` content; response must be < 10KB for bundles up to 100 concepts | Load test with 100 concepts; measure response size |
| R-M-03 | `read_concept(path)` must return the full OKF Markdown for the given path; must return a structured error with available paths if path not found | Test with valid and invalid paths |
| R-M-04 | `get_changes(since?)` must return `log.md` content filtered to entries after the `since` timestamp if provided, or the full `log.md` if not | Test: `get_changes(since="2026-07-10")` returns only entries after that date |
| R-M-05 | Server must bind to `localhost` only on configurable port (default: 8090) | No external binding verified; port configurable in `config.yaml` |

### 7.7 Non-Functional Requirements

| Requirement | Target | Measurement |
|---|---|---|
| Full extraction run duration | < 8 minutes for 3 connectors, 24-hour window | Logged wall-clock time in SQLite |
| Stage B cost per run | < $0.10 (Haiku) for typical 40-person team | Token usage logged per run |
| Digest UI load time | < 3 seconds | Browser DevTools |
| Git commit duration (approval) | < 10 seconds from "Approve" click to `main` updated | Logged in UI |
| MCP `get_knowledge_map` response | < 200ms | curl timing |
| MCP `read_concept` response | < 500ms | curl timing |
| OKF bundle size (12 months) | < 200MB including git history | `du -sh` on okf-repo after simulated 12 months |
| Privacy (default mode) | Zero external calls outside configured connector APIs + optional LLM API | Network monitor confirmation |

---

## 8. Technical Stack

| Component | Technology | Licence | Why |
|---|---|---|---|
| Knowledge format | OKF v0.1 (Google Cloud) | Apache 2.0 | Open standard, Markdown+YAML, progressive disclosure, vendor-neutral |
| LLM integration | Pydantic AI | MIT | Built for structured JSON extraction; auto-retry on malformed output; supports Anthropic + Ollama |
| Local LLM | Ollama + `qwen3:4b` | MIT / Apache 2.0 | Zero data egress; free; swappable via config |
| Cloud LLM option | Claude Haiku 4.5 | — | ~$1.50/month; significantly better quality for signal detection + reconciliation |
| Git operations | GitPython | BSD | Pure Python; full branch/merge/commit/revert API |
| MCP server | FastMCP | MIT | First-class Python MCP library; handles protocol compliance |
| Scheduling | APScheduler | MIT | In-process cron; SQLite-persisted job state; no external queue |
| Digest UI | Streamlit | Apache 2.0 | Zero frontend code; runs locally; Python-native |
| Connector: Slack | slack-sdk | MIT | Official SDK; `conversations.history()` API |
| Connector: Notion | notion-client | MIT | Official SDK; `last_edited_time` delta filter |
| Connector: Jira | jira (PyPI) | BSD | Official Atlassian library; JQL support |
| Config validation | Pydantic + PyYAML | MIT | Type-safe config; clear error messages |
| State store | SQLite via `sqlite3` | Public domain | Zero infrastructure; human-inspectable; `signal_log`, `approval_log`, `sync_state` |
| CLI | Typer + Rich | MIT | Modern Python CLI; interactive `init` wizard |
| Notifications | slack-sdk (incoming webhook) + smtplib | MIT / built-in | Slack DM to reviewer; email fallback |

**Three-command install**:

```bash
# 1. Install Ollama and model (one-time, ~2.3GB)
curl -fsSL https://ollama.ai/install.sh | sh
ollama pull qwen3:4b

# 2. Install KnowledgeKeeper
pip install knowledgekeeper

# 3. Setup wizard
knowledgekeeper init
# → 6 questions: OKF repo path, seed import?, which connectors,
#   API tokens, LLM choice, reviewer Slack handle + digest time
# → Generates config.yaml, .env, initialises okf-repo with index.md + log.md
```

---

## 9. Project Structure

```
knowledgekeeper/
├── cli.py                         ← Typer CLI: init, start, sync, status, digest, undo
├── config.py                      ← Pydantic config loader + validator
├── scheduler.py                   ← APScheduler: extraction job + digest notification
├── config.yaml                    ← Generated by knowledgekeeper init
├── .env                           ← API tokens (in .gitignore)
├── .env.example                   ← Token template for contributors
│
├── pipeline/
│   ├── __init__.py
│   ├── runner.py                  ← Orchestrates full nightly pipeline A→D
│   │
│   ├── stage_a/                   ← Full Pull + Hard Triage
│   │   ├── __init__.py
│   │   ├── slack.py               ← conversations.history() full pull
│   │   ├── notion.py              ← last_edited_time delta pull
│   │   ├── jira.py               ← JQL updated >= last_sync pull
│   │   └── triage.py             ← Hard discard rules (pure Python)
│   │
│   ├── stage_b/                   ← Batch Signal Detection
│   │   ├── __init__.py
│   │   ├── batcher.py            ← Chunk items into batches of 25
│   │   └── detector.py           ← Pydantic AI: batch → signal list
│   │
│   ├── stage_c/                   ← Wiki Reconciliation
│   │   ├── __init__.py
│   │   ├── index_scanner.py      ← Semantic match against existing index.md files
│   │   ├── reconciler.py         ← Pydantic AI: signal + existing OKF → proposal type
│   │   └── aggregator.py         ← Group signals about same topic → one proposal
│   │
│   └── stage_d/                   ← Proposal Compiler
│       ├── __init__.py
│       ├── compiler.py            ← Proposals → OKF files on knowledge-staging
│       ├── okf_writer.py          ← Write/update OKF markdown + YAML frontmatter
│       ├── index_builder.py      ← Regenerate index.md files (root + domain)
│       ├── log_writer.py          ← Update log.md with pending proposals
│       └── notifier.py            ← Send Slack DM to reviewer
│
├── digest/
│   ├── __init__.py
│   └── ui.py                      ← Streamlit: three-lane review dashboard
│
├── git_ops/
│   ├── __init__.py
│   └── manager.py                 ← GitPython: branch, write, commit, merge, revert
│
├── mcp/
│   ├── __init__.py
│   └── server.py                  ← FastMCP: get_knowledge_map, read_concept, get_changes
│
├── db/
│   ├── __init__.py
│   └── store.py                   ← SQLite: signal_log, approval_log, sync_state, batch_log
│
└── okf-repo/                      ← Separate git repository (path configurable)
    ├── .git/
    ├── index.md                   ← ROOT ENTRY POINT (human + AI navigation)
    ├── log.md                     ← CHRONOLOGICAL CHANGE HISTORY
    └── okf/
        ├── architecture/
        │   ├── index.md
        │   └── *.md
        ├── product/
        │   ├── index.md
        │   └── *.md
        ├── operations/
        │   ├── index.md
        │   └── *.md
        └── team/
            ├── index.md
            └── *.md
```

---

## 10. Build Roadmap

**Core principle**: the full pipeline must work end-to-end before any phase is complete. A system that extracts but doesn't reconcile, or reconciles but doesn't serve via MCP, tells no story. Each phase delivers a working loop.

### Phase 1 — Full Loop MVP (Weeks 1–7)

| Week | Stream | Deliverable |
|---|---|---|
| 1 | Foundation | `config.py` + Pydantic schemas, `db/store.py` SQLite tables, `knowledgekeeper init` wizard with seed import option |
| 2 | OKF + Git layer | OKF frontmatter schema, `git_ops/manager.py`, `okf-repo/` initialised with `index.md` + `log.md`, `index_builder.py` |
| 3 | Stage A — Slack + Notion | Full pull connectors, hard triage rules, `sync_state` management, `last_sync` update logic |
| 4 | Stage B — Signal Detection | Pydantic AI batch detector, chunking logic, signal log SQLite write, cost logging |
| 5 | Stage C — Reconciliation | Index scanner, Pydantic AI reconciler, aggregator (same-topic grouping), proposal type classifier |
| 6 | Stage D — Compiler + Notifier | OKF writer (NEW/UPDATE/SUPPLEMENT/CONTRADICT), index.md regeneration, log.md update, Slack DM notification |
| 7 | Stage E + MCP | Streamlit three-lane digest UI, git merge on approval, undo mechanism, FastMCP server (3 tools), full integration test |

**Phase 1 Definition of Done:**
- [ ] `knowledgekeeper init` completes in < 5 minutes including seed import
- [ ] Nightly extraction run completes for Slack + Notion 24-hour window
- [ ] Batch signal detection identifies decisions from full channel pull
- [ ] Reconciler correctly classifies UPDATE vs NEW for test fixtures
- [ ] Digest UI shows three lanes with correct items in each
- [ ] Auto-approved items commit automatically at t+30min
- [ ] CONTRADICT items always appear in ATTN lane
- [ ] Human approval triggers git merge with correct commit message
- [ ] `index.md` and `log.md` regenerate correctly after merge
- [ ] Claude Code configured with KnowledgeKeeper MCP server; `get_knowledge_map` returns correct root `index.md`
- [ ] `read_concept` and `get_changes` return correct content
- [ ] Undo mechanism reverts a commit and returns concepts to staging

### Phase 2 — Jira + Polish (Weeks 8–11)

| Week | Stream | Deliverable |
|---|---|---|
| 8 | Stage A — Jira | JQL connector, issue update extraction, comment signal detection |
| 9 | Digest UX polish | Rejection history in Status tab, email digest fallback (SMTP), improved CONTRADICT card layout |
| 10 | Cost transparency | Token usage dashboard in Status tab (cost per run, 30-day total), cache hit rate display |
| 11 | CLI + README | `knowledgekeeper status`, `knowledgekeeper undo --date`, `knowledgekeeper sync --connector`, README with demo GIF (asciinema) |

### Phase 3 — OSS Launch (Month 3+)

| Milestone | Deliverable |
|---|---|
| PyPI packaging | `pip install knowledgekeeper` on public PyPI |
| HuggingFace Space | Pre-seeded demo bundle, live digest UI demo |
| GitHub release | Semantic versioning, CHANGELOG.md, GitHub Actions CI |
| Contributor guide | CONTRIBUTING.md, connector development guide (~50 lines to add a new connector) |
| Article | Published simultaneously with release |

### Phase 4 — Commercial Path (If OSS Traction Warrants)

Trigger: 300+ GitHub stars + 500+ PyPI downloads/month sustained for 60 days.

| Tier | Offering | Price |
|---|---|---|
| **Free (OSS)** | Self-hosted, full functionality, Apache 2.0 | Free forever |
| **KnowledgeKeeper Cloud** | Hosted OKF repo + managed digest delivery + team sharing | $15–20/user/month |
| **Enterprise** | SSO, audit export, SLA, priority support | Custom |

---

## 11. Risk Register

### Infrastructure Risks

| Risk | Severity | Mitigation |
|---|---|---|
| Full pull volume exceeds memory on low-spec machines | Medium | Streaming fetch with cursor pagination; configurable `max_messages_per_run` in `config.yaml`; default 2,000 |
| Slack rate limits on `conversations.history()` (Tier 3: 50 req/min) | Medium | Token bucket rate limiter per connector; 24-hour batch window means well within limits for typical team sizes |
| Notion API pagination incomplete (> 100 results) | Medium | Cursor-based pagination loop; test with workspaces > 100 pages |
| Git merge conflict if reviewer manually edits `main` | Medium | Pre-merge conflict check; alert in UI rather than auto-resolving; user guided to resolve |
| Seed import produces low-quality OKF files from unstructured existing docs | Low | Seed import shows preview before committing; reviewer approves seed batch the same way as daily digest |

### AI-Specific Risks

| Risk | Severity | Mitigation |
|---|---|---|
| Stage B misses important signals (false negatives) | High | Configurable sensitivity per channel; teams can mark channels as "high signal" for lower discard threshold; `knowledgekeeper inspect --date YYYY-MM-DD` shows what was discarded and why |
| Stage C incorrectly classifies UPDATE as NEW (creates duplicate) | High | Post-approval deduplication check: if a new concept's tags/entities overlap with an existing one, flag in Status tab as "possible duplicate" |
| LLM generates plausible but incorrect diffs in UPDATE proposals | Medium | Reviewer sees exact old vs new values side-by-side; YAML of proposed change is one click away; human gate is the safety net |
| Model upgrade mid-deployment changes Stage B/C behaviour | Medium | Model name + version stored per signal in `signal_log`; behaviour changes are detectable by comparing approval rates before/after upgrade |
| Reviewer rubber-stamps AUTO lane without reading | Low | Weekly "approval quality" metric in Status tab: tracks rejection rate; if rejection rate drops to 0% for > 7 days, suggest reviewer to spot-check a random AUTO item |
| Stage C reconciler hallucinates existing concept matches | Low | Reconciler always shows which existing OKF file it matched against; reviewer can see the match rationale in the ATTN/QUICK cards |

### Product Risks

| Risk | Severity | Mitigation |
|---|---|---|
| First-week digest overwhelm (everything is NEW) | High | Cold start warning + seed import reduces first-week volume significantly; first-run tutorial in `knowledgekeeper init` sets expectations |
| Reviewer changes (Alex leaves, who gets the Slack DM?) | Medium | `reviewer` is a config field in `config.yaml`; `knowledgekeeper config set reviewer @newhandle` updates it |
| Windows compatibility (not tested in Phase 1) | Low | Document Linux/macOS as Phase 1 supported platforms; Windows in Phase 3 |

---

## 12. Key Decisions & Trade-offs

### Decision 1 — Full Pull Over Targeted Search

**Why not targeted search?** It misses decisions phrased in ways we didn't anticipate. A decision phrased as *"let's go with X"* or *"we pulled the plug on Y"* contains no anchor keywords. The team's vocabulary evolves faster than a search query list can be maintained.

Full pull + batch AI signal detection costs under $0.10/day and misses nothing. The targeted search approach traded recall for cost savings that don't meaningfully exist at this scale.

### Decision 2 — Wiki Reconciliation Before Human Review

**Why not show raw signals to the reviewer?** Because a reviewer presented with *"alex.chen said: 'we're deprecating /v1/auth'"* has to do the cognitive work of: (a) remembering what the wiki currently says about /v1/auth, (b) deciding how to update it, (c) writing the update. That's not a 10-minute process — it's a 45-minute process.

By the time the signal reaches the reviewer, the AI has already: matched it against the existing wiki, determined whether it's a new concept or a change to an existing one, and drafted the specific change. The reviewer's job is a binary judgment: is this right? That's a 15-second decision per item.

### Decision 3 — Three Review Lanes Over Uniform Review

**Why not review everything the same way?** Not all proposals carry the same risk. Updating an existing fact with high confidence and two corroborating sources is very different from a conflicting claim with no corroboration. Forcing the reviewer to spend the same time on both creates fatigue without adding safety.

The three lanes — AUTO, QUICK, ATTN — route risk correctly. Certain, corroborated updates auto-approve. Uncertain or conflicting items get full human attention. This keeps the total review time under 10 minutes while concentrating human judgment exactly where it matters.

### Decision 4 — `index.md` + `log.md` Over Custom `index.json`

**Why not a custom JSON index?** Because OKF already specifies how an AI should navigate a knowledge bundle: `index.md` files at every directory level for progressive disclosure, `log.md` for chronological history. These files are human-readable, AI-navigable, renderable on GitHub, and require no custom parsing. A bespoke `index.json` is an invention that competes with an open standard for no benefit.

### Decision 5 — Nightly Batch Over Real-Time

**Why not real-time?** Real-time ingestion produces unreviewed AI knowledge. A poorly-phrased Slack message at 11pm could corrupt the team's context before anyone notices. The human gate requires a review window to be tractable.

For organisational knowledge — decisions, policies, architecture choices — 24-hour latency is acceptable. These facts change weekly or monthly, not hourly. The nightly batch + morning review cycle matches the natural rhythm of how teams actually operate: decisions happen during the day, the wiki gets updated before the next day's work begins.

### Decision 6 — Pydantic AI for LLM Integration

**Why not LangChain?** LangChain adds 30+ transitive dependencies, obscures what's happening under abstractions, and is designed for complex multi-agent pipelines. KnowledgeKeeper's LLM usage is simple: structured JSON extraction. Pydantic AI is built exactly for this — one LLM call, typed output, automatic retry. Every other component is pure Python.

---

## 13. Success Metrics

### 90-Day Post-Launch Targets (OSS)

| Metric | Target | Rationale |
|---|---|---|
| GitHub Stars (day 30) | 200+ | Benchmark for a well-executed OSS tool launch in the AI dev space |
| PyPI Downloads (month 3) | 500+/month | Signal that people are installing, not just starring |
| Community Issues (non-author) | 10+ | Leading indicator of genuine community engagement |
| External mentions | 3+ blog posts / tweets / newsletter features | Organic distribution signal |
| Newsletter feature | 1 in TLDR AI, The Batch, or Import AI | Credibility signal |
| HuggingFace Space runs | 100+ | Engagement beyond the README |

### Leading Indicators (Week 1–4)

| Metric | Watch for |
|---|---|
| Init completion rate | If users abandon after `knowledgekeeper init`, reduce wizard to 3 questions |
| Stage B miss rate | If reviewers report important decisions were not in the digest, lower the sensitivity threshold |
| Digest review time | If average review exceeds 12 minutes, ATTN lane items are too complex — improve diff presentation |
| Approval rate by lane | If QUICK lane rejection > 30%, Stage C quality needs improvement; if AUTO lane rejection > 5%, auto-approval threshold needs raising |

### Portfolio Success Metrics

| Metric | Target |
|---|---|
| Article reads (day 30) | 5,000+ |
| LinkedIn post engagement | 200+ reactions on launch post |
| Recruiter conversations referencing project | 3+ in first 60 days |

---

## 14. Open Source Strategy

### OSS-First Principles

KnowledgeKeeper is Apache 2.0 with no usage limits, no cloud dependencies, and no crippled free tier. The self-hosted version is the product.

Distribution channels: **GitHub** (primary), **PyPI** (`pip install knowledgekeeper`), **HuggingFace Spaces** (live demo), **Article** (launch discovery).

### Contributor Design

Adding a new connector requires implementing one function:

```python
def pull(config: ConnectorConfig, since: datetime) -> list[RawItem]:
    """Pull all content from the source since the given timestamp."""
    ...
```

The rest — triage, signal detection, reconciliation, compilation — handles itself. A `CONTRIBUTING.md` guide will cover the connector contract, test fixture format, and PR process.

---

## 15. The Article

**Primary title**: *"Every Fact My AI Knows Has a Git Commit Hash"*

**Alternatives**:
- *"I Got Tired of Claude Referencing Deprecated APIs. Here's the Pipeline I Built."*
- *"Context Drift Is Quietly Killing Your AI Productivity Gains — The GitOps Fix"*
- *"The 10-Minute Morning Review That Keeps My Team's AI Honest"*

**Structure**:
1. **Hook** — the `/v1/auth` incident. Claude suggests a deprecated endpoint in a code review. Three PRs later, one has merged. This is not a Claude problem — it's a context quality problem.
2. **The named problem** — context drift. Quote The New Stack data. 19% productivity loss. Change failure rate up 30%.
3. **Why existing solutions fail** — raw MCP connectors give access without curation; `.cursorrules` files go stale; RAG pipelines have no human gate; nothing has an audit trail.
4. **The architecture** — the five-stage pipeline. The full pull. The batch signal detection. The wiki reconciliation (this is the intellectual contribution — mapping signals to existing knowledge before asking a human). The three-lane digest. The OKF bundle.
5. **OKF** — what it is, why Google published it in June 2026, why using an open standard matters for portability and community momentum.
6. **The git commit angle** — the headline claim explained. `git log` on the knowledge repo shows exactly what the AI has been told, in order, with the reviewer's name on each commit.
7. **The 10-minute morning review** — what it actually looks like. The three lanes. The CONTRADICT card that shows database strategy: MongoDB vs Postgres — the AI couldn't decide, so it asked the human.
8. **How to try it** — three commands. What you see. What Claude Code sees.
9. **Honest reflections** — what works, what was harder than expected, what the product doesn't solve.
10. **Call to action** — GitHub link. "Have you hit context drift on your team? I'd love to hear how you're solving it."

---

## 16. Connector Adapter Pattern & Setup UX

### 16.1 Architecture Decision — Connector Adapter Pattern

All data sources (Slack, Notion, Jira, future connectors) implement a common adapter interface. Every connector must produce `list[RawItem]` — and once data is a `RawItem`, the downstream pipeline is source-agnostic.

```
Connector Adapters           Common Interface      Pipeline (source-agnostic)
─────────────────            ────────────────      ──────────────────────────
SlackConnector  ──┐
NotionConnector ──┼──► list[RawItem] ──► triage() ──► detect_signals() ──► reconcile() ──► …
JiraConnector   ──┘
LinearConnector ──┘   (future)
(future)
```

**`RawItem`** (`connectors/base.py`) is the universal contract:

```python
@dataclass
class RawItem:
    id: str           # globally unique per source
    platform: str     # "slack" | "notion" | "jira"
    channel: str      # channel name, database ID, or project key
    author: str       # display name
    text: str         # full message/page text
    url: str          # permalink back to source
    timestamp: datetime
```

**`ConnectorBase`** is an ABC that enforces this contract. Any new connector must implement `pull(config, since) -> list[RawItem]`. Adding a connector requires: one new file in `connectors/`, one entry in `runner.py`, and UI fields in the Settings tab.

### 16.2 Architecture Decision — Rejected: Slack/Notion MCP as Data Sources

Evaluated: routing data ingestion through the official Slack MCP server and Notion MCP server rather than calling their REST APIs directly.

**Rejected for the following reasons:**

| Concern | Detail |
|---|---|
| Same credentials required | MCP servers still need `xoxb-` and `secret_` tokens — no reduction in setup friction |
| Wrong abstraction | MCP is an LLM-to-tool protocol, not an app-to-app integration layer |
| New infrastructure dependency | KnowledgeKeeper would need to run as an MCP client — spawning processes, managing IPC over stdio — for no benefit |
| Latency | Every pull becomes a process round-trip instead of a direct HTTP call |
| Testability | Direct API connectors are easy to mock; MCP client calls are not |

**Decision:** Keep direct REST API connectors. They are already correct, fast, testable, and easy to extend.

### 16.3 Setup UX Improvement Plan

**Problem:** The original `knowledgekeeper init` prompt for tokens without explaining how to obtain them — a form with no labels. Non-technical users had no path forward.

**Solution — Phase 1: Enhanced CLI wizard (`knowledgekeeper init`)**

- Inline step-by-step instructions before each token prompt with direct URLs
- Live token validation immediately after pasting (Slack `auth_test()`, Notion `users.me()`)
- Accepts full Notion database URLs — extracts the 32-char ID automatically via regex
- Groups prompts into labelled steps (1–6) with clear purpose and skip options
- Bootstraps the wiki repo automatically including OKF directory structure

**Solution — Phase 2: Streamlit Settings tab**

- Third tab in the digest UI: **Settings**
- If no config exists, Settings tab is shown immediately (first-run onboarding)
- Form fields grouped by connector: Slack, Notion, AI Model, Review Settings
- "Test Connection" buttons for Slack and Notion — validates credentials inline
- On save: writes `config.yaml` and bootstraps wiki repo automatically
- Makes setup fully mouse-driven — no terminal required

**Solution — Future (Phase 3): OAuth web flow**

- "Connect Slack" button → browser OAuth dance → token captured automatically
- Eliminates the "go to api.slack.com and create an app" step entirely
- Priority after v1 launch if setup friction is identified as a retention barrier

### 16.4 Where to Configure Connectors

Users configure which connectors are active from the **Streamlit Settings tab**. Each active connector shows its own credential fields. Adding a new connector to the codebase automatically surfaces its configuration section in the UI — no changes needed to the pipeline or UI structure.

---

## Appendix A — Sample OKF Files

### Root `index.md`

```markdown
# KnowledgeKeeper · Team Knowledge Bundle

Last updated: 2026-07-17  ·  Approved by: sarah.okafor  ·  14 concepts

## Architecture  (5 concepts)
- [Auth Endpoint Migration v1→v2](/okf/architecture/auth_endpoint_v2.md) — deprecated Jul 2026
- [Database Strategy — PostgreSQL](/okf/architecture/database_strategy.md) — decided Jul 2026
- [API Gateway Route Mapping](/okf/architecture/api_gateway_routes.md)
- → [View all architecture concepts](/okf/architecture/index.md)

## Product  (4 concepts)
- [Growth Tier Pricing](/okf/product/pricing_growth_tier.md) — $149/mo since Jun 2026
- [Q3 Launch Criteria](/okf/product/launch_criteria_q3.md)
- → [View all product concepts](/okf/product/index.md)

## Operations  (3 concepts)
- [Deployment Runbook](/okf/operations/deployment_runbook.md)
- → [View all operations concepts](/okf/operations/index.md)

## Team  (2 concepts)
- [Ownership Map](/okf/team/ownership_map.md)
- → [View all team concepts](/okf/team/index.md)
```

### Sample `log.md`

```markdown
# Change Log

## 2026-07-17  ·  sarah.okafor  ·  commit a3f8c2d  ·  7 approved, 1 rejected, 1 deferred

### Added
- `/okf/architecture/auth_endpoint_v2.md` — v1/auth deprecated (Slack #dev-infra, alex.chen, 14:10)
- `/okf/product/q3_launch_criteria.md` — Q3 criteria confirmed (Notion: Q3 Planning page)

### Updated
- `/okf/product/pricing_growth_tier.md` — Price $99→$149/mo effective Jun 1 2026
  (Slack #product, sarah.okafor + Notion: Q2 Pricing Review — 2 corroborating sources)
- `/okf/architecture/database_strategy.md` — MongoDB → PostgreSQL decision
  (Slack #engineering, alex.chen — CONTRADICT resolved by sarah.okafor)

### Rejected
- "Sprint 15 launch date" — ambiguous, message said "might push", not confirmed

---

## 2026-07-16  ·  yasir.anis  ·  commit b7d4a91
...
```

### Sample Concept File

```markdown
---
type: concept.architecture
title: "Database Strategy — PostgreSQL for Events Store"
description: "Team selected PostgreSQL over MongoDB for the events store following Q2 trial."
resource: "https://jira.internal/browse/ARCH-14"
tags: [database, architecture, decision, postgresql, events-store]
timestamp: 2026-07-17T09:02:00Z
domain: architecture
confidence: high
source_refs:
  - platform: Slack
    channel: "#engineering"
    author: alex.chen
    event_timestamp: "2026-07-17T14:30:00Z"
    snippet: "Let's go with Postgres instead — we pulled the plug on the Mongo experiment."
approved_by: sarah.okafor
approved_at: 2026-07-17T09:02:00Z
git_commit: a3f8c2d
proposal_type: CONTRADICT
supersedes: database_strategy_mongodb_eval
superseded_by: null
---

# Database Strategy — PostgreSQL for Events Store

The team has selected **PostgreSQL** as the database for the events store, replacing the MongoDB
evaluation that ran through Q1–Q2 2026.

## Decision
- **Selected**: PostgreSQL (existing team expertise, ACID guarantees, operational simplicity)
- **Rejected**: MongoDB (Q2 trial concluded; performance targets not met for the events schema)
- **Decision date**: 17 July 2026
- **Decision owner**: alex.chen (confirmed in #engineering)

## Context
The Q2 MongoDB trial ran for 8 weeks. The evaluation concluded that the document model
created complexity in querying event sequences that offset the write performance advantage.

## Migration Notes
- Existing MongoDB trial data: archived, not migrated
- Schema design for PostgreSQL events table: see [Events Store Schema](/okf/architecture/events_store_schema.md)
- Timeline: PostgreSQL implementation begins sprint 16

## Related
- [Events Store Schema](/okf/architecture/events_store_schema.md)
- [API Gateway Route Mapping](/okf/architecture/api_gateway_routes.md)
```

---

## Appendix B — Sample Daily Digest Slack DM

```
🧠 KnowledgeKeeper · Daily Digest Ready
17 Jul 2026 · 9 proposals

  ✅ 4 auto-approved (high confidence, 2+ sources, minor updates)
     Committing automatically in 30 min.

  📋 3 need quick review  (~2 min)

  ⚠️  2 need your attention
     • 1 conflict detected: Database Strategy
       MongoDB evaluation vs "we're going with Postgres" (Slack, yesterday)

  [Open Digest →]  http://localhost:8080/digest/2026-07-17

  To stop auto-commit: http://localhost:8080/digest/2026-07-17/hold
```

---

*KnowledgeKeeper PRD v2.0 · July 2026 · Yasir · Apache 2.0*
*"Every fact your AI knows has a git commit hash on it."*

**Sources consulted**:
- [OKF Official Spec — GoogleCloudPlatform/knowledge-catalog](https://github.com/GoogleCloudPlatform/knowledge-catalog/blob/main/okf/SPEC.md)
- [OKF Annotated Guide — okf.md/spec](https://okf.md/spec/)
- [Google Cloud Blog — How OKF Improves Data Sharing](https://cloud.google.com/blog/products/data-analytics/how-the-open-knowledge-format-can-improve-data-sharing/)
- [The New Stack — Context is AI Coding's Real Bottleneck in 2026](https://thenewstack.io/context-is-ai-codings-real-bottleneck-in-2026/)
- [Atlassian State of Teams 2026](https://www.atlassian.com/blog/state-of-teams-2026)
- [MCP Adoption Statistics 2026 — digitalapplied.com](https://www.digitalapplied.com/blog/mcp-97-million-downloads-model-context-protocol-mainstream)
- [AI Coding Assistant Market Share 2026 — ideaplan.io](https://www.ideaplan.ai/blog/ai-coding-assistant-market-share-2026)
- [Human-in-the-Loop Approval Design Patterns 2026 — Velt](https://velt.dev/blog/designing-human-in-the-loop-workflows-ai-products)
