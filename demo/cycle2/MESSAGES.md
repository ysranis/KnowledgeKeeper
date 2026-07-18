# Cycle 2 — Knowledge Evolves

**When:** After Cycle 1 wiki is committed
**Context:** Two weeks have passed. The team has refined some decisions and made new ones.
This cycle demonstrates UPDATE, SUPPLEMENT, and new NEW entries — the wiki grows intelligently.

---

## What to Expect

| Message | Signal | Proposal Type | Existing File |
|---|---|---|---|
| Slack msg 1 | Auth token expiry tightened | UPDATE | `jwt-authentication-strategy.md` |
| Slack msg 2 | In-memory cache added on top of Redis | SUPPLEMENT | `redis-upstash-caching.md` |
| Slack msg 3 | API rate limiting policy | NEW | — |
| Slack msg 4 | Free tier API limit cut | UPDATE | `freemium-pricing-model.md` |
| Notion page 1 | Deployment pipeline decision | NEW | — |

---

## Step 1: Post These Messages

### Slack — #kk-architecture (Message 1)

```
Security update following our penetration test: JWT access token expiry is changing from 15 minutes to 5 minutes. The refresh token stays at 7 days. Auth.js v5 config will be updated this sprint. All client apps need to handle silent refresh more aggressively now.
```

---

### Slack — #kk-architecture (Message 2)

```
We are adding an in-memory LRU cache layer on top of Redis for our hottest API paths. Using node-lru-cache with a 30-second TTL. Redis remains the source of truth for distributed state and rate limit counters. This is a performance supplement, not a replacement.
```

---

### Slack — #kk-architecture (Message 3)

```
Rate limiting policy is now formalised. Pro tier: 1000 requests per minute. Free tier: 100 requests per minute. Limits are enforced at the API gateway using Redis counters. Clients that exceed limits receive a 429 with a Retry-After header. This applies to all public API endpoints.
```

---

### Slack — #kk-product (Message 4)

```
Pricing update: we are reducing the Free tier from 100 API calls per day to 50 calls per day, effective next Monday. Infrastructure costs are higher than projected. Pro tier remains at $49/month for 10,000 calls. Existing Free users will be notified by email.
```

---

### Notion — "Architecture Decisions" database (Page 2)

Create a new page:

- **Title:** `Deployment Pipeline Decision`
- **Body:**
```
Our deployment pipeline is now finalised. GitHub Actions handles all CI. The frontend (Next.js) deploys automatically to Vercel on every push to main. The backend API deploys to Railway. Preview deployments are created for every pull request to allow QA before merge. Production deployments require a passing test suite and at least one approved review. Rollbacks are done via Railway's one-click rollback feature.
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

## Step 3: Review in Digest UI

```bash
python3 -m streamlit run knowledgekeeper/digest/ui.py --server.port 8080
```

You will now see a **mixed** review queue:

- **AUTO lane** (green): NEW concepts (rate limiting, deployment pipeline)
- **QUICK lane** (orange): UPDATE and SUPPLEMENT proposals — one-click approve
- No ATTN lane this cycle (no contradictions)

Approve all and commit.

---

## What the LLM Detects

### From Message 1 (JWT update)
| Field | Value |
|---|---|
| signal_type | `decision` |
| confidence | 0.93 |
| summary | "JWT access token expiry tightened from 15 to 5 minutes after security audit" |
| entities | `["JWT", "access token", "5 minutes", "penetration test"]` |

**Reconciler decision:** `UPDATE` — matches existing `jwt-authentication-strategy.md` (same entities: JWT, Auth.js)

---

### From Message 2 (LRU cache)
| Field | Value |
|---|---|
| signal_type | `architecture` |
| confidence | 0.85 |
| summary | "In-memory LRU cache added as a hot-path layer on top of Redis" |
| entities | `["node-lru-cache", "Redis", "in-memory cache", "LRU"]` |

**Reconciler decision:** `SUPPLEMENT` — matches `redis-upstash-caching.md` (Redis entities overlap), adds detail

---

### From Message 3 (Rate limits)
| Field | Value |
|---|---|
| signal_type | `policy` |
| confidence | 0.95 |
| summary | "Rate limiting policy: 1000 req/min Pro, 100 req/min Free, enforced via Redis at API gateway" |
| entities | `["rate limiting", "429", "Retry-After", "Redis"]` |

**Reconciler decision:** `NEW` — no existing concept covers rate limits as a policy

---

### From Message 4 (Pricing cut)
| Field | Value |
|---|---|
| signal_type | `decision` |
| confidence | 0.92 |
| summary | "Free tier reduced from 100 to 50 API calls/day due to infrastructure cost pressure" |
| entities | `["Free tier", "50 calls/day", "pricing", "infrastructure costs"]` |

**Reconciler decision:** `UPDATE` — matches `freemium-pricing-model.md` (pricing + Free tier entities)

---

### From Notion Page (Deployment)
| Field | Value |
|---|---|
| signal_type | `architecture` |
| confidence | 0.97 |
| summary | "Deployment pipeline: GitHub Actions CI, Vercel (frontend), Railway (backend), PR previews required" |
| entities | `["GitHub Actions", "Vercel", "Railway", "preview deployments"]` |

**Reconciler decision:** `NEW` — no existing deployment concept

---

## Wiki After Cycle 2

```
~/kk-demo-wiki/okf/
├── architecture/
│   ├── supabase-primary-database.md         ← unchanged from Cycle 1
│   ├── jwt-authentication-strategy.md       ← UPDATED (5-min expiry)
│   ├── redis-upstash-caching.md             ← SUPPLEMENTED (LRU layer added)
│   ├── nextjs-14-frontend-framework.md      ← unchanged from Cycle 1
│   ├── api-rate-limiting-policy.md          ← NEW
│   └── deployment-pipeline.md              ← NEW
├── product/
│   └── freemium-pricing-model.md            ← UPDATED (50 calls/day)
├── index.md                                 ← reflects 7 total concepts
└── log.md                                   ← 5 new entries added
```

### Example — Updated `jwt-authentication-strategy.md`

```markdown
---
type: concept.decision
title: JWT Authentication Strategy
description: JWT access token expiry tightened to 5 minutes after security audit
domain: architecture
confidence: high
proposal_type: UPDATE
supersedes: null
---

## Decision

**Access token expiry: 5 minutes** (updated from 15 minutes — security audit finding)
**Refresh token: 7 days** (unchanged)
Auth.js v5 handles token lifecycle and silent refresh.

## Change History

- 2026-07-04: Initial decision — 15-minute access tokens
- 2026-07-18: Updated to 5 minutes following penetration test
```

---

## On-Camera Talking Points

1. **"Two weeks have passed. New messages came in — some refining old decisions, some brand new."**
2. **"The AI doesn't just add new entries blindly. It reads the existing wiki and figures out what changed."**
3. **"Here in the digest you can see the difference — UPDATE, SUPPLEMENT, and NEW proposals all in one queue."**
4. **"The JWT entry got updated with the new expiry. The Redis entry got supplemented — it now mentions both Redis and the LRU cache."**
5. **"Two completely new concepts were added — rate limiting policy and the deployment pipeline."**
6. **"One commit. The wiki evolves with the team."**
