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

[cold]
done = ["Step one."]
next = ["Step two."]
reproduce = ["Run the report call."]
risks = ["A risk."]

[[items]]
pr = 1

[[pending]]
id = "D-1"
question = "Q?"
on_yes = "Start the agent."
on_no = "Stop."
brief = "Repo X, branch Y. On yes do A; on no do B."
ref = "pr:1"
asked = 2026-12-01

[[pending]]
id = "T-1"
task = "Review it."
expect = "Review, then say 'T-1 merge'."
reply = "merge"
brief = "Review PR 1, then merge."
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


def test_if_unanswered_only_with_a_recorded_default(mod, tmp_path):
    assert "If unanswered" not in build(mod, tmp_path, OPEN)
    with_default = THREAD.replace('on_no = "Stop."', 'on_no = "Stop."\ndefault = "Do nothing."')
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


def test_brief_is_collapsed_with_prompt_buttons_and_no_agent_dependence(mod, tmp_path):
    page = build(mod, tmp_path, OPEN)
    assert "<summary>Action brief</summary>" in page
    assert "Repo X, branch Y." in page
    assert "Copy prompt (yes)" in page and "Copy prompt (no)" in page and "Copy prompt (merge)" in page
    assert "WORKING-RULES.md" in page
    assert "Answer of the reviewer: D-1 yes" in page
    assert "owner" not in page.split("<main>")[1].lower().replace("ownership", "")
    assert "then assistant" not in page.lower() and "routes" not in page.lower().replace("the assistant routes", "")


def test_missing_brief_and_owner_field_are_flagged(mod, tmp_path):
    bad = THREAD.replace('brief = "Review PR 1, then merge."\n', 'owner = "assistant"\n')
    page = build(mod, tmp_path, OPEN, bad)
    assert "T-1: no action brief" in page
    assert "owner is no longer used" in page


def test_cold_section_is_rendered_and_missing_cold_is_flagged(mod, tmp_path):
    page = build(mod, tmp_path, OPEN)
    assert "Picking this up cold" in page
    assert "Step two." in page and "Run the report call." in page
    assert "Binding decisions" in page and "Reviewer text." in page
    assert "not binding" in page
    nocold = THREAD.split("[cold]")[0] + "[[items]]" + THREAD.split("[[items]]", 1)[1]
    page = build(mod, tmp_path / "b", OPEN, nocold)
    assert "no [cold] section" in page


def test_local_paths_in_thread_file_and_reports_are_flagged(mod, tmp_path):
    dirty = THREAD.replace('reason = "r"', 'reason = "see the scratch directory"', 1)
    page = build(mod, tmp_path, OPEN, dirty)
    assert "mentions scratch" in page
    (tmp_path / "rep").mkdir()
    (tmp_path / "rep" / "summary.md").write_text("---\ntitle: R\n---\nfiles in /tmp/x\n", encoding="utf-8")
    assert mod.scan_reports(tmp_path) == {"rep": ["/tmp/"]}


def test_overview_lists_reports_with_local_paths_and_states_source_of_truth(mod, tmp_path):
    build(mod, tmp_path, OPEN)
    (tmp_path / "rep").mkdir()
    (tmp_path / "rep" / "summary.md").write_text("---\ntitle: R\n---\nsee scratch\n", encoding="utf-8")
    sys.argv = ["build_threads", "--root", str(tmp_path), "--offline"]
    mod.main()
    home = (tmp_path / "threads" / "index.html").read_text(encoding="utf-8")
    assert "mention a scratch directory or a local path" in home
    assert "source of truth" in home
    assert "any chat or session" in home


def test_recommended_decisions_are_listed_as_waiting_on_the_overview(mod, tmp_path):
    build(mod, tmp_path, OPEN)
    home = (tmp_path / "threads" / "index.html").read_text(encoding="utf-8")
    assert "Recommended, not yet decided" in home
    assert "Rec text." in home
    assert "1 recommendation" in home


def test_digest_is_generated_compact_and_linked(mod, tmp_path):
    build(mod, tmp_path, OPEN)
    digest = (tmp_path / "threads" / "digest.md").read_text(encoding="utf-8")
    assert digest.startswith("# Threads digest")
    assert "scripts/answer.py" in digest and "WORKING-RULES.md" in digest
    assert "### D-1: Q?" in digest and "### T-1: Review it." in digest
    assert "If unanswered" in digest and "Start the agent." in digest
    assert "Review PR 1" in digest  # start of the brief
    assert "Recommended, not yet decided (1)" in digest
    assert len(digest) // 4 < 6000
    assert 'threads/digest.md"' in (tmp_path / "threads" / "index.html").read_text(encoding="utf-8")


def test_pending_json_lists_open_items_for_tools(mod, tmp_path):
    build(mod, tmp_path, OPEN)
    data = json.loads((tmp_path / "threads" / "pending.json").read_text(encoding="utf-8"))
    by_id = {i["id"]: i for i in data["items"]}
    assert set(by_id) == {"D-1", "T-1", "D-2"}
    q, task, rec = by_id["D-1"], by_id["T-1"], by_id["D-2"]
    assert q["kind"] == "question" and q["thread"] == "t" and q["title"] == "Q?"
    assert q["on_yes"] == "Start the agent." and q["on_no"] == "Stop."
    assert q["brief"].startswith("Repo X") and q["link"]["url"].endswith("/pull/1")
    assert task["kind"] == "task" and task["reply"] == "merge" and task["blocked"] and task["after"] == "D-1"
    assert rec["recommended_only"] and rec["recommendation"] == "Rec text."
    assert data["threads"][0]["slug"] == "t" and "D-1" in data["threads"][0]["open"]
    assert data["threads"][0]["status_label"]


def test_digest_over_the_limit_warns(mod, tmp_path, capsys, monkeypatch):
    monkeypatch.setattr(mod, "DIGEST_WARN_TOKENS", 10)
    build(mod, tmp_path, OPEN)
    assert "digest.md is about" in capsys.readouterr().err


def test_rejected_status_is_tagged_and_not_binding(mod, tmp_path):
    thread = THREAD.replace('status = "recommended"', 'status = "rejected"\nby = "reviewer"')
    page = build(mod, tmp_path, OPEN, thread)
    assert "rejected by reviewer" in page
    assert "Recommended, not yet decided" not in (tmp_path / "threads" / "index.html").read_text(encoding="utf-8")
