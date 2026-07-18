# Cycle 1 — Building the Knowledge Base

**When:** Day 1 of the demo
**Context:** The Synapse Labs team has just made five foundational architectural and product decisions.
All of them will be brand NEW wiki entries — the wiki is empty at the start.

---

## Step 1: Post These Messages

Post each message verbatim (or close to it). Timing doesn't matter — just make sure all 5 are posted before you run the pipeline.

---

### Slack — #kk-architecture (Message 1)

```
After evaluating Supabase, Firebase, and PlanetScale, we have decided to use Supabase as our primary database. It gives us managed PostgreSQL, built-in auth, and real-time subscriptions out of the box. Decision approved by the platform team in today's sync.
```

---

### Slack — #kk-architecture (Message 2)

```
Authentication strategy is locked. We are using JWT tokens with a 15-minute access token and a 7-day refresh token. Auth.js v5 handles the token lifecycle. No custom auth server needed. This is our standard going forward.
```

---

### Slack — #kk-architecture (Message 3)

```
Caching and rate limiting decision: we are going with Redis via Upstash. Serverless-friendly, no infra to manage, pay-per-request pricing at our scale. Rate limits will be enforced here at the API gateway layer.
```

---

### Slack — #kk-product (Message 4)

```
Pricing model confirmed for launch. We are going freemium with two tiers: Free tier at 100 API calls per day, and Pro tier at $49 per month for 10,000 calls per day. Enterprise tier is planned for Q3 but not part of the launch.
```

---

### Notion — "Architecture Decisions" database (Page 1)

Create a new page in the database:

- **Title:** `Frontend Framework Decision`
- **Body (paragraph blocks):**
```
We will use Next.js 14 with App Router as our primary frontend framework. Server-side rendering is used for all public-facing pages to maximise SEO. React client components are used for the dashboard and interactive features. All deployments go to Vercel. This decision was reviewed and approved by the engineering leads.
```

---

## Step 2: Run the Pipeline

```bash
cd "/Users/yasiranis/Documents/My Projects/KnowledgeKeeper"
source venv/bin/activate
python3 demo/run_pipeline.py
```

Expected output (takes 3-5 min with Ollama, ~30 sec with Claude Haiku):
```
  Signals detected:  5
  Proposals created: 5
  Files staged:      5
```

---

## Step 3: Open the Review Digest

```bash
python3 -m streamlit run knowledgekeeper/digest/ui.py --server.port 8080
```

Visit http://localhost:8080

You will see 5 proposals in the **AUTO — High confidence** lane (all with confidence >= 0.92).

Click **Commit Approved Proposals** to merge them to main.

---

## What the LLM Detects (Expected)

This is what the AI signal detector extracts from each message:

### From Message 1 (Supabase)
| Field | Value |
|---|---|
| signal_type | `decision` |
| confidence | 0.95 |
| summary | "Team decided to use Supabase as the primary database after evaluating alternatives" |
| entities | `["Supabase", "Firebase", "PlanetScale", "PostgreSQL"]` |

### From Message 2 (JWT Auth)
| Field | Value |
|---|---|
| signal_type | `decision` |
| confidence | 0.95 |
| summary | "JWT authentication strategy adopted: 15-min access token, 7-day refresh token via Auth.js v5" |
| entities | `["JWT", "Auth.js", "authentication"]` |

### From Message 3 (Redis)
| Field | Value |
|---|---|
| signal_type | `decision` |
| confidence | 0.90 |
| summary | "Redis via Upstash selected for caching and rate limiting" |
| entities | `["Redis", "Upstash", "caching", "rate limiting"]` |

### From Message 4 (Pricing)
| Field | Value |
|---|---|
| signal_type | `decision` |
| confidence | 0.95 |
| summary | "Freemium pricing model confirmed: Free (100 calls/day), Pro ($49/mo, 10k calls)" |
| entities | `["pricing", "freemium", "Free tier", "Pro tier"]` |

### From Notion Page (Next.js)
| Field | Value |
|---|---|
| signal_type | `architecture` |
| confidence | 0.97 |
| summary | "Next.js 14 App Router chosen as frontend framework, deployed to Vercel" |
| entities | `["Next.js 14", "App Router", "Vercel", "SSR"]` |

---

## Wiki Files Created

After you click "Commit Approved Proposals", these markdown files appear on the `main` branch:

```
~/kk-demo-wiki/okf/
├── architecture/
│   ├── index.md
│   ├── supabase-primary-database.md         ← from Slack msg 1
│   ├── jwt-authentication-strategy.md       ← from Slack msg 2
│   ├── redis-upstash-caching.md             ← from Slack msg 3
│   └── nextjs-14-frontend-framework.md      ← from Notion page
├── product/
│   ├── index.md
│   └── freemium-pricing-model.md            ← from Slack msg 4
├── index.md                                 ← root knowledge map
└── log.md                                   ← audit trail
```

### Example — `okf/architecture/supabase-primary-database.md`

```markdown
---
type: concept.decision
title: Supabase as Primary Database
description: Team decided to use Supabase as the primary database after evaluating alternatives
domain: architecture
confidence: high
proposal_type: NEW
source_refs:
  - author: yasir.anis
    channel: kk-architecture
    platform: slack
approved_by: Yasir Anis
---

## Decision

The team selected **Supabase** as the primary database for Synapse Labs after evaluating Supabase, Firebase, and PlanetScale.

## Rationale

- Managed PostgreSQL with no infra overhead
- Built-in authentication layer eliminates a separate auth service
- Real-time subscriptions available for live dashboard features
- Decision approved by platform team

## Alternatives Considered

| Option | Reason Rejected |
|---|---|
| Firebase | NoSQL; schema flexibility not needed |
| PlanetScale | MySQL-compatible; Postgres ecosystem preferred |
```

### Example — `okf/log.md` (audit trail)

```markdown
# Change Log

## 2026-07-18 14:30 UTC — NEW: Supabase as Primary Database
- **Path:** `okf/architecture/supabase-primary-database.md`
- **Domain:** architecture
- **Approved by:** Yasir Anis
- **Commit:** `a1b2c3d`

## 2026-07-18 14:30 UTC — NEW: JWT Authentication Strategy
...
```

---

## On-Camera Talking Points

1. **"I just posted 5 messages to Slack and created a Notion page — the kind of decisions my team makes every day."**
2. **"Watch what happens when I run the pipeline."** ← run `run_pipeline.py`
3. **"The AI read all 5 messages and detected 5 knowledge signals."** ← show terminal output
4. **"Here's the review digest — all 5 are in the AUTO lane because the AI is highly confident."** ← show Streamlit
5. **"One click to commit."** ← click Commit Approved Proposals
6. **"Now let me show you the actual files that were created."** ← open the .md file in VS Code
7. **"And here's the audit trail."** ← open log.md
