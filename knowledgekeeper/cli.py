import click
from pathlib import Path
from knowledgekeeper.config import Config, load_config, save_config
from knowledgekeeper.db.store import Store
from knowledgekeeper.git_ops.manager import GitManager
from knowledgekeeper.okf.index_builder import rebuild_index

DEFAULT_CONFIG = str(Path.home() / ".knowledgekeeper" / "config.yaml")


@click.group()
def app():
    """KnowledgeKeeper — Git-backed AI knowledge pipeline."""


@app.command()
@click.option("--config", default=DEFAULT_CONFIG, help="Config file path")
def init(config):
    """Interactive setup wizard."""
    click.echo("KnowledgeKeeper Setup\n")
    repo_path = click.prompt("OKF Git repo path", default=str(Path.home() / "knowledgekeeper-okf"))
    slack_token = click.prompt("Slack user token (xoxp-...)", default="")
    notion_token = click.prompt("Notion integration token", default="")
    slack_channels = click.prompt("Slack channels (comma-separated)", default="general").split(",")
    notion_databases = click.prompt("Notion database IDs (comma-separated)", default="").split(",")
    reviewer_name = click.prompt("Your name (for git commits)", default="")
    slack_review_channel = click.prompt("Slack channel for review DMs", default="")
    slack_bot_token = click.prompt("Slack bot token (xoxb-..., for DMs)", default="")

    cfg = Config(
        repo_path=repo_path.strip(),
        slack_token=slack_token.strip(),
        notion_token=notion_token.strip(),
        slack_channels=[c.strip() for c in slack_channels if c.strip()],
        notion_databases=[d.strip() for d in notion_databases if d.strip()],
        reviewer_name=reviewer_name.strip(),
        slack_review_channel=slack_review_channel.strip(),
        slack_bot_token=slack_bot_token.strip(),
    )
    save_config(cfg, config)

    # Bootstrap OKF repo
    gm = GitManager(cfg.repo_path)
    gm.ensure_repo()
    rebuild_index(cfg.repo_path, gm)
    click.echo(f"\nConfig saved to {config}")
    click.echo(f"OKF repo initialised at {cfg.repo_path}")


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
