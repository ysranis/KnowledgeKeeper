# knowledgekeeper/digest/ui.py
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

def main():
    st.set_page_config(page_title="KnowledgeKeeper Digest", layout="wide")
    st.title("KnowledgeKeeper — Review Digest")

    try:
        config = _load_config()
    except Exception as e:
        st.error(f"Config error: {e}. Run `knowledgekeeper init` first.")
        return

    # I5: create tabs FIRST so Status tab is always rendered
    tab_review, tab_status = st.tabs(["Proposals", "Status & Undo"])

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

if __name__ == "__main__":
    main()
