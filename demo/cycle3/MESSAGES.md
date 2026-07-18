# Cycle 3 — Contradictions and Major Pivots

**When:** After Cycle 2 wiki is committed
**Context:** One month later. The team is making major architectural pivots that directly contradict
previously established decisions. This is the most powerful part of the demo — showing how
KnowledgeKeeper catches conflicts before they silently rot the knowledge base.

---

## What to Expect

| Message | Signal | Proposal Type | Existing File |
|---|---|---|---|
| Slack msg 1 | Supabase → PlanetScale migration | CONTRADICT | `supabase-primary-database.md` |
| Slack msg 2 | Next.js → Remix migration | CONTRADICT | `nextjs-14-frontend-framework.md` |
| Slack msg 3 | OpenTelemetry for observability | NEW | — |
| Slack msg 4 | Enterprise tier confirmed | SUPPLEMENT | `freemium-pricing-model.md` |
| Notion page | Incident response policy | NEW | — |

**This cycle will generate ATTN-lane proposals** — contradictions require manual human review in the digest UI. This is the key safety feature of KnowledgeKeeper.

---

## Step 1: Post These Messages

### Slack — #kk-architecture (Message 1)

```
Major architectural update: we are migrating away from Supabase to PlanetScale as our primary database. Supabase real-time subscriptions caused cascading failures at 10,000 concurrent connections during last week's load test. PlanetScale's MySQL-compatible branching model also fits our deployment workflow better. Migration is planned to start next sprint and complete within 6 weeks. The old Supabase decision is no longer valid.
```

---

### Slack — #kk-architecture (Message 2)

```
Frontend pivot confirmed after team retrospective. We are moving from Next.js to Remix. The App Router data loading model created too much complexity for our team and the nested layout system caused several production bugs. Remix's loader/action pattern is a better fit for our form-heavy dashboard. Migration will be incremental — new routes in Remix, existing routes migrated sprint by sprint. Next.js is deprecated.
```

---

### Slack — #kk-architecture (Message 3)

```
Observability decision: we are adopting OpenTelemetry as our standard for distributed tracing, metrics, and logging. All services will instrument using the OpenTelemetry SDK. Traces will go to Honeycomb, metrics to Prometheus, logs to Loki. This is mandatory for all new services starting this sprint.
```

---

### Slack — #kk-product (Message 4)

```
Enterprise tier is live. Pricing is $299 per month. Includes: SLA of 99.9% uptime, dedicated Slack support channel, SSO via SAML 2.0, custom usage limits, and quarterly business reviews. Available to sign up now. First three enterprise customers get 50% off for 6 months.
```

---

### Notion — "Architecture Decisions" database (Page 3)

Create a new page:

- **Title:** `Incident Response Policy`
- **Body:**
```
All production incidents must be classified as P0, P1, or P2 at time of acknowledgement. P0 incidents require a dedicated incident commander and must be resolved or mitigated within 2 hours. A post-mortem is mandatory for all P0 and P1 incidents and must be published within 48 hours of resolution. Post-mortems are blameless and posted to the #incidents Slack channel and the Notion runbook database. On-call rotation is one week per engineer, rotating every Monday at 09:00 UTC. The on-call engineer is responsible for acknowledgement within 15 minutes.
```

---

## Step 2: Run the Pipeline

```bash
python3 demo/run_pipeline.py
```

Expected output:
```
  Signals detected:  5
  Proposals created: 5
  Files staged:      5
```

---

## Step 3: Review in Digest UI — The KEY Demo Moment

```bash
python3 -m streamlit run knowledgekeeper/digest/ui.py --server.port 8080
```

**This is where the demo gets powerful.**

You will see THREE sections in the review digest:

### ATTN — Needs Review (2 proposals) — RED
- **"PlanetScale as Primary Database"** — type: CONTRADICT
  - The AI flagged this because it directly conflicts with `supabase-primary-database.md`
  - Shows the full body so you can see WHY it contradicts
  - You must explicitly click **Approve** to accept the contradiction

- **"Remix Frontend Framework"** — type: CONTRADICT
  - Conflicts with `nextjs-14-frontend-framework.md`
  - Requires explicit approval

### AUTO — High Confidence (2 proposals) — GREEN
- "OpenTelemetry Observability Standard" — NEW, high confidence
- "Incident Response Policy" — NEW, high confidence

### QUICK — One-click (1 proposal) — ORANGE
- "Enterprise Tier Pricing" — SUPPLEMENT to existing pricing concept

Approve all. Commit.

---

## What the LLM Detects

### From Message 1 (Supabase → PlanetScale)
| Field | Value |
|---|---|
| signal_type | `decision` |
| confidence | 0.97 |
| summary | "Team migrating from Supabase to PlanetScale due to real-time scaling failures" |
| entities | `["PlanetScale", "Supabase", "MySQL", "migration", "load test"]` |

**Reconciler decision:** `CONTRADICT` — existing concept `supabase-primary-database.md` says "use Supabase". New signal says "Supabase is no longer valid." Direct contradiction flagged → ATTN lane.

---

### From Message 2 (Next.js → Remix)
| Field | Value |
|---|---|
| signal_type | `decision` |
| confidence | 0.95 |
| summary | "Frontend migrating from Next.js to Remix; Next.js deprecated" |
| entities | `["Remix", "Next.js", "App Router", "migration", "deprecated"]` |

**Reconciler decision:** `CONTRADICT` — existing concept says "use Next.js 14". New signal says "Next.js is deprecated." Flagged → ATTN lane.

---

### From Message 3 (OpenTelemetry)
| Field | Value |
|---|---|
| signal_type | `architecture` |
| confidence | 0.95 |
| summary | "OpenTelemetry adopted as observability standard; traces to Honeycomb, metrics to Prometheus" |
| entities | `["OpenTelemetry", "Honeycomb", "Prometheus", "Loki", "distributed tracing"]` |

**Reconciler decision:** `NEW` — no existing observability concept

---

### From Message 4 (Enterprise tier)
| Field | Value |
|---|---|
| signal_type | `decision` |
| confidence | 0.93 |
| summary | "Enterprise tier launched at $299/month with SLA, SSO, dedicated support" |
| entities | `["Enterprise tier", "$299", "SLA", "SSO", "SAML"]` |

**Reconciler decision:** `SUPPLEMENT` — `freemium-pricing-model.md` exists but didn't mention Enterprise tier

---

### From Notion Page (Incident Response)
| Field | Value |
|---|---|
| signal_type | `policy` |
| confidence | 0.98 |
| summary | "Incident response policy: P0/P1/P2 classification, blameless post-mortems within 48h, 1-week on-call rotation" |
| entities | `["P0", "P1", "P2", "post-mortem", "on-call", "incident commander"]` |

**Reconciler decision:** `NEW` — no existing incident policy

---

## Wiki After Cycle 3

```
~/kk-demo-wiki/okf/
├── architecture/
│   ├── supabase-primary-database.md         ← superseded_by: planetscale-primary-database.md
│   ├── planetscale-primary-database.md      ← NEW (contradicts Supabase entry)
│   ├── jwt-authentication-strategy.md       ← unchanged
│   ├── redis-upstash-caching.md             ← unchanged
│   ├── nextjs-14-frontend-framework.md      ← superseded_by: remix-frontend-framework.md
│   ├── remix-frontend-framework.md          ← NEW (contradicts Next.js entry)
│   ├── api-rate-limiting-policy.md          ← unchanged
│   ├── deployment-pipeline.md              ← unchanged
│   └── opentelemetry-observability.md      ← NEW
├── product/
│   └── freemium-pricing-model.md           ← SUPPLEMENTED with Enterprise tier
├── operations/
│   └── incident-response-policy.md         ← NEW
├── index.md                                ← 10 total concepts across 3 domains
└── log.md                                  ← 5 new entries
```

### Example — `okf/architecture/planetscale-primary-database.md`

```markdown
---
type: concept.decision
title: PlanetScale as Primary Database
description: Team migrating from Supabase to PlanetScale due to real-time scaling failures
domain: architecture
confidence: high
proposal_type: CONTRADICT
supersedes: okf/architecture/supabase-primary-database.md
approved_by: Yasir Anis
---

## Decision

The team is migrating from **Supabase to PlanetScale** (MySQL-compatible) as the primary database.

## Reason for Change

Supabase real-time subscriptions caused cascading failures at 10,000+ concurrent connections.
PlanetScale's database branching model also aligns better with the team's GitOps deployment workflow.

## Migration Plan

- Sprint 1: Schema migration and dual-write
- Sprints 2-5: Incremental traffic shift
- Sprint 6: Supabase decommission

## Supersedes

`okf/architecture/supabase-primary-database.md` — Supabase decision is no longer valid.
```

---

## On-Camera Talking Points

1. **"A month has passed. The team made some big calls — they're switching databases and frontend frameworks."**
2. **"This is the hardest part of knowledge management: when old decisions become wrong."**
3. **"Watch the digest. Two proposals are in the ATTN lane, highlighted in red."** ← show Streamlit
4. **"The AI caught these contradictions automatically. It read the existing wiki, saw 'use Supabase', and flagged the new message that says 'Supabase is no longer valid'."**
5. **"I have to explicitly approve these — I can't auto-commit a contradiction. That's intentional."**
6. **"After approval, the old Supabase file still exists but it now has a `superseded_by` field pointing to the new PlanetScale entry. Nothing is silently deleted. Everything has a git commit hash."**
7. **"That's the whole point: every fact your AI knows has a git commit hash on it."**
