from __future__ import annotations
from fastmcp import FastMCP
from knowledgekeeper.config import Config
from knowledgekeeper.git_ops.manager import GitManager


def _get_knowledge_map(config: Config) -> str:
    git = GitManager(config.repo_path)
    try:
        return git.read_file_main("okf/index.md")
    except Exception:
        return "# Knowledge Map\n\n(Empty — no approved concepts yet)"


def _read_concept(config: Config, path: str) -> str:
    git = GitManager(config.repo_path)
    try:
        return git.read_file_main(path)
    except Exception:
        return f"Concept not found: {path}"


def _get_changes(config: Config, since: str | None = None) -> str:
    git = GitManager(config.repo_path)
    try:
        content = git.read_file_main("okf/log.md")
    except Exception:
        return "# Change Log\n\n(No changes yet)"
    if not since:
        return content
    # filter to entries after 'since' date
    lines = content.split("\n")
    filtered, include = ["# Change Log (filtered)\n"], False
    for line in lines:
        if line.startswith("## ") and since in line:
            include = True
        if include:
            filtered.append(line)
    return "\n".join(filtered) if len(filtered) > 1 else "No changes since specified date."


def create_mcp_server(config: Config) -> FastMCP:
    mcp = FastMCP("KnowledgeKeeper")

    @mcp.tool()
    def get_knowledge_map() -> str:
        """Return the OKF knowledge map — all domains and concepts."""
        return _get_knowledge_map(config)

    @mcp.tool()
    def read_concept(path: str) -> str:
        """Read a specific OKF concept file by its bundle-root-relative path (e.g. okf/architecture/auth.md)."""
        return _read_concept(config, path)

    @mcp.tool()
    def get_changes(since: str | None = None) -> str:
        """Return the change log. Optionally filter to changes since a date string (YYYY-MM-DD)."""
        return _get_changes(config, since)

    return mcp


def main():
    from knowledgekeeper.config import load_config
    config = load_config()
    server = create_mcp_server(config)
    server.run()


if __name__ == "__main__":
    main()
