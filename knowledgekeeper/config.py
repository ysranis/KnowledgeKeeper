from __future__ import annotations
from dataclasses import dataclass, field, asdict
from pathlib import Path
import yaml

DEFAULT_CONFIG_PATH = Path.home() / ".knowledgekeeper" / "config.yaml"


@dataclass
class Config:
    repo_path: str
    slack_token: str
    notion_token: str
    slack_channels: list[str] = field(default_factory=list)
    notion_databases: list[str] = field(default_factory=list)
    model_provider: str = "ollama"
    model_name: str = "qwen3:4b"
    anthropic_api_key: str = ""
    slack_bot_token: str = ""
    slack_review_channel: str = ""
    reviewer_name: str = ""


def load_config(path: str | None = None) -> Config:
    cfg_path = Path(path) if path else DEFAULT_CONFIG_PATH
    with open(cfg_path) as f:
        data = yaml.safe_load(f)
    return Config(**{k: v for k, v in data.items() if k in Config.__dataclass_fields__})


def save_config(config: Config, path: str | None = None) -> None:
    cfg_path = Path(path) if path else DEFAULT_CONFIG_PATH
    cfg_path.parent.mkdir(parents=True, exist_ok=True)
    with open(cfg_path, "w") as f:
        yaml.dump(asdict(config), f, default_flow_style=False)
