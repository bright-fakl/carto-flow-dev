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
    assert '<div class="item rec" data-id="D-2">' in page
    assert '<span class="tag st-by">from the working session</span>' in page
    assert "decided by reviewer" in page
    assert "recommended, not decided" not in page


def test_recommended_is_a_card_among_the_open_items_and_not_counted_as_decided(mod, tmp_path):
    page = build(mod, tmp_path, OPEN)
    assert '<h2>Needs your answer <span class="n">3</span></h2>' in page
    assert '<h2>Decided <span class="n">2</span></h2>' in page
    assert page.index('data-id="D-2"') < page.index("<h2>Decided")
    only = THREAD.split("[[pending]]")[0] + "[[decisions]]" + THREAD.split("[[decisions]]", 1)[1]
    page = build(mod, tmp_path / "b", OPEN, only)
    assert '<h2>Needs your answer <span class="n">1</span></h2>' in page


def test_task_after_is_blocked_until_done(mod, tmp_path):
    page = build(mod, tmp_path, OPEN)
    assert "blocked" in page


def test_merged_pr_closes_its_task_and_flags_the_question_with_its_id(mod, tmp_path):
    merged = {"title": "x", "state": "MERGED", "merged": True, "createdAt": "2026-12-01T00:00:00Z", "mergedAt": "2026-12-05T12:00:00Z"}
    page = build(mod, tmp_path, merged)
    assert "T-1: pr:1 is merged: resolve this entry" not in page
    assert "T-1 closed: merged on GitHub" in (tmp_path / "threads" / "t" / "index.html").read_text(encoding="utf-8")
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
    assert 'class="item rec"' in home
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
    assert "### D-2 (recommended, not yet decided): Rec text." in digest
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
    assert 'class="item rec"' not in (tmp_path / "threads" / "index.html").read_text(encoding="utf-8")


def pend(pid, asked="2026-12-01", extra=""):
    kind = 'task = "Do it."\nexpect = "x"' if pid.startswith("T-") else 'question = "Q?"'
    return f'\n[[pending]]\nid = "{pid}"\n{kind}\nbrief = "b"\nasked = {asked}\n{extra}\n'


def thread(comp, *pendings, head=""):
    return f'title = "{comp}"\ncomponents = ["{comp}", "docs"]\nupdated = 2026-12-01\n{head}\n' + "".join(pendings)


def build_many(mod, tmp_path, threads):
    for slug, text in threads.items():
        (tmp_path / "threads" / slug).mkdir(parents=True)
        (tmp_path / "threads" / slug / "thread.toml").write_text(text, encoding="utf-8")
    sys.argv = ["build_threads", "--root", str(tmp_path), "--offline"]
    (tmp_path / "threads" / mod.CACHE_NAME).write_text("{}", encoding="utf-8")
    mod.main()
    data = json.loads((tmp_path / "threads" / "pending.json").read_text(encoding="utf-8"))
    return data, (tmp_path / "threads" / "index.html").read_text(encoding="utf-8")


def order(data):
    return [i["id"] for i in data["items"]]


def groups(data):
    seen = []
    for i in data["items"]:
        if i["component"] not in seen:
            seen.append(i["component"])
    return seen


def test_items_inside_a_group_decisions_then_tasks_blocked_last_oldest_first(mod, tmp_path):
    t = thread(
        "flow",
        pend("T-1", "2026-11-01"),
        pend("T-2", "2026-11-02", 'after = "T-1"'),
        pend("D-3", "2026-12-05"),
        pend("D-4", "2026-12-01"),
        pend("D-10", "2026-12-01"),
    )
    data, home = build_many(mod, tmp_path, {"a": t})
    assert order(data) == ["D-4", "D-10", "D-3", "T-1", "T-2"]
    assert [i["rank"] for i in data["items"]] == [1, 2, 3, 4, 5]
    assert all(i["component"] == "flow" and i["components"] == ["flow", "docs"] for i in data["items"])
    assert home.index('data-id="D-4"') < home.index('data-id="T-1"') < home.index('data-id="T-2"')
    assert home.count('<h3 class="grp"') == 1 and "5 open" in home
    assert "decisions before tasks, blocked last, oldest first" in home


def test_recommended_follows_decisions_and_precedes_tasks(mod, tmp_path):
    rec = '\n[[decisions]]\ndate = 2026-12-02\nid = "D-9"\nstatus = "recommended"\ntext = "R"\nreason = "r"\n'
    data, _ = build_many(mod, tmp_path, {"a": thread("flow", pend("T-1"), pend("D-1", "2026-12-03")) + rec})
    assert order(data) == ["D-1", "D-9", "T-1"]


def test_group_order_priority_overrides_everything(mod, tmp_path):
    big = thread("flow", pend("D-1"), pend("D-2"), pend("D-3"))
    small = thread("voronoi", pend("D-4", "2026-12-09"), head="priority = 1")
    data, _ = build_many(mod, tmp_path, {"a": big, "b": small})
    assert groups(data) == ["voronoi", "flow"]


def test_group_order_actionable_groups_come_before_all_blocked_groups(mod, tmp_path):
    blocked = thread("flow", pend("T-2", "2026-11-01", 'after = "T-1"'))
    free = thread("voronoi", pend("T-1", "2026-12-09"))
    data, _ = build_many(mod, tmp_path, {"a": blocked, "b": free})
    assert order(data) == ["T-1", "T-2"]


def test_group_order_by_number_of_dependent_items_direct_and_indirect(mod, tmp_path):
    a = thread("flow", pend("T-1", "2026-11-01"))
    b = thread("voronoi", pend("T-2", "2026-12-09"), pend("T-3", "2026-12-09", 'after = "T-2"'))
    c = thread("sphere", pend("T-4", "2026-12-09", 'after = "T-3"'), pend("D-5", "2026-12-09", 'after = "T-2"'))
    data, home = build_many(mod, tmp_path, {"a": a, "b": b, "c": c})
    by_id = {i["id"]: i for i in data["items"]}
    assert by_id["T-2"]["unblocks"] == 3 and by_id["T-3"]["unblocks"] == 1 and by_id["T-1"]["unblocks"] == 0
    assert by_id["D-5"]["waits"] == ["T-2"] and not by_id["D-5"]["blocked"] and by_id["T-4"]["blocked"]
    # voronoi unblocks three items; flow is older but unblocks none
    assert groups(data) == ["voronoi", "sphere", "flow"] or groups(data)[0] == "voronoi"
    assert ">unblocks T-3, D-5, T-4<" in home and "can be answered now; work starts after" in home


def test_group_order_ties_by_oldest_item_then_alphabetical(mod, tmp_path):
    data, _ = build_many(
        mod,
        tmp_path,
        {
            "a": thread("voronoi", pend("D-1", "2026-12-05")),
            "b": thread("flow", pend("D-2", "2026-12-05")),
            "c": thread("sphere", pend("D-3", "2026-12-01")),
        },
    )
    assert groups(data) == ["sphere", "flow", "voronoi"]


def test_thread_level_after_waits_for_a_thread_slug(mod, tmp_path):
    data, _ = build_many(
        mod,
        tmp_path,
        {
            "a": thread("flow", pend("T-1", "2026-11-01"), head='after = "b"'),
            "b": thread("voronoi", pend("D-2", "2026-12-05")),
        },
    )
    assert order(data) == ["D-2", "T-1"]
    assert data["items"][1]["blocked"] and data["items"][1]["waits"] == ["b"]
    assert data["items"][0]["unblocks"] == 1


def test_digest_carries_the_order(mod, tmp_path):
    build_many(mod, tmp_path, {"a": thread("flow", pend("T-1"), pend("D-1"))})
    digest = (tmp_path / "threads" / "digest.md").read_text(encoding="utf-8")
    assert digest.index("### D-1") < digest.index("### T-1")
    assert "**flow** (2 open)" in digest and "Ordered by component" in digest


def report_build(mod, tmp_path, reports, states):
    """Build with report pages ``{slug: frontmatter lines}`` and issue states ``{number: 'OPEN'|'CLOSED'}``."""
    for slug, lines in reports.items():
        (tmp_path / slug).mkdir(parents=True)
        (tmp_path / slug / "summary.md").write_text("---\ntitle: " + slug + "\n" + "\n".join(lines) + "\n---\nbody\n", encoding="utf-8")
    (tmp_path / "threads" / "a").mkdir(parents=True)
    (tmp_path / "threads" / "a" / "thread.toml").write_text(thread("flow"), encoding="utf-8")
    gh = {mod.DEFAULT_REPO: {"items": {str(n): {"state": st} for n, st in states.items()}, "open_prs": []}}
    (tmp_path / "threads" / mod.CACHE_NAME).write_text(json.dumps(gh), encoding="utf-8")
    sys.argv = ["build_threads", "--root", str(tmp_path), "--offline"]
    mod.main()
    home = (tmp_path / "threads" / "index.html").read_text(encoding="utf-8")
    digest = (tmp_path / "threads" / "digest.md").read_text(encoding="utf-8")
    return home, digest


def flagged(home):
    return "Reports that may need closing" in home


def test_open_exploration_with_all_issues_closed_is_flagged(mod, tmp_path, capsys):
    home, digest = report_build(mod, tmp_path, {"study": ["kind: exploration", "issue: 135, 272"]}, {135: "CLOSED", 272: "CLOSED"})
    assert flagged(home) and "Reports that may need closing (1)" in digest
    assert "--set-status study led-to" in home and "--set-status study led-to" in digest
    assert "#135</a> closed" in home
    assert "report study may be finished" in capsys.readouterr().err
    assert "status:" not in (tmp_path / "study" / "summary.md").read_text(encoding="utf-8")  # nothing is changed


def test_not_flagged_when_one_issue_is_open_unknown_or_status_is_not_open(mod, tmp_path):
    home, _ = report_build(mod, tmp_path / "a", {"study": ["issue: 1, 2"]}, {1: "CLOSED", 2: "OPEN"})
    assert not flagged(home)
    home, _ = report_build(mod, tmp_path / "b", {"study": ["issue: 1, 2"]}, {1: "CLOSED"})
    assert not flagged(home)
    for status in ("led-to", "on-hold", "superseded"):
        home, _ = report_build(mod, tmp_path / status, {"study": [f"status: {status}", "issue: 1"]}, {1: "CLOSED"})
        assert not flagged(home)


def test_not_flagged_without_issue_field_for_prs_or_other_repositories(mod, tmp_path):
    home, _ = report_build(mod, tmp_path / "a", {"study": ["kind: exploration"]}, {1: "CLOSED"})
    assert not flagged(home)
    home, _ = report_build(mod, tmp_path / "b", {"page": ["kind: pr", "pr: 5", "issue: 1"]}, {1: "CLOSED"})
    assert not flagged(home)
    home, _ = report_build(mod, tmp_path / "c", {"study": ["issue: 1", "url: https://github.com/bright-fakl/isotile/issues/1"]}, {1: "CLOSED"})
    assert not flagged(home)


def test_issue_field_formats_and_proposals(mod, tmp_path):
    assert mod.issue_numbers("135, 272") == [135, 272]
    assert mod.issue_numbers("#385") == [385]
    assert mod.issue_numbers("74 75") == [74, 75]
    assert mod.issue_numbers("see the notes") == []
    home, _ = report_build(mod, tmp_path, {"idea": ["kind: proposal", "issue: #385"], "plain": ["issue: 74 75"]}, {385: "CLOSED", 74: "CLOSED", 75: "CLOSED"})
    assert home.count("--set-status") == 2


def test_unblocks_lists_the_dependent_ids_nearest_first_with_titles(mod, tmp_path):
    a = thread("flow", pend("T-1", "2026-12-01"))
    b = thread("voronoi", pend("T-2", "2026-12-02", 'after = "T-1"'), pend("D-3", "2026-12-03", 'after = "T-1"'))
    c = thread("sphere", pend("T-4", "2026-12-04", 'after = "T-2"'))
    data, home = build_many(mod, tmp_path, {"a": a, "b": b, "c": c})
    by_id = {i["id"]: i for i in data["items"]}
    ids = by_id["T-1"]["unblocks_ids"]
    assert [x["id"] for x in ids] == ["T-2", "D-3", "T-4"]
    assert [x["direct"] for x in ids if x["id"] in {"T-2", "D-3"}] == [True, True]
    assert next(x for x in ids if x["id"] == "T-4")["direct"] is False
    assert by_id["T-1"]["unblocks"] == 3 and all(x["title"] for x in ids)
    assert by_id["T-2"]["unblocks_ids"][0]["id"] == "T-4"
    assert by_id["T-4"]["unblocks_ids"] == []
    assert ">unblocks T-2, D-3, T-4</span>" in home
    assert "T-4: Do it." in home  # hover text
    digest = (tmp_path / "threads" / "digest.md").read_text(encoding="utf-8")
    assert "- Unblocks: " in digest and "T-4 (Do it.)" in digest


def test_unblocks_shows_a_thread_that_waits_as_a_whole_once(mod, tmp_path):
    a = 'title = "Blocker"\ncomponents = ["flow"]\nupdated = 2026-12-01\n' + pend("T-1", "2026-11-01")
    b = 'title = "Waiting thread"\ncomponents = ["voronoi"]\nupdated = 2026-12-01\nafter = "a"\n' + pend("T-2") + pend("D-3")
    data, home = build_many(mod, tmp_path, {"a": a, "b": b})
    by_id = {i["id"]: i for i in data["items"]}
    ids = by_id["T-1"]["unblocks_ids"]
    assert ids == [{"id": "b", "title": "Waiting thread", "direct": True, "thread": True}]
    assert by_id["T-1"]["unblocks"] == 2  # the count stays the number of items


def stub_thread(*numbers_urls):
    from types import SimpleNamespace

    return SimpleNamespace(items=[SimpleNamespace(number=n, url=u) for n, u in numbers_urls])


T384 = (384, "https://github.com/bright-fakl/carto-flow/pull/384")


def test_brief_labels_become_rows_and_continuation_lines_stay_with_their_row(mod):
    html = mod.brief_structured(stub_thread(), "Repositories: code a/b.\nIssue: first line\nsecond line\n\nOn yes: do it.\n\nA sentence, with a comma: not a label")
    assert "<dt>Repositories</dt><dd>code a/b.</dd>" in html
    assert "<dt>Issue</dt><dd>first line<br>second line</dd>" in html
    assert "<dt>On yes</dt>" in html
    assert "<p>A sentence, with a comma: not a label</p>" in html


def test_brief_urls_and_references_are_linked_only_when_unambiguous(mod):
    t = stub_thread(T384, (311, "https://github.com/bright-fakl/carto-flow/issues/311"))
    html = mod.brief_structured(t, "Report: see https://x.example/a/b/. PR 384 and issue 311, #311, but PR 2 is planned; carto-flow #5 and isotile#7 and bright-fakl/isotile#9.")
    assert '<a href="https://x.example/a/b/" rel="noopener">https://x.example/a/b/</a>.' in html
    assert 'PR <a href="https://github.com/bright-fakl/carto-flow/pull/384" rel="noopener">384</a>' in html
    assert 'issue <a href="https://github.com/bright-fakl/carto-flow/issues/311" rel="noopener">311</a>' in html
    assert 'rel="noopener">#311</a>' in html
    assert "PR 2 is planned" in html  # not an item of the thread: no link
    assert 'href="https://github.com/bright-fakl/carto-flow/issues/5"' in html
    assert 'href="https://github.com/bright-fakl/isotile/issues/9"' in html
    html = mod.brief_structured(t, "What: PRs 384 and 400")
    assert html.count("<a ") == 1 and ">384</a> and 400" in html


def test_brief_code_paths_and_lists(mod):
    html = mod.brief_structured(stub_thread(), "Code: `x = a < b`, src/carto_flow/a.py and tests/t.py, summary.md; 35 s/12 s and and/or stay text.\nSteps:\n- first\n- second\n\n1. one\n2. two")
    assert "<code>x = a &lt; b</code>" in html
    assert "<code>src/carto_flow/a.py</code>" in html and "<code>tests/t.py</code>" in html and "<code>summary.md</code>" in html
    assert "<code>35" not in html and "and/or" in html and "<code>and/or" not in html
    assert "<dd>" in html and "<ul><li>first</li><li>second</li></ul>" in html
    assert "<ol><li>one</li><li>two</li></ol>" in html


def test_brief_escaping_and_fallback(mod, tmp_path):
    html = mod.brief_structured(stub_thread(), 'Note: <script>alert(1)</script> & "q" https://x.example/?a=1&b=2')
    assert "<script>" not in html and "&lt;script&gt;" in html and "&amp;" in html
    assert 'href="https://x.example/?a=1&amp;b=2"' in html
    assert mod.brief_structured(stub_thread(), "Just a plain sentence, no label or list.") is None
    # on the page the fold, the copy button and the raw prompt stay; plain text falls back to the pre
    plain = THREAD.replace('brief = "Repo X, branch Y. On yes do A; on no do B."', 'brief = "Plain text only."')
    page = build(mod, tmp_path, OPEN, plain)
    assert '<pre class="brief">Plain text only.</pre>' in page and "Copy prompt (yes)" in page
    labeled = THREAD.replace('brief = "Repo X, branch Y. On yes do A; on no do B."', 'brief = "Repositories: code x/y.\\nOn yes: do A."')
    page = build(mod, tmp_path / "b", OPEN, labeled)
    assert '<div class="bf">' in page and "<summary>Action brief</summary>" in page and "Copy prompt (yes)" in page


def test_pending_json_items_carry_the_urls_of_the_threads_items_for_the_pane(mod, tmp_path):
    build(mod, tmp_path, OPEN)
    data = json.loads((tmp_path / "threads" / "pending.json").read_text(encoding="utf-8"))
    assert data["items"] and all(i["refs"] == {"1": "https://github.com/bright-fakl/carto-flow/pull/1"} for i in data["items"])


def test_a_task_answered_in_the_old_format_whose_pr_is_merged_counts_as_acted(mod, tmp_path):
    old = THREAD.replace('[[pending]]\nid = "T-1"', '[[timeline]]\ndate = 2026-12-02\ntext = "T-1 done (merge): Review PR 1 and merge it."\n\n[[pending]]\nid = "X-0"\ntask = "x"\nbrief = "x"\n\n[[pending]]\nid = "T-1"')
    merged = {"title": "x", "state": "MERGED", "merged": True, "createdAt": "2026-12-01T00:00:00Z", "mergedAt": "2026-12-05T12:00:00Z"}
    build(mod, tmp_path, merged, old)
    data = json.loads((tmp_path / "threads" / "pending.json").read_text(encoding="utf-8"))
    assert "T-1" in data["acted"] and data["acted_text"]["T-1"] == "PR 1 merged"
    open_state = {"title": "x", "state": "OPEN", "merged": False, "createdAt": "2026-12-01T00:00:00Z"}
    other = tmp_path / "o"
    build(mod, other, open_state, old)
    assert "T-1" not in json.loads((other / "threads" / "pending.json").read_text(encoding="utf-8"))["acted"]
