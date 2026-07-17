from knowledgekeeper.okf.schema import OKFConcept, parse_okf_file, render_okf_file
import tempfile, os

SAMPLE = """---
type: concept.decision
title: "Adopt FastMCP for serving"
description: "Team decided to use FastMCP as the MCP server layer."
domain: architecture
tags: [mcp, serving]
confidence: high
proposal_type: NEW
source_refs:
  - platform: Slack
    channel: "#dev"
    author: alex.chen
    event_timestamp: "2026-07-17T14:00:00Z"
    snippet: "Let's go with FastMCP"
approved_by: sarah.okafor
approved_at: "2026-07-17T09:00:00Z"
git_commit: abc1234
resource: ""
supersedes: null
superseded_by: null
---

FastMCP was chosen because it supports lazy loading and prompt caching.
"""

def test_parse_okf_file(tmp_path):
    f = tmp_path / "test.md"
    f.write_text(SAMPLE)
    concept = parse_okf_file(str(f))
    assert concept.type == "concept.decision"
    assert concept.title == "Adopt FastMCP for serving"
    assert concept.domain == "architecture"
    assert len(concept.source_refs) == 1
    assert "FastMCP was chosen" in concept.body

def test_render_okf_file_roundtrip(tmp_path):
    f = tmp_path / "test.md"
    f.write_text(SAMPLE)
    concept = parse_okf_file(str(f))
    rendered = render_okf_file(concept)
    assert "type: concept.decision" in rendered
    assert "FastMCP was chosen" in rendered
