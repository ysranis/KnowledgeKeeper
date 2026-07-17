# KnowledgeKeeper — PRD Evolution & Decision Log

**Document purpose**: Records the full evolution of the KnowledgeKeeper PRD from the original Option 2 concept through to the final v2.0 architecture. Documents what was wrong with each iteration and why it was changed.

---

## Starting Point: Two Competing PRDs

The project began with two independently written PRDs for a product called KnowledgeKeeper:

### KnowledgeKeeper_PRD_v2.docx — "Your Org's Brain" (Temporal Graph)

**What it was**: A local-first temporal knowledge graph (Graphiti + FalkorDB Lite + Ollama) that auto-ingested from Slack, Teams, Gmail, Notion, Confluence, and local files in real-time, with a Streamlit chat UI and morning digest.

**Why it was not chosen as the build target**:
- FalkorDB Lite (`falkordblite` on PyPI) was unverified as a stable, installable package at the time of writing
- `Qwen3.5-4B` model name does not exist (Qwen family has Qwen2.5 and Qwen3, not Qwen3.5)
- The 14-day MVP timeline was not credible for 7 connectors + Streamlit + CLI + digest + MCP + PyPI packaging
- No human gate — everything ingested goes directly to the AI without human review
- No audit trail — no way to know what the AI knows or who approved it
- The competitive table showed KnowledgeKeeper winning every single dimension, which signals biased analysis rather than honest research
- Market statistics appeared AI-generated with no verifiable sources

---

### Knowledge keeper PRD option 2.docx — "GitOps Context Engine" (Original Option 2)

**What it was**: A pull-based system using targeted keyword searches against Slack, Jira, and Notion, compiling results into OKF-formatted Git files via two agents (Signal Extractor + OKF Compiler), with a Daily Change Digest UI and MCP server.

**Why it was chosen as the foundation**: Strong architectural differentiators:
- Human-in-the-loop review gate (nobody else does this)
- Git as immutable audit trail (every fact has a commit hash)
- OKF as the knowledge format (open standard, Apache 2.0)
- Cost-optimised MCP serving (lazy loading + prompt caching)
- Pull-based (not real-time push) — deliberate batch design

**Critical flaws identified in Option 2**:
1. No business case, no market data, no user personas, no competitive analysis
2. "GitOps Context Engine" — developer jargon that doesn't communicate value to non-technical audience
3. OKF was described but not implemented correctly (no `index.md`, no `log.md`)
4. Targeted keyword search approach risked missing important decisions
5. No strategy for updating existing wiki entries (only creating new ones)
6. Human review process was vague with no UX design
7. No cold start strategy for day one
8. No system health visibility

---

## Iteration 1: Enriching Option 2 (PRD v1.0)

**What changed**: We chose Option 2 as the foundation and enriched it with everything missing from the original.

**Research conducted**:
- MCP adoption: 97M monthly SDK downloads, 78% of enterprise AI teams using MCP
- AI coding assistant market: $12.8B in 2026, growing 65% YoY
- Atlassian State of Teams 2026: 25% of work time wasted searching for answers
- Context drift: named and documented problem, 19% productivity loss, incidents per PR up 23.5%
- OKF specification: Google Cloud, Apache 2.0, June 2026 release
- Competitor landscape: Notion MCP, Slack MCP, Cursor Memories, Mem0, Glean, Context7

**What was added in v1.0**:
- Full business case with real, verifiable market data
- Two detailed user personas (Alex Chen — Platform Engineer, Sarah Okafor — Head of Product)
- Honest competitive analysis including rows where KnowledgeKeeper loses
- Three-layer signal extraction model (category targeting, hard noise filters, LLM confidence scoring)
- OKF explained properly with YAML frontmatter schema
- Testable functional requirements (R-SE-XX format)
- AI-specific risk register (hallucination, model drift, entity dedup failure)
- Success metrics with 90-day numerical targets
- Key architectural decisions with reasoning
- OSS strategy and commercial path
- Article narrative (title: "Every Fact My AI Knows Has a Git Commit Hash")

**Remaining flaws in v1.0**:
1. **Still used targeted keyword search** — the core extraction mechanism was unchanged
2. **No wiki awareness** — compiler created new OKF files without checking if a concept already existed
3. **Uniform review interface** — every proposal treated the same regardless of confidence
4. **OKF still wrong** — used custom `index.json` instead of OKF-spec `index.md` and `log.md`
5. **No reviewer notification** — reviewer had to remember to open `localhost:8080`
6. **No undo mechanism** — post-approval mistakes had no recovery path
7. **No cold start strategy** — day one with empty wiki was not addressed
8. **No system health visibility** — silent failures had no detection mechanism

---

## Iteration 2: Three Critical Questions

Three sharp product questions were raised that exposed fundamental UX and architectural flaws:

### Q1: Targeted search queries miss decisions not in our anchor phrases
*"What if someone says 'let's go with X' or 'we pulled the plug on Y'? Those contain no anchor keywords."*

**Problem**: The targeted search approach was precision-first but recall-second. A decision phrased outside the predefined anchor vocabulary was silently missed. There was no way to know what was missed.

**Solution developed**: Two-lane extraction — targeted queries for high-precision + broad channel sweep for recall. Configurable anchor phrases per team.

### Q2: Signals might update existing wiki rather than create new entries
*"If pricing_growth_tier.md already says $99/month and a signal says it changed to $149, why does the compiler create a second file instead of updating the first?"*

**Problem**: The compiler had no awareness of the existing OKF bundle. It only created new files. The wiki would accumulate duplicates and diverge from reality.

**Solution developed**: Wiki reconciliation step before compilation. Compiler reads existing `index.md`, semantically matches signals against existing concepts, classifies as NEW/UPDATE/SUPPLEMENT/CONTRADICT before writing anything.

### Q3: Too many individual signals for human approvers
*"If 40 signals come in nightly and each requires a deliberate decision, the reviewer burns out in two weeks."*

**Problem**: The review interface was flat — every signal got the same card, same treatment. No differentiation between "obvious" and "needs judgment".

**Solution developed**: Three review lanes (AUTO/QUICK/ATTN) + signal aggregation (multiple signals about the same topic → one proposal) + category-based scheduling.

---

## Iteration 3: OKF Research + Full Architectural Rebuild (PRD v2.0)

Two final issues triggered a complete architecture rebuild:

### OKF Was Being Implemented Wrong

Deep research against the official spec ([GoogleCloudPlatform/knowledge-catalog SPEC.md](https://github.com/GoogleCloudPlatform/knowledge-catalog/blob/main/okf/SPEC.md)) revealed multiple deviations:

| What we had (wrong) | What OKF actually specifies |
|---|---|
| Custom `index.json` | `index.md` files at each directory level (progressive disclosure) |
| No `log.md` | `log.md` at bundle root (chronological history) |
| No `resource` field | `resource` = URI of the real asset a concept describes |
| Custom cross-link syntax | Standard Markdown links, bundle-root-relative paths (`/okf/...`) |
| Invented schema | Only required field is `type`; everything else is convention |

**Impact**: Our "OKF implementation" was not OKF — it was a custom format that happened to use Markdown. This undermined the portability and open standard positioning that made OKF valuable.

### The UX Was Broken for the Actual Users

A full UX audit identified seven critical user experience flaws:

| Flaw | Impact |
|---|---|
| Reviewer must remember to open `localhost:8080` | Sarah won't open it consistently; digest gets missed |
| Review cards show raw YAML frontmatter | Cognitive overhead; reviewer has to parse technical content |
| No undo after approval | One mistake is permanent until manually fixed via git CLI |
| Empty wiki on day 1 | First digest is overwhelming (everything is NEW); users abandon |
| No system health panel | Silent failures go undetected until reviewer notices empty digest |
| Flat review interface | High-confidence minor updates get same attention as conflicts |
| No `log.md` served by MCP | AI can't answer "what changed this week?" without loading all files |

### The Targeted Search Was the Wrong Foundation

The full-pull vs targeted-search question was revisited with cost data:

- Full pull + Stage B batch detection costs under **$0.10/day** (Claude Haiku)
- That's under **$3/month** total extraction cost
- At that cost, missing a critical architecture decision because it wasn't in a keyword list is inexcusable

The targeted search approach was a cost optimization that didn't exist — the savings were negligible, the recall cost was real.

---

## Final Architecture: PRD v2.0

### What Changed From v1.0 to v2.0

#### Architecture
| v1.0 | v2.0 |
|---|---|
| 4 stages: Extract → Compile → Review → Serve | 5 stages: Full Pull → Signal Detection → Reconciliation → Compile → Review → Serve |
| Targeted keyword search | Full pull of everything since last_sync |
| Single LLM classification per signal | Stage B: cheap batch scan + Stage C: per-signal wiki reconciliation |
| No wiki awareness at extraction | Stage C maps every signal against existing OKF before proposing anything |
| Compiler creates new files only | Compiler creates NEW / modifies UPDATE / appends SUPPLEMENT / flags CONTRADICT |

#### OKF Structure
| v1.0 | v2.0 |
|---|---|
| `index.json` (custom invention) | `index.md` at root + each domain (OKF spec) |
| No `log.md` | `log.md` at bundle root (OKF spec) |
| No `resource` field | `resource` field on tangible asset concepts |
| Ad-hoc cross-links | Standard Markdown links, bundle-root-relative |
| 2 MCP tools | 3 MCP tools: `get_knowledge_map`, `read_concept`, `get_changes` |

#### User Experience
| v1.0 | v2.0 |
|---|---|
| Reviewer opens URL from memory | Slack DM at 08:00 with direct link |
| Uniform review cards | Three lanes: AUTO (scan) / QUICK (one-click) / ATTN (full context) |
| YAML visible in review | YAML hidden by default; click to expand |
| No undo | Undo button per digest in Status tab (`git revert`) |
| No cold start guidance | Seed import during `knowledgekeeper init` |
| No health visibility | System health panel at top of every digest |
| Auto-approve as option | AUTO lane commits at t+30min unless reviewer stops it |

### What Stayed the Same (The Core Bets)

These architectural decisions survived all iterations unchanged — they are the product's genuine differentiators:

1. **Human-in-the-loop review gate** — nothing reaches AI tools without human approval
2. **Git as immutable audit trail** — every fact has a commit hash, timestamp, and reviewer name
3. **Nightly batch over real-time** — deliberate batch design that makes human review tractable
4. **OKF as knowledge format** — open standard, Markdown-native, vendor-neutral
5. **MCP as serving layer** — industry standard, works with every major AI IDE simultaneously
6. **Local-first, zero data egress** — all processing on-machine; optional cloud LLM for quality upgrade
7. **The core product story** — "every fact your AI knows has a git commit hash on it"

---

## What the Final PRD Delivers That Neither Original Did

| Capability | Option 2 Original | v2.0 Final |
|---|---|---|
| Misses nothing from sources | ❌ Only what keyword queries find | ✅ Full pull since last_sync |
| Updates existing wiki correctly | ❌ Only creates new files | ✅ NEW/UPDATE/SUPPLEMENT/CONTRADICT |
| Human review < 10 minutes | ❌ No UX design | ✅ Three-lane design, avg <5 min |
| OKF spec compliance | ❌ Custom format called OKF | ✅ Full spec compliance |
| Reviewer notification | ❌ URL to remember | ✅ Slack DM with direct link |
| Audit trail queryable by AI | ❌ Only git log | ✅ `log.md` served via MCP `get_changes` |
| Business case | ❌ None | ✅ Real market data, verifiable sources |
| User personas | ❌ None | ✅ Alex + Sarah with specific incidents |
| Honest competitive analysis | ❌ None | ✅ Including rows where KK loses |
| Cold start strategy | ❌ None | ✅ Seed import + first-run guidance |
| System health visibility | ❌ None | ✅ Per-connector stats in digest header |
| Undo mechanism | ❌ None | ✅ `git revert` via Status tab |

---

## Lessons for the Build

1. **The review experience IS the product**. Sarah's 10-minute morning review determines whether KnowledgeKeeper gets used or abandoned. Everything upstream exists to serve that 10 minutes.

2. **Full pull + AI filtering is always better than keyword search** at this scale. The cost difference is negligible. The recall difference is significant.

3. **Always reconcile against existing knowledge before proposing**. Without this, every signal creates a new file, the wiki accumulates duplicates, and the human reviewer has to do the deduplication manually.

4. **Read the OKF spec before building OKF**. `index.md` and `log.md` are specified. `index.json` is an invention. Using open standards correctly is the point — it ensures portability and signals engineering discipline.

5. **Three review lanes with auto-approval for high-confidence items** is the design pattern that makes human-in-the-loop sustainable at daily cadence. Without differentiation, reviewer fatigue is inevitable.

6. **Notification comes to the reviewer — always**. A tool that requires the user to remember a URL will not be used consistently.

---

*Document created: July 2026*
*PRD v1.0: docs/specs/2026-07-17-knowledgekeeper-gitops-context-pipeline-prd.md (initial version)*
*PRD v2.0: docs/specs/2026-07-17-knowledgekeeper-gitops-context-pipeline-prd.md (current)*
