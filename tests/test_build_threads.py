"""Tests for scripts/build_threads.py: status derivation, closed-ref flag, stale check."""

from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "build_threads.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("build_threads", SCRIPT)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


THREAD = """
title = "T"
components = ["voronoi", "nonsense"]
updated = 2026-12-01

[[items]]
pr = 1

[[pending]]
id = "D-1"
question = "Q?"
on_yes = "Start the agent."
on_no = "Stop."
owner = "assistant"
ref = "pr:1"
asked = 2026-12-01

[[pending]]
id = "T-1"
task = "Review it."
expect = "Review, then say 'T-1 merge'."
reply = "merge"
after = "D-1"
ref = "pr:1"
asked = 2026-12-01

[[decisions]]
date = 2026-12-01
id = "D-2"
status = "recommended"
text = "Rec text."
reason = "r"

[[decisions]]
date = 2026-12-01
status = "decided"
by = "from the working session"
text = "Session text."
reason = "r"

[[decisions]]
date = 2026-12-01
status = "decided"
by = "reviewer"
text = "Reviewer text."
"""


def build(mod, tmp_path, pr_state, thread=THREAD):
    (tmp_path / "threads" / "t").mkdir(parents=True)
    (tmp_path / "threads" / "t" / "thread.toml").write_text(thread, encoding="utf-8")
    gh = {mod.DEFAULT_REPO: {"items": {"1": pr_state}, "open_prs": []}}
    (tmp_path / "threads" / mod.CACHE_NAME).write_text(json.dumps(gh), encoding="utf-8")
    sys.argv = ["build_threads", "--root", str(tmp_path), "--offline"]
    mod.main()
    return (tmp_path / "threads" / "t" / "index.html").read_text(encoding="utf-8")


def test_open_pr_with_question_is_waiting_and_unknown_component_is_flagged(mod, tmp_path):
    page = build(mod, tmp_path, {"title": "x", "state": "OPEN", "merged": False, "createdAt": "2026-12-01T00:00:00Z"})
    assert "Waiting for you" in page
    assert "unknown component" in page
    assert "Newer than this page" not in page


def test_merged_pr_flags_the_question_and_activity_after_update_is_stale(mod, tmp_path):
    page = build(
        mod,
        tmp_path,
        {
            "title": "x",
            "state": "MERGED",
            "merged": True,
            "createdAt": "2026-12-01T00:00:00Z",
            "mergedAt": "2026-12-05T12:00:00Z",
        },
    )
    assert "is merged: resolve this entry" in page
    assert "Newer than this page" in page


OPEN = {"title": "x", "state": "OPEN", "merged": False, "createdAt": "2026-12-01T00:00:00Z"}


def test_ids_replies_and_actions_are_shown(mod, tmp_path):
    page = build(mod, tmp_path, OPEN)
    assert '<span class="tag id">D-1</span>' in page
    assert '<code class="reply">D-1 yes</code>' in page
    assert "D-1 no, &lt;comment&gt;" in page
    assert '<code class="reply">T-1 merge</code>' in page
    assert "Start the agent." in page and "Stop." in page
    assert "then assistant acts" in page or "Then acts" in page


def test_if_unanswered_only_with_a_recorded_default(mod, tmp_path):
    assert "If unanswered" not in build(mod, tmp_path, OPEN)
    with_default = THREAD.replace('owner = "assistant"', 'owner = "assistant"\ndefault = "Do nothing."')
    page = build(mod, tmp_path / "b", OPEN, with_default)
    assert "If unanswered" in page and "Do nothing." in page


def test_decision_status_and_by_tags(mod, tmp_path):
    page = build(mod, tmp_path, OPEN)
    assert "recommended, not decided" in page
    assert '<span class="tag st-by">from the working session</span>' in page
    assert "decided by reviewer" in page
    assert page.count("recommended, not decided") == 1


def test_task_after_is_blocked_until_done(mod, tmp_path):
    page = build(mod, tmp_path, OPEN)
    assert "blocked" in page


def test_merged_pr_flags_the_task_with_its_id(mod, tmp_path):
    merged = {"title": "x", "state": "MERGED", "merged": True, "createdAt": "2026-12-01T00:00:00Z", "mergedAt": "2026-12-05T12:00:00Z"}
    page = build(mod, tmp_path, merged)
    assert "T-1: pr:1 is merged: resolve this entry" in page
    assert "D-1: pr:1 is merged" in page


def test_reused_or_malformed_ids_are_flagged_and_next_ids_count_decisions(mod, tmp_path):
    dup = THREAD.replace('id = "D-2"', 'id = "D-1"').replace('id = "T-1"', 'id = "X-9"')
    page = build(mod, tmp_path, OPEN, dup)
    assert "id D-1 is used twice" in page
    assert "must look like D-1" in page
    threads = mod.load_threads(tmp_path)
    assert mod.next_ids(threads) == ("D-2", "T-1")
    threads[0].decisions[0]["id"] = "D-7"
    assert mod.next_ids(threads)[0] == "D-8"
