import pytest
from pathlib import Path
from unittest.mock import MagicMock, patch
from knowledgekeeper.mcp.server import create_mcp_server


def test_get_knowledge_map_returns_index(tmp_path):
    cfg = MagicMock()
    cfg.repo_path = str(tmp_path)
    okf_dir = tmp_path / "okf"
    okf_dir.mkdir()
    (okf_dir / "index.md").write_text("# Knowledge Map\n\n- architecture\n")

    with patch("knowledgekeeper.mcp.server.GitManager") as mock_gm_cls:
        mock_gm = MagicMock()
        mock_gm_cls.return_value = mock_gm
        mock_gm.read_file_main.return_value = "# Knowledge Map\n\n- architecture\n"
        server = create_mcp_server(cfg)
        # get the tool function directly (list_tools is async; we test underlying functions)
        tools = server.list_tools  # coroutine method, not called — tested via private fns
        # we test by calling the underlying function
        from knowledgekeeper.mcp.server import _get_knowledge_map
        result = _get_knowledge_map(cfg)
    assert "Knowledge Map" in result


def test_read_concept_returns_file(tmp_path):
    cfg = MagicMock()
    cfg.repo_path = str(tmp_path)
    with patch("knowledgekeeper.mcp.server.GitManager") as mock_gm_cls:
        mock_gm = MagicMock()
        mock_gm_cls.return_value = mock_gm
        mock_gm.read_file_main.return_value = "---\ntype: concept.decision\n---\nBody\n"
        from knowledgekeeper.mcp.server import _read_concept
        result = _read_concept(cfg, "okf/architecture/auth.md")
    assert "Body" in result


def test_get_changes_returns_log(tmp_path):
    cfg = MagicMock()
    cfg.repo_path = str(tmp_path)
    log_content = "# Change Log\n\n## 2026-07-17 — NEW: Auth\n\n- Path: okf/arch/auth.md\n"
    with patch("knowledgekeeper.mcp.server.GitManager") as mock_gm_cls:
        mock_gm = MagicMock()
        mock_gm_cls.return_value = mock_gm
        mock_gm.read_file_main.return_value = log_content
        from knowledgekeeper.mcp.server import _get_changes
        result = _get_changes(cfg, since=None)
    assert "Auth" in result
