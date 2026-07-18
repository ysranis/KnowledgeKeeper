import re
import click
from pathlib import Path
from knowledgekeeper.config import Config, load_config, save_config
from knowledgekeeper.db.store import Store
from knowledgekeeper.git_ops.manager import GitManager
from knowledgekeeper.okf.index_builder import rebuild_index

DEFAULT_CONFIG = str(Path.home() / ".knowledgekeeper" / "config.yaml")


def _extract_notion_db_id(raw: str) -> str:
    """Extract a Notion database ID from a URL or raw ID string and normalise to UUID format."""
    clean = raw.strip().replace("-", "")
    m = re.search(r"([0-9a-f]{32})", clean, re.IGNORECASE)
    if m:
        c = m.group(1).lower()
        return f"{c[0:8]}-{c[8:12]}-{c[12:16]}-{c[16:20]}-{c[20:32]}"
    return raw.strip()


@click.group()
def app():
    """KnowledgeKeeper — Git-backed AI knowledge pipeline."""


@app.command()
@click.option("--config", default=DEFAULT_CONFIG, help="Config file path")
def init(config):
    """Guided setup wizard — connects Slack, Notion, and initialises your wiki."""
    click.echo("\n" + "=" * 60)
    click.echo("  KnowledgeKeeper — Setup Wizard")
    click.echo("=" * 60)
    click.echo("\nThis wizard will connect your Slack workspace and Notion")
    click.echo("account, then initialise your local knowledge wiki.\n")

    # ── STEP 1: Wiki repo path ────────────────────────────────────────
    click.echo("─" * 60)
    click.echo("STEP 1: Wiki Repository")
    click.echo("─" * 60)
    click.echo("Where should your knowledge wiki be stored? A local git")
    click.echo("repository will be created at this path.\n")
    default_repo = str(Path.home() / "knowledgekeeper-okf")
    repo_path = click.prompt("  Wiki repo path", default=default_repo).strip()

    # ── STEP 2: Slack bot token ───────────────────────────────────────
    click.echo("\n" + "─" * 60)
    click.echo("STEP 2: Connect Slack")
    click.echo("─" * 60)
    click.echo("  1. Go to  https://api.slack.com/apps")
    click.echo("  2. Click 'Create New App' → 'From scratch'")
    click.echo("     Name it 'KnowledgeKeeper', choose your workspace")
    click.echo("  3. Sidebar → 'OAuth & Permissions' → 'Bot Token Scopes'")
    click.echo("     Add:  channels:history   channels:read   users:read")
    click.echo("  4. Scroll up → 'Install to Workspace' → Allow")
    click.echo("  5. Copy the 'Bot User OAuth Token' (starts with xoxb-)\n")

    slack_token = click.prompt("  Slack Bot Token (xoxb-...)", default="").strip()
    if slack_token:
        try:
            from slack_sdk import WebClient
            auth = WebClient(token=slack_token).auth_test()
            click.echo(f"  Connected as '{auth['user']}' in workspace '{auth['team']}'")
        except Exception as e:
            click.echo(f"  Warning: could not validate token ({e})")
            click.echo("  You can fix this later by editing ~/.knowledgekeeper/config.yaml")

    click.echo()
    click.echo("  Which channels should KnowledgeKeeper monitor?")
    click.echo("  Enter names without the # prefix.")
    click.echo("  Run  /invite @KnowledgeKeeper  in each channel first.\n")
    channels_input = click.prompt(
        "  Channels (comma-separated, e.g. engineering,product)", default="general"
    ).strip()
    slack_channels = [c.strip().lstrip("#") for c in channels_input.split(",") if c.strip()]

    # ── STEP 3: Notion token ──────────────────────────────────────────
    click.echo("\n" + "─" * 60)
    click.echo("STEP 3: Connect Notion")
    click.echo("─" * 60)
    click.echo("  1. Go to  https://www.notion.so/my-integrations")
    click.echo("  2. Click '+ New integration'")
    click.echo("     Name it 'KnowledgeKeeper', select your workspace")
    click.echo("     Enable 'Read content'")
    click.echo("  3. Click 'Submit'")
    click.echo("  4. Copy the 'Internal Integration Token' (starts with secret_)\n")

    notion_token = click.prompt("  Notion Token (secret_...)", default="").strip()
    if notion_token:
        try:
            from notion_client import Client
            Client(auth=notion_token).users.me()
            click.echo("  Connected to Notion")
        except Exception as e:
            click.echo(f"  Warning: could not validate token ({e})")
            click.echo("  You can fix this later by editing ~/.knowledgekeeper/config.yaml")

    click.echo()
    click.echo("  Paste the URL or ID of each Notion database to monitor.")
    click.echo("  For each database:")
    click.echo("    1. Open it in Notion")
    click.echo("    2. Click '...' (top right) → Connections → Add KnowledgeKeeper")
    click.echo("    3. Copy the browser URL\n")

    db_input = click.prompt(
        "  Notion Database URL(s) or ID(s) (comma-separated, Enter to skip)", default=""
    ).strip()
    notion_databases = []
    if db_input:
        for raw in db_input.split(","):
            db_id = _extract_notion_db_id(raw.strip())
            if db_id:
                notion_databases.append(db_id)
                click.echo(f"  Database ID: {db_id}")

    # ── STEP 4: AI model ──────────────────────────────────────────────
    click.echo("\n" + "─" * 60)
    click.echo("STEP 4: AI Model")
    click.echo("─" * 60)
    click.echo("  1 → Ollama (local, free, private)")
    click.echo("      Requires Ollama: https://ollama.com")
    click.echo("      Then run: ollama pull qwen3:4b")
    click.echo("  2 → Anthropic Claude Haiku (cloud, faster, ~$1.50/month)")
    click.echo("      Requires API key from https://console.anthropic.com\n")

    model_choice = click.prompt("  Provider (ollama/anthropic)", default="ollama").strip().lower()
    anthropic_key = ""
    if model_choice == "anthropic":
        anthropic_key = click.prompt("  Anthropic API Key (sk-ant-...)", default="").strip()
        model_name = "claude-haiku-4-5-20251001"
    else:
        model_choice = "ollama"
        model_name = "qwen3:4b"

    # ── STEP 5: Reviewer name ─────────────────────────────────────────
    click.echo("\n" + "─" * 60)
    click.echo("STEP 5: Your Details")
    click.echo("─" * 60)
    reviewer_name = click.prompt(
        "  Your name (used in git commits and approval records)", default=""
    ).strip()

    # ── STEP 6: Optional Slack DM notifications ───────────────────────
    click.echo("\n" + "─" * 60)
    click.echo("STEP 6: Morning Notifications (optional)")
    click.echo("─" * 60)
    click.echo("  KnowledgeKeeper can send a Slack DM at 08:00 each morning")
    click.echo("  with a link to the daily review digest.")
    click.echo("  Press Enter to skip.\n")

    slack_review_channel = click.prompt(
        "  Slack channel/user for DMs (or Enter to skip)", default=""
    ).strip()
    slack_bot_token = ""
    if slack_review_channel:
        slack_bot_token = click.prompt(
            "  Slack Bot Token for DMs (Enter to reuse token above)",
            default=slack_token,
        ).strip()

    # ── SAVE CONFIG ───────────────────────────────────────────────────
    click.echo("\n" + "─" * 60)
    click.echo("Saving configuration...")
    cfg = Config(
        repo_path=repo_path,
        slack_token=slack_token,
        notion_token=notion_token,
        slack_channels=slack_channels,
        notion_databases=notion_databases,
        model_provider=model_choice,
        model_name=model_name,
        anthropic_api_key=anthropic_key,
        reviewer_name=reviewer_name,
        slack_review_channel=slack_review_channel,
        slack_bot_token=slack_bot_token,
    )
    save_config(cfg, config)
    click.echo(f"  Config saved → {config}")

    # ── BOOTSTRAP WIKI REPO ───────────────────────────────────────────
    click.echo("  Initialising wiki repository...")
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
        pass  # already committed on a re-run
    rebuild_index(cfg.repo_path, gm)
    click.echo(f"  Wiki repo ready → {cfg.repo_path}")

    click.echo("\n" + "=" * 60)
    click.echo("  Setup complete!")
    click.echo("=" * 60)
    click.echo("""
Next steps:

  Open the review digest (Streamlit UI):
    python3 -m streamlit run knowledgekeeper/digest/ui.py --server.port 8080

  Run a pipeline cycle manually:
    python3 demo/run_pipeline.py

  Start the nightly scheduler:
    knowledgekeeper start
""")


@app.command()
@click.option("--config", default=DEFAULT_CONFIG)
def start(config):
    """Start the nightly pipeline scheduler."""
    cfg = load_config(config)
    from knowledgekeeper.scheduler import start_scheduler
    click.echo("Starting KnowledgeKeeper scheduler (Ctrl+C to stop)...")
    start_scheduler(cfg)


@app.command()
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
    app()
