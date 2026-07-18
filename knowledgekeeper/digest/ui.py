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
    gm = GitManager(config.repo_path)
    paths = gm.list_staging_files()
    proposals = []
    for p in paths:
        if p.startswith("okf/") and p.endswith(".md") and not p.endswith("index.md") and not p.endswith("log.md"):
            try:
                full = Path(config.repo_path) / p
                if full.exists():
                    concept = parse_okf_file(str(full))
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

    tab_review, tab_status = st.tabs(["Proposals", "Status & Undo"])

    with tab_review:
        st.subheader("System Health")
        _health_panel(config)
        st.divider()

        proposals = _load_staging_proposals(config)
        if not proposals:
            st.success("No pending proposals. Wiki is up to date.")
            return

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
                commit_hash = gm.merge_approved_to_main(approved_paths, reviewer=config.reviewer_name)
                rebuild_index(config.repo_path, gm)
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
