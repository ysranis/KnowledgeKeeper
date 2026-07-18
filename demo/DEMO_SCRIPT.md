# KnowledgeKeeper — Full Video Demo Script

**Target length:** 8-12 minutes
**Audience:** Engineering leaders, AI-native teams, developer tool enthusiasts

---

## Before You Hit Record

- [ ] Complete `SETUP.md` — Slack bot connected, Notion integration linked
- [ ] Wiki repo is fresh (`~/kk-demo-wiki/` initialised but empty)
- [ ] Streamlit UI is NOT running yet (you'll launch it on camera)
- [ ] VS Code open with `~/kk-demo-wiki/` in the sidebar
- [ ] Terminal open at the KnowledgeKeeper project directory, venv activated
- [ ] Browser at `localhost:8080` (tab ready but will show error — that's OK)
- [ ] Slack workspace open with `#kk-architecture` and `#kk-product` channels visible
- [ ] Notion page open showing the "Architecture Decisions" database (empty)
- [ ] Font size bumped up for readability

---

## INTRO (0:00 - 1:00)

**[SCREEN: Clean desktop or slide with KnowledgeKeeper logo]**

> "Every AI coding tool — Claude Code, Cursor, Copilot — is only as smart as the context you give it.
> But here's the problem: your team's most important decisions live in Slack threads and Notion pages,
> and none of that ever makes it into your AI's context window."
>
> "KnowledgeKeeper is an open-source pipeline that changes that.
> It watches your Slack channels and Notion databases, uses AI to detect knowledge signals,
> and automatically turns them into a versioned, git-tracked wiki
> that your AI coding tools can read via MCP."
>
> "The tagline: every fact your AI knows has a git commit hash on it."
>
> "Let me show you how it works with a real demo — real Slack, real Notion, three cycles."

---

## SETUP OVERVIEW (1:00 - 1:45)

**[SCREEN: Split — Slack App config page on left, terminal on right]**

> "Setup is a one-time thing. You create a Slack app, give it read permissions on your channels,
> create a Notion integration, point it at a database — and write one config file."

**[SCREEN: Show `~/.knowledgekeeper/config.yaml` in editor — blur the tokens]**

> "This is the entire config. Repo path, Slack token, Notion token, which channels to watch,
> which Notion databases to index, and which LLM to use.
> I'm using Ollama with qwen3 locally — fully private, zero data egress.
> You can swap in Claude Haiku in one line if you want faster processing."

---

## CYCLE 1 — Building the Knowledge Base (1:45 - 4:30)

### Post the Messages (1:45 - 2:30)

**[SCREEN: Slack — #kk-architecture channel]**

> "Let's start from zero. My team has just made five foundational decisions this week.
> I'm going to post them as they would naturally happen — Slack messages and a Notion page."

**[TYPE each Slack message — pause briefly after each so viewers can read]**

Post to `#kk-architecture`:
- Message 1: Supabase decision
- Message 2: JWT auth decision
- Message 3: Redis caching decision

Post to `#kk-product`:
- Message 4: Pricing model

**[SWITCH to Notion]**

> "And one formal architecture decision document in Notion."

Create the Next.js page in the Notion database.

---

### Run the Pipeline (2:30 - 3:15)

**[SCREEN: Terminal]**

> "Now I run the pipeline. This pulls everything from Slack and Notion since the last run,
> sends it to the LLM in batches, and stages the results."

```bash
python3 demo/run_pipeline.py
```

**[While it runs:]**
> "The LLM is reading all five messages right now.
> It's looking for signals — decisions, policies, architecture choices, metrics, risks.
> Anything worth storing in a knowledge base."

**[When output appears:]**
> "Five signals detected. Five proposals staged. Let's review them."

---

### Review + Approve (3:15 - 4:30)

**[SCREEN: Browser — localhost:8080]**

```bash
python3 -m streamlit run knowledgekeeper/digest/ui.py --server.port 8080
```

> "This is the review digest. Sarah, our Head of Product, gets this link every morning.
> All five proposals are in the AUTO lane — green — because the AI is highly confident
> in every one of these."

**[Point to each proposal]**
> "Supabase as primary database. JWT authentication strategy. Redis caching.
> Freemium pricing model. Next.js frontend. Clean summaries, correct domains."

**[Click Commit Approved Proposals]**
> "One click."

**[SWITCH to VS Code showing the wiki files]**
> "And here's what just happened."

**[Open `okf/architecture/supabase-primary-database.md`]**
> "A structured Markdown file. YAML frontmatter with the domain, confidence level,
> source references — who said it, in which Slack channel, at what timestamp.
> Then the body the AI wrote."

**[Open `okf/log.md`]**
> "And an audit trail. Every change, who approved it, what commit hash it's on.
> If your AI gives you wrong information about your database choice,
> you can trace it back to this line."

---

## CYCLE 2 — Knowledge Evolves (4:30 - 7:00)

### Post the Messages (4:30 - 5:15)

**[SCREEN: Slack]**

> "Two weeks later. The team has refined some decisions.
> The security team tightened our JWT token expiry after a pentest.
> We added an in-memory cache layer on top of Redis.
> The pricing team cut the Free tier to manage costs.
> And we formalised our deployment pipeline."

Post Cycle 2 messages (all 4 Slack + 1 Notion page).

---

### Run + Review (5:15 - 7:00)

**[SCREEN: Terminal]**

```bash
python3 demo/run_pipeline.py
```

**[SCREEN: Streamlit]**

> "Now look at the digest — it's different this time."

> "We have a mix. Two proposals in the QUICK lane — orange — these are updates and supplements.
> Two in the AUTO lane — brand new concepts the AI detected."

**[Point to QUICK lane items]**
> "The JWT entry — the AI knows there's already a JWT concept in the wiki.
> It's not creating a new one. It's proposing an UPDATE — the expiry changed from 15 to 5 minutes.
> Same for the pricing entry — 100 calls reduced to 50."

**[Point to AUTO lane items]**
> "These two are genuinely new — rate limiting policy and the deployment pipeline.
> The AI didn't find any existing concept that covers these, so it proposes a NEW entry."

**[Approve and commit]**

**[SWITCH to VS Code]**
> "The JWT file has been updated in place. The log shows the change history.
> The index shows we now have 7 concepts across 3 domains."

---

## CYCLE 3 — Contradictions and Pivots (7:00 - 9:30)

### Post the Messages (7:00 - 7:45)

**[SCREEN: Slack]**

> "One month later. The team is making some big calls.
> We're replacing our database. We're replacing our frontend framework.
> These directly contradict decisions that are already in the wiki."

Post Cycle 3 messages (4 Slack + 1 Notion).

---

### Run + Review (7:45 - 9:30)

**[SCREEN: Terminal + then Streamlit]**

```bash
python3 demo/run_pipeline.py
```

> "Watch the digest carefully."

**[SCREEN: Streamlit — RED ATTN section appears at the top]**

> "Two proposals in the ATTN lane. Red. This is the AI raising its hand."
>
> "The Supabase migration message — the AI read the existing wiki, saw we have a concept
> saying 'use Supabase', and flagged the new message saying 'Supabase is no longer valid'
> as a CONTRADICTION. It will not auto-commit this. It cannot QUICK-approve it.
> I have to explicitly read it and click Approve."

**[Expand the ATTN card — show the body]**
> "It shows me the full proposed content so I can verify the AI got it right
> before I commit it to the knowledge base."

**[Approve both ATTN items]**

> "Same for the Next.js → Remix migration."

**[Click Commit Approved Proposals]**

**[SWITCH to VS Code]**
> "Now look at what happened to the old Supabase file."

**[Open `supabase-primary-database.md`]**
> "It still exists. We don't delete history — that would break git blame.
> But it now has a `superseded_by` field pointing to the new PlanetScale entry.
> Your AI IDE will see both files and understand which one is current."

**[Show the log]**
> "The log shows every change — including the contradiction and who approved it."

---

## MCP PAYOFF (9:30 - 11:00)

**[SCREEN: Terminal]**

> "Now for the payoff. All of this wiki is being served via MCP —
> the Model Context Protocol — so your AI coding tool can query it."

```bash
python3 -m knowledgekeeper.mcp.server
```

**[SCREEN: Show the Claude Code / Cursor MCP config]**

> "Add this three-line config to Claude Code or Cursor,
> and your AI assistant now has direct access to your team's knowledge base."

**[SCREEN: Switch to Claude Code / your AI IDE]**

Ask your AI: *"What database are we using and why did we change from Supabase?"*

> "Watch what happens. The AI calls `get_knowledge_map` to orient itself,
> then `read_concept` on the PlanetScale entry,
> and gives me a grounded answer — with the git commit hash it learned this from."

> "No hallucination. No stale context. Every fact has a source."

---

## CLOSE (11:00 - 12:00)

**[SCREEN: GitHub repo page]**

> "KnowledgeKeeper is fully open source under Apache 2.0.
> Local-first — your messages never leave your machine unless you choose Claude Haiku over Ollama.
> You own the wiki repo. You own the git history. Zero vendor lock-in."
>
> "If this resonates, star the repo, try the happy-path test script,
> and let me know what connectors you want next — Jira, Linear, GitHub Discussions."
>
> "Every fact your AI knows. Has a git commit hash on it."

---

## EDITING NOTES

- Cut the pipeline wait time — show the `run_pipeline.py` command, then jump cut to the result
- Add text overlays on screen when pointing to Streamlit lanes (AUTO / QUICK / ATTN)
- Subtitle the "every fact has a git commit hash" line — it's the hook
- B-roll suggestion: slow zoom into the `.md` file + git log in the terminal
- Keep each cycle intro tight — the demo message posting can be sped up 1.5x in editing
