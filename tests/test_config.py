import os
import tempfile
import pytest
from knowledgekeeper.config import Config, load_config, save_config


def test_load_config_from_yaml(tmp_path):
    cfg_file = tmp_path / "config.yaml"
    cfg_file.write_text(
        "repo_path: /tmp/kk\n"
        "slack_token: xoxb-test\n"
        "notion_token: secret_test\n"
        "slack_channels:\n  - general\n"
        "notion_databases:\n  - db123\n"
    )
    cfg = load_config(str(cfg_file))
    assert cfg.repo_path == "/tmp/kk"
    assert cfg.slack_token == "xoxb-test"
    assert cfg.model_name == "qwen3:4b"  # default


def test_save_and_reload_config(tmp_path):
    cfg_file = str(tmp_path / "config.yaml")
    cfg = Config(
        repo_path="/tmp/kk",
        slack_token="xoxb-1",
        notion_token="secret-1",
        slack_channels=["eng"],
        notion_databases=["db-a"],
    )
    save_config(cfg, cfg_file)
    reloaded = load_config(cfg_file)
    assert reloaded.slack_channels == ["eng"]
    assert reloaded.model_provider == "ollama"
