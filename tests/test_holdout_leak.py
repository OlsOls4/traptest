"""Holdout-leak guard (Loop 13): the sealed holdout (h01-h06) must not
appear in any new interactive file or new page section.

The guard is scoped to the NEW files/sections only: index.html itself
already names h01-h06 in the pre-existing static holdout summary, and
results-holdout.json is the guard's own source of truth (read at test
time, never copied into a new file).
"""
import json
import re
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
LB = REPO / "docs" / "leaderboard"
NEW_FILES = ["trap-scorer.js", "app.js", "verify-data.json",
             "compare-data.json", "results-replay-preflight.json"]


def _holdout_markers():
    # Trap ids only: results-holdout.json carries no per-row tx_hash
    # (the holdout trap file itself is sealed outside the repo), and
    # every realistic leak vector for a holdout tx carries its trap id
    # too, so the id + pattern guard covers it.
    doc = json.loads((LB / "results-holdout.json").read_text())
    ids = set()

    def walk(node):
        if isinstance(node, list):
            for item in node:
                walk(item)
        elif isinstance(node, dict):
            if isinstance(node.get("trap_id"), str):
                ids.add(node["trap_id"])
            for value in node.values():
                walk(value)

    walk(doc)
    return ids


def test_no_holdout_ids_in_new_files():
    ids = _holdout_markers()
    assert ids, "holdout file has no trap ids to guard on"
    for name in NEW_FILES:
        path = LB / name
        assert path.exists(), f"missing new file {name}"
        text = path.read_text()
        assert not re.search(r"h0[1-6]-", text), f"{name} leaks a holdout trap id"
        for trap_id in sorted(ids):
            assert trap_id not in text, f"{name} leaks holdout trap {trap_id}"


def test_no_holdout_ids_in_new_page_sections():
    html = (LB / "index.html").read_text()
    start = html.index('<h2 id="verify">')
    end = html.index('<div class="verdict" id="verdict">')
    assert start < end
    block = html[start:end]
    assert not re.search(r"h0[1-6]-", block), \
        "new page sections leak a holdout trap id"
    ids = _holdout_markers()
    for trap_id in sorted(ids):
        assert trap_id not in block, f"new sections leak holdout trap {trap_id}"
