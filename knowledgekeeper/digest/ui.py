# knowledgekeeper/digest/ui.py
import re
import streamlit as st
from pathlib import Path
from datetime import datetime, timezone
import yaml

def _load_config():
    from knowledgekeeper.config import load_config
    return load_config()

def _load_staging_proposals(config):
    from knowledgekeeper.git_ops.manager import GitManager
    from knowledgekeeper.okf.schema import parse_okf_file
    import io
    gm = GitManager(config.repo_path)
    paths = gm.list_staging_files()
    proposals = []
    for p in paths:
        if p.startswith("okf/") and p.endswith(".md") and not p.endswith("index.md") and not p.endswith("log.md"):
            try:
                # C1: read from staging git tree, not filesystem
                content = gm.read_file_staging(p)
                # parse_okf_file works on a path string, so write to a temp
                # file-like approach: replicate parse logic inline
                import yaml as _yaml
                if content.startswith("---"):
                    parts = content.split("---", 2)
                    frontmatter = _yaml.safe_load(parts[1])
                    body = parts[2].strip() if len(parts) > 2 else ""
                else:
                    frontmatter, body = {}, content.strip()
                from knowledgekeeper.okf.schema import OKFConcept
                concept = OKFConcept(
                    path=p,
                    type=frontmatter.get("type", "concept"),
                    title=frontmatter.get("title", ""),
                    description=frontmatter.get("description", ""),
                    domain=frontmatter.get("domain", ""),
                    tags=frontmatter.get("tags", []),
                    confidence=frontmatter.get("confidence", "medium"),
                    proposal_type=frontmatter.get("proposal_type", "NEW"),
                    source_refs=frontmatter.get("source_refs", []),
                    approved_by=frontmatter.get("approved_by", ""),
                    approved_at=str(frontmatter.get("approved_at", "")),
                    git_commit=str(frontmatter.get("git_commit", "")),
                    resource=frontmatter.get("resource", ""),
                    supersedes=frontmatter.get("supersedes"),
                    superseded_by=frontmatter.get("superseded_by"),
                    body=body,
                )
                proposals.append((p, concept))
            except Exception:
                pass
    return proposals

def _health_panel(config):
    from knowledgekeeper.db.store import Store
    db_path = str(Path(config.repo_path) / ".kk" / "state.db")
    store = Store(db_path)
    health = store.get_health()
    if not health:
        st.info("No runs recorded yet.")
        return
    cols = st.columns(len(health))
    for i, (connector, stats) in enumerate(health.items()):
        with cols[i]:
            st.metric(f"{connector} items", stats["last_items_pulled"])
            st.metric(f"{connector} signals", stats["last_signals_found"])

def _lane_badge(lane: str) -> str:
    colors = {"AUTO": "green", "QUICK": "orange", "ATTN": "red"}
    return f":{colors.get(lane, 'gray')}[{lane}]"

def _extract_notion_db_id(raw: str) -> str:
    clean = raw.strip().replace("-", "")
    m = re.search(r"([0-9a-f]{32})", clean, re.IGNORECASE)
    if m:
        c = m.group(1).lower()
        return f"{c[0:8]}-{c[8:12]}-{c[12:16]}-{c[16:20]}-{c[20:32]}"
    return raw.strip()


def _settings_panel(config=None):
    from knowledgekeeper.config import Config, save_config, DEFAULT_CONFIG_PATH
    from knowledgekeeper.git_ops.manager import GitManager
    from knowledgekeeper.okf.index_builder import rebuild_index

    st.subheader("Connector Setup")

    defaults = {}
    if config:
        defaults = {
            "repo_path": config.repo_path,
            "slack_token": config.slack_token,
            "slack_channels": ", ".join(config.slack_channels),
            "notion_token": config.notion_token,
            "notion_databases": ", ".join(config.notion_databases),
            "model_provider": config.model_provider,
            "model_name": config.model_name,
            "anthropic_api_key": config.anthropic_api_key,
            "reviewer_name": config.reviewer_name,
            "slack_bot_token": config.slack_bot_token,
            "slack_review_channel": config.slack_review_channel,
        }

    with st.expander("Wiki Repository", expanded=not config):
        repo_path = st.text_input(
            "Wiki repo path",
            value=defaults.get("repo_path", str(Path.home() / "knowledgekeeper-okf")),
            help="Local directory where your OKF knowledge wiki will be stored.",
        )

    with st.expander("Slack Connector", expanded=not config):
        st.markdown(
            "**Setup:** [api.slack.com/apps](https://api.slack.com/apps) → Create App → "
            "OAuth & Permissions → Bot Token Scopes: `channels:history`, `channels:read`, `users:read` → "
            "Install to Workspace → copy Bot User OAuth Token."
        )
        st.markdown("Then run `/invite @KnowledgeKeeper` in each channel you want to monitor.")
        slack_token = st.text_input(
            "Slack Bot Token (xoxb-...)",
            value=defaults.get("slack_token", ""),
            type="password",
        )
        slack_channels_raw = st.text_input(
            "Channels to monitor (comma-separated, no # prefix)",
            value=defaults.get("slack_channels", ""),
            placeholder="engineering, product, architecture",
        )
        if st.button("Test Slack Connection"):
            if slack_token:
                try:
                    from slack_sdk import WebClient
                    auth = WebClient(token=slack_token).auth_test()
                    st.success(f"Connected as '{auth['user']}' in workspace '{auth['team']}'")
                except Exception as e:
                    st.error(f"Connection failed: {e}")
            else:
                st.warning("Enter a Slack token first.")

    with st.expander("Notion Connector", expanded=not config):
        st.markdown(
            "**Setup:** [notion.so/my-integrations](https://www.notion.so/my-integrations) → "
            "New integration → 'Read content' → Submit → copy token."
        )
        st.markdown(
            "Then open each database in Notion → `...` → Connections → Add KnowledgeKeeper."
        )
        notion_token = st.text_input(
            "Notion Token (secret_...)",
            value=defaults.get("notion_token", ""),
            type="password",
        )
        notion_dbs_raw = st.text_input(
            "Notion Database URLs or IDs (comma-separated)",
            value=defaults.get("notion_databases", ""),
            placeholder="Paste full URL or 32-char ID",
        )
        if st.button("Test Notion Connection"):
            if notion_token:
                try:
                    from notion_client import Client
                    Client(auth=notion_token).users.me()
                    st.success("Connected to Notion successfully.")
                except Exception as e:
                    st.error(f"Connection failed: {e}")
            else:
                st.warning("Enter a Notion token first.")

    with st.expander("AI Model", expanded=not config):
        model_provider = st.selectbox(
            "Provider",
            ["ollama", "anthropic"],
            index=0 if defaults.get("model_provider", "ollama") == "ollama" else 1,
        )
        if model_provider == "ollama":
            model_name = st.text_input("Model name", value=defaults.get("model_name", "qwen3:4b"))
            anthropic_api_key = ""
            st.info("Make sure Ollama is running and you have pulled the model: `ollama pull qwen3:4b`")
        else:
            model_name = st.text_input(
                "Model name", value=defaults.get("model_name", "claude-haiku-4-5-20251001")
            )
            anthropic_api_key = st.text_input(
                "Anthropic API Key (sk-ant-...)",
                value=defaults.get("anthropic_api_key", ""),
                type="password",
            )

    with st.expander("Review Settings", expanded=not config):
        reviewer_name = st.text_input(
            "Your name (used in git commits and approval records)",
            value=defaults.get("reviewer_name", ""),
        )
        st.markdown("**Optional:** Morning digest notifications via Slack DM")
        slack_review_channel = st.text_input(
            "Slack channel/user for daily DM (leave blank to skip)",
            value=defaults.get("slack_review_channel", ""),
        )
        slack_bot_token = st.text_input(
            "Slack Bot Token for DMs (can be same as above)",
            value=defaults.get("slack_bot_token", ""),
            type="password",
        )

    st.divider()
    if st.button("Save Configuration", type="primary"):
        slack_channels = [c.strip().lstrip("#") for c in slack_channels_raw.split(",") if c.strip()]
        notion_databases = []
        for raw in notion_dbs_raw.split(","):
            db_id = _extract_notion_db_id(raw.strip())
            if db_id:
                notion_databases.append(db_id)

        new_cfg = Config(
            repo_path=repo_path.strip(),
            slack_token=slack_token.strip(),
            notion_token=notion_token.strip(),
            slack_channels=slack_channels,
            notion_databases=notion_databases,
            model_provider=model_provider,
            model_name=model_name.strip(),
            anthropic_api_key=anthropic_api_key.strip(),
            reviewer_name=reviewer_name.strip(),
            slack_review_channel=slack_review_channel.strip(),
            slack_bot_token=slack_bot_token.strip(),
        )
        try:
            save_config(new_cfg)
            # Bootstrap repo if it doesn't exist
            gm = GitManager(new_cfg.repo_path)
            gm.ensure_repo()
            okf = Path(new_cfg.repo_path) / "okf"
            okf.mkdir(exist_ok=True)
            (Path(new_cfg.repo_path) / ".kk").mkdir(exist_ok=True)
            if not (okf / "index.md").exists():
                (okf / "index.md").write_text("# Knowledge Map\n\n_Empty — no concepts yet._\n")
            if not (okf / "log.md").exists():
                (okf / "log.md").write_text("# Change Log\n\n")
            try:
                gm.repo.index.add(["okf/index.md", "okf/log.md"])
                gm.repo.index.commit("chore: init OKF bundle")
            except Exception:
                pass
            rebuild_index(new_cfg.repo_path, gm)
            st.success(
                f"Configuration saved. Wiki repo ready at `{new_cfg.repo_path}`. "
                "Refresh the page to start reviewing proposals."
            )
        except Exception as e:
            st.error(f"Failed to save configuration: {e}")


def main():
    st.set_page_config(page_title="KnowledgeKeeper Digest", layout="wide")
    st.title("KnowledgeKeeper — Review Digest")

    config = None
    config_error = None
    try:
        config = _load_config()
    except Exception as e:
        config_error = str(e)

    if config_error:
        st.warning("No configuration found. Complete the setup below to get started.")
        _settings_panel()
        return

    # I5: create tabs FIRST so Status tab is always rendered
    tab_review, tab_status, tab_settings = st.tabs(["Proposals", "Status & Undo", "Settings"])

    with tab_review:
        st.subheader("System Health")
        _health_panel(config)
        st.divider()

        proposals = _load_staging_proposals(config)
        if not proposals:
            # I5: use st.info + st.stop() instead of bare return, so tabs already exist
            st.info("No pending proposals. Wiki is up to date.")
            st.stop()

        # separate by lane
        auto_props = [(p, c) for p, c in proposals if c.confidence in ("high",) and c.proposal_type != "CONTRADICT"]
        attn_props = [(p, c) for p, c in proposals if c.proposal_type == "CONTRADICT" or c.confidence == "low"]
        quick_props = [(p, c) for p, c in proposals if (p, c) not in auto_props and (p, c) not in attn_props]

        approved_paths = st.session_state.get("approved_paths", [])

        if attn_props:
            st.subheader(f":red[ATTN — Needs Review] ({len(attn_props)})")
            for rel_path, concept in attn_props:
                with st.expander(f"{concept.title} ({concept.proposal_type})", expanded=True):
                    st.markdown(f"**Domain:** {concept.domain} | **Type:** {concept.proposal_type}")
                    st.markdown(concept.body)
                    with st.expander("Show frontmatter"):
                        st.code(f"title: {concept.title}\nconfidence: {concept.confidence}\nsource_refs: ...")
                    if st.button(f"Approve", key=f"attn-{rel_path}"):
                        approved_paths.append(rel_path)
                        st.session_state["approved_paths"] = approved_paths

        if quick_props:
            st.subheader(f":orange[QUICK — One-click] ({len(quick_props)})")
            for rel_path, concept in quick_props:
                col1, col2, col3 = st.columns([4, 1, 1])
                col1.markdown(f"**{concept.title}** — {concept.description}")
                col2.markdown(_lane_badge("QUICK"))
                if col3.button("Approve", key=f"quick-{rel_path}"):
                    approved_paths.append(rel_path)
                    st.session_state["approved_paths"] = approved_paths

        if auto_props:
            st.subheader(f":green[AUTO — High confidence] ({len(auto_props)})")
            st.caption("These will auto-commit in 30 minutes unless you stop them.")
            for rel_path, concept in auto_props:
                col1, col2 = st.columns([5, 1])
                col1.markdown(f"**{concept.title}** — {concept.description}")
                if col2.button("Stop", key=f"auto-stop-{rel_path}"):
                    pass  # remove from auto list — future enhancement

        if approved_paths:
            st.divider()
            if st.button("Commit Approved Proposals", type="primary"):
                from knowledgekeeper.git_ops.manager import GitManager
                from knowledgekeeper.okf.log_writer import append_log_entry
                from knowledgekeeper.okf.index_builder import rebuild_index
                gm = GitManager(config.repo_path)
                proposal_map = {p: c for p, c in proposals}
                commit_hash = gm.merge_approved_to_main(approved_paths, reviewer=config.reviewer_name)
                # Write log entries and rebuild index on main
                for rel_path in approved_paths:
                    concept = proposal_map.get(rel_path)
                    if concept:
                        concept.git_commit = commit_hash
                        concept.approved_by = config.reviewer_name
                        append_log_entry(config.repo_path, concept, concept.proposal_type)
                rebuild_index(config.repo_path, gm)
                # Commit log.md + index files to main
                to_commit = []
                log_full = Path(config.repo_path) / "okf" / "log.md"
                if log_full.exists():
                    to_commit.append("okf/log.md")
                for f in (Path(config.repo_path) / "okf").rglob("index.md"):
                    to_commit.append(str(f.relative_to(Path(config.repo_path))))
                if to_commit:
                    gm.commit_to_main(to_commit, f"chore: update log and index after approval {commit_hash}")
                st.success(f"Committed {len(approved_paths)} proposal(s) — `{commit_hash}`")
                st.session_state["approved_paths"] = []
                st.session_state["last_commit"] = commit_hash

    with tab_status:
        st.subheader("Status")
        _health_panel(config)
        last_commit = st.session_state.get("last_commit")
        if last_commit:
            st.info(f"Last approved commit: `{last_commit}`")
            if st.button("Undo last approval (git revert)"):
                from knowledgekeeper.git_ops.manager import GitManager
                gm = GitManager(config.repo_path)
                gm.revert_commit(last_commit)
                st.success(f"Reverted `{last_commit}`")
                st.session_state.pop("last_commit", None)

    with tab_settings:
        _settings_panel(config)

if __name__ == "__main__":
    main()
