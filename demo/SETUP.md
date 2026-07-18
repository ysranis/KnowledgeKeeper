# KnowledgeKeeper Demo — Slack + Notion Setup

Complete this ONCE before recording. Takes about 20 minutes.

---

## Part 1 — Slack Setup

### Step 1: Create a Slack App

1. Go to https://api.slack.com/apps
2. Click **Create New App** → **From scratch**
3. Name: `KnowledgeKeeper`
4. Workspace: select your demo workspace
5. Click **Create App**

### Step 2: Add OAuth Scopes

In the left sidebar click **OAuth & Permissions** → scroll to **Bot Token Scopes** → Add:

| Scope | Why |
|---|---|
| `channels:history` | Read messages from public channels |
| `channels:read` | List channels to find the right IDs |
| `users:read` | Resolve user IDs to names |
| `groups:history` | Read private channel messages (optional) |

### Step 3: Install the App

1. Scroll up on the same page → click **Install to Workspace**
2. Click **Allow**
3. Copy the **Bot User OAuth Token** — it starts with `xoxb-`

### Step 4: Create Demo Channels

In your Slack workspace, create two public channels:
- `#kk-architecture`
- `#kk-product`

Then invite the bot to both:
```
/invite @KnowledgeKeeper
```
(Type this in each channel)

### Step 5: Note your Bot Token

```
SLACK_TOKEN=xoxb-YOUR-TOKEN-HERE
SLACK_CHANNELS=kk-architecture,kk-product
```

---

## Part 2 — Notion Setup

### Step 1: Create a Notion Integration

1. Go to https://www.notion.so/my-integrations
2. Click **+ New integration**
3. Name: `KnowledgeKeeper`
4. Associated workspace: your demo workspace
5. Capabilities: check **Read content**, **Update content**
6. Click **Submit**
7. Copy the **Internal Integration Token** — it starts with `secret_`

### Step 2: Create a Demo Database in Notion

1. In Notion, create a new page called **"KK Demo — Architecture Decisions"**
2. Add a **Database — Inline** block on that page
3. Name the database **"Architecture Decisions"**
4. Make sure it has at least a **Name** (title) column — this is the default

### Step 3: Connect the Integration to Your Database

1. Open the database page in Notion
2. Click the `...` menu (top right) → **Connections** → **Add connections**
3. Find and select **KnowledgeKeeper**
4. Click **Confirm**

### Step 4: Get the Database ID

The database ID is in the URL when you open the database:
```
https://www.notion.so/YOUR-WORKSPACE/XXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXX?v=...
                                     ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
                                     This 32-character string is the database ID
```

Format it with dashes: `xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx`

```
NOTION_TOKEN=secret_YOUR-TOKEN-HERE
NOTION_DATABASE_ID=xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx
```

---

## Part 3 — Configure KnowledgeKeeper

### Step 1: Initialize the wiki repo

```bash
mkdir ~/kk-demo-wiki
cd "/Users/yasiranis/Documents/My Projects/KnowledgeKeeper"
source venv/bin/activate
```

### Step 2: Write the config file

Create `~/.knowledgekeeper/config.yaml`:

```yaml
repo_path: /Users/YOUR_USERNAME/kk-demo-wiki
slack_token: xoxb-YOUR-SLACK-BOT-TOKEN
notion_token: secret_YOUR-NOTION-TOKEN
slack_channels:
  - kk-architecture
  - kk-product
notion_databases:
  - xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx
model_provider: ollama
model_name: qwen3:4b
anthropic_api_key: ""
reviewer_name: "Your Name"
slack_bot_token: ""
slack_review_channel: ""
```

Replace all placeholder values.

### Step 3: Bootstrap the wiki repo

```bash
python3 -c "
from knowledgekeeper.config import load_config
from knowledgekeeper.git_ops.manager import GitManager
from pathlib import Path

cfg = load_config()
gm = GitManager(cfg.repo_path)
gm.ensure_repo()
okf = Path(cfg.repo_path) / 'okf'
okf.mkdir(exist_ok=True)
(okf / 'index.md').write_text('# Knowledge Map\n\n_Empty — no concepts yet._\n')
(okf / 'log.md').write_text('# Change Log\n\n')
(Path(cfg.repo_path) / '.kk').mkdir(exist_ok=True)
gm.repo.index.add(['okf/index.md', 'okf/log.md'])
gm.repo.index.commit('chore: init OKF bundle')
print('Wiki repo ready at', cfg.repo_path)
"
```

### Step 4: Verify connectivity

```bash
# Test Slack connection
python3 -c "
from slack_sdk import WebClient
import os, yaml
cfg = yaml.safe_load(open(os.path.expanduser('~/.knowledgekeeper/config.yaml')))
c = WebClient(token=cfg['slack_token'])
print(c.auth_test())
"

# Test Notion connection
python3 -c "
from notion_client import Client
import os, yaml
cfg = yaml.safe_load(open(os.path.expanduser('~/.knowledgekeeper/config.yaml')))
c = Client(auth=cfg['notion_token'])
print(c.users.me())
"
```

Both should print a JSON response without errors.

---

## Part 4 — Faster Demo Option (Anthropic Claude)

If qwen3:4b is too slow on camera (3-5 min per cycle), use Claude Haiku instead:

```yaml
model_provider: anthropic
model_name: claude-haiku-4-5-20251001
anthropic_api_key: sk-ant-YOUR-KEY
```

This reduces each pipeline run to under 30 seconds.

---

## Setup Complete

Once all four steps pass, move on to `cycle1/MESSAGES.md`.
