from __future__ import annotations
from pathlib import Path
from datetime import datetime, timezone
from knowledgekeeper.okf.schema import parse_okf_file
from knowledgekeeper.git_ops.manager import GitManager


def rebuild_index(repo_path: str, git: GitManager) -> None:
    okf_root = Path(repo_path) / "okf"
    if not okf_root.exists():
        okf_root.mkdir(parents=True)

    # gather all .md files that are not index.md or log.md
    domain_map: dict[str, list[tuple[str, str, str]]] = {}  # domain -> [(slug, title, rel)]
    for md_file in sorted(okf_root.rglob("*.md")):
        if md_file.name in ("index.md", "log.md"):
            continue
        try:
            concept = parse_okf_file(str(md_file))
            domain = concept.domain or md_file.parent.name
            slug = md_file.stem
            title = concept.title or slug
        except Exception:
            continue
        domain_map.setdefault(domain, []).append((slug, title, str(md_file.relative_to(okf_root))))

    # write domain index.md files
    for domain, entries in domain_map.items():
        domain_dir = okf_root / domain
        domain_dir.mkdir(parents=True, exist_ok=True)
        lines = [f"# {domain.title()} Knowledge\n\n"]
        for slug, title, rel in entries:
            lines.append(f"- [{title}](/okf/{rel})\n")
        (domain_dir / "index.md").write_text("".join(lines))

    # write root index.md
    root_lines = [
        f"# KnowledgeKeeper — Knowledge Map\n\n"
        f"_Last rebuilt: {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')}_\n\n"
        "## Domains\n\n"
    ]
    for domain in sorted(domain_map.keys()):
        count = len(domain_map[domain])
        root_lines.append(f"- [{domain.title()}](/okf/{domain}/index.md) — {count} concept(s)\n")
    (okf_root / "index.md").write_text("".join(root_lines))
