"""Tests for the open-issue list of pending.json and scripts/issues.py (claims and new), with a fake ``gh`` on PATH."""

from __future__ import annotations

import json
import os
import stat
import tomllib
from datetime import datetime, timedelta
from pathlib import Path

import pytest
from test_approvals import REPO, THREAD, build, data, digest, git, load, pjson, pr, world, write_cache  # noqa: F401

NOW = "2026-12-22T10:00:00Z"


@pytest.fixture(scope="module")
def iss():
    return load("issues")


def issue(n: int, title: str = "An issue", days: int = 3, labels: tuple = ()) -> dict:
    created = (datetime(2026, 12, 22) - timedelta(days=days)).strftime("%Y-%m-%dT00:00:00Z")
    return {"number": n, "title": title, "createdAt": created, "labels": list(labels), "url": f"https://github.com/{REPO}/issues/{n}"}


def cache(root: Path, issues: list, prs: dict | None = None, open_prs: list | None = None) -> None:
    write_cache(root, prs or {1: pr(), 2: pr()})
    p = root / "threads" / ".gh-cache.json"
    c = json.loads(p.read_text())
    c[REPO]["open_issues"] = issues
    c[REPO]["open_prs"] = open_prs or []
    p.write_text(json.dumps(c))


def rows(root: Path) -> dict:
    return {r["number"]: r for r in pjson(root)["issues"]}


def thread_with(work: Path, extra: str) -> None:
    p = work / "threads/t/thread.toml"
    p.write_text(p.read_text().replace("[[pending]]", extra + "\n[[pending]]", 1))


def test_issue_states_order_no_bodies_and_the_exclusion(world):
    work, _, _ = world
    thread_with(work, "[[items]]\nissue = 11\n\n[[items]]\nissue = 12\n\n[[items]]\nissue = 92\n")
    cache(
        work,
        [issue(10, "Untracked", 40, ("sphere",)), issue(11, "Tracked", 5), issue(12, "Has a pr", 6), issue(13, "Claimed", 1), issue(92, "SECRET-TITLE", 90)],
        open_prs=[{**pr(), "number": 50, "closingIssuesReferences": {"nodes": [{"number": 12}]}}],
    )
    (work / "threads/issues.toml").write_text('[[claims]]\nissue = 13\nstate = "in-progress"\nby = "ann"\nsince = "2026-12-22T09:00:00Z"\n')
    result = build(work)
    assert result.returncode == 0 and "SECRET-TITLE" not in result.stdout + result.stderr
    r = rows(work)
    assert 92 not in r and {k: v["state"] for k, v in r.items()} == {10: "untracked", 11: "tracked", 12: "has-pr", 13: "in-progress"}
    assert [x["number"] for x in pjson(work)["issues"]] == [13, 12, 11, 10]
    assert r[12]["pr"] == 50 and r[11]["thread"] == "t" and r[10]["component"] == "sphere" and r[11]["component"] == "voronoi"
    assert r[13]["claim"]["by"] == "ann" and r[10]["age_days"] == 40 and r[10]["labels"] == ["sphere"]
    assert set(r[10]) == {"number", "title", "labels", "created", "url", "thread", "thread_url", "component", "state", "pr", "claim", "deferred_until", "age_days"}
    blob = "".join(p.read_text() for p in (work / "threads").rglob("*") if p.suffix in {".html", ".md", ".json"} and p.name != ".gh-cache.json")
    assert "SECRET-TITLE" not in blob


def test_attention_for_an_issue_with_a_pr_but_no_thread_and_for_an_old_untracked_one(world):
    work, _, _ = world
    cache(work, [issue(20, "Pr only", 2), issue(21, "Old", 31), issue(22, "Young", 30), issue(23, "Tracked old", 99)],
          open_prs=[{**pr(), "number": 51, "closingIssuesReferences": {"nodes": [{"number": 20}]}}])
    thread_with(work, "[[items]]\nissue = 23\n")
    build(work)
    texts = [x["text"] for x in pjson(work)["attention"] if x["id"].startswith("issue:")]
    assert texts == ["issue #20 has an open PR (#51) but is in no thread", "issue #21 has been in no thread for 31 days"]
    assert "issue #20" in (work / "threads/digest.md").read_text()


def test_fail_closed_without_issue_data_and_pending_json_check_ignores_issue_ages(world):
    work, _, _ = world
    build(work)
    assert pjson(work)["issues"] == []  # a cache without open issues: nothing listed, nothing flagged
    assert build(work, "--check").returncode == 0


def test_claims_are_idempotent_refuse_a_second_owner_and_release(iss, world, capsys):
    work, _, _ = world
    cache(work, [issue(30)])
    a = ["--root", str(work), "--offline"]
    assert iss.main([*a, "--start", "30", "ann"]) == 0
    head = git(work, "rev-parse", "HEAD")
    assert iss.main([*a, "--start", "30", "ann"]) == 0 and git(work, "rev-parse", "HEAD") == head
    assert iss.main([*a, "--start", "30", "bob"]) == 1 and "claimed by ann" in capsys.readouterr().err
    assert rows(work)[30]["state"] == "in-progress"
    assert iss.main([*a, "--start", "31", "ann"]) == 1 and "not an open issue" in capsys.readouterr().err
    assert iss.main([*a, "--start", "92", "ann"]) == 1
    assert iss.main([*a, "--done", "30", "fixed in PR 5"]) == 0
    assert rows(work)[30]["claim"]["state"] == "done" and rows(work)[30]["state"] == "untracked"
    head = git(work, "rev-parse", "HEAD")
    assert iss.main([*a, "--done", "30", "fixed in PR 5"]) == 0 and git(work, "rev-parse", "HEAD") == head
    assert iss.main([*a, "--start", "30", "bob"]) == 0  # a finished claim can be taken again
    assert iss.main([*a, "--release", "30"]) == 0 and rows(work)[30]["claim"] is None
    assert iss.main([*a, "--release", "30"]) == 0 and git(work, "log", "-1", "--format=%s").startswith("issue 30: claim released")
    assert tomllib.loads((work / "threads/issues.toml").read_text()).get("claims", []) == []


@pytest.fixture()
def fake_gh(tmp_path, monkeypatch):
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    log = tmp_path / "gh.log"
    gh = bin_dir / "gh"
    gh.write_text(f'#!/bin/sh\necho "$@" >> "{log}"\nwhile [ $# -gt 0 ]; do if [ "$1" = "--body-file" ]; then cat "$2" >> "{log}"; fi; shift; done\necho https://github.com/{REPO}/issues/501\n')
    gh.chmod(gh.stat().st_mode | stat.S_IEXEC)
    monkeypatch.setenv("PATH", f"{bin_dir}{os.pathsep}{os.environ['PATH']}")
    return log


def test_new_previews_without_yes_and_creates_with_yes(iss, world, fake_gh, capsys):
    work, _, _ = world
    a = ["--root", str(work), "--offline"]
    args = ["new", "Add a thing", "--body", "It should do X.", "--thread", "t", "--label", "enhancement", "--start", "--who", "ann"]
    assert iss.main([*a, *args]) == 0
    out = capsys.readouterr().out
    assert "Title: Add a thing" in out and "Nothing was created" in out and "Thread: t" in out and not fake_gh.exists()
    head = git(work, "rev-parse", "HEAD")
    assert iss.main([*a, *args, "--yes"]) == 0
    log = fake_gh.read_text()
    assert f"issue create -R {REPO} --title Add a thing" in log and "--label enhancement" in log and "It should do X." in log
    assert {"issue": 501} in [{"issue": i["issue"]} for i in data(work)["items"] if "issue" in i]
    assert tomllib.loads((work / "threads/issues.toml").read_text())["claims"][0]["by"] == "ann"
    assert git(work, "rev-parse", "HEAD") != head and git(work, "log", "-1", "--format=%s").startswith("issue 501: opened")


def test_new_with_a_new_thread_and_the_refusals(iss, world, fake_gh, capsys):
    work, _, _ = world
    a = ["--root", str(work), "--offline"]
    assert iss.main([*a, "new", "Fresh", "--body", "Why.", "--thread", "new:fresh", "--component", "sphere", "--yes"]) == 0
    t = tomllib.loads((work / "threads/fresh/thread.toml").read_text())
    assert t["items"] == [{"issue": 501}] and t["components"] == ["sphere"]
    log_size = fake_gh.stat().st_size
    capsys.readouterr()
    bad = [
        (["new", "", "--body", "x"], "title is empty"),
        (["new", "T", "--body", "  "], "body is empty"),
        (["new", "T", "--body", "see /home/someone/x"], "a local path"),
        (["new", "T", "--body", "mail me at a.b@example.org"], "an e-mail address"),
        (["new", "T", "--body", "this is about issue 92"], "excluded issue"),
        (["new", "Web tool study", "--body", "x"], "excluded issue"),
        (["new", "T", "--body", "x", "--thread", "missing"], "does not exist"),
        (["new", "T", "--body", "x", "--thread", "new:fresh", "--component", "sphere"], "exists already"),
        (["new", "T", "--body", "x", "--thread", "new:other"], "needs --component"),
        (["new", "T", "--body", "x", "--component", "nope"], "unknown component"),
    ]
    for argv, msg in bad:
        assert iss.main([*a, *argv, "--yes"]) == 1, argv
        assert msg in capsys.readouterr().err
    assert fake_gh.stat().st_size == log_size  # gh never ran for a refused draft


def finding(root: Path, n: int) -> dict | None:
    return next((x for x in pjson(root)["attention"] if x["id"] == f"issue:{n}"), None)


def test_findings_have_a_scope_and_a_suggested_thread(world):
    work, _, _ = world
    thread_with(work, "[[items]]\npr = 50\n")
    cache(work, [issue(20, "Pr in a thread", 2), issue(21, "Pr nowhere", 2), issue(22, "Old", 45)],
          prs={1: pr(), 2: pr(), 50: pr()},
          open_prs=[{**pr(), "number": 50, "closingIssuesReferences": {"nodes": [{"number": 20}]}},
                    {**pr(), "number": 61, "closingIssuesReferences": {"nodes": [{"number": 21}]}}])
    build(work)
    a = pjson(work)["attention"]
    assert {x["scope"] for x in a if x["id"].startswith("issue:")} == {"issues"}
    assert {x["scope"] for x in a if not x["id"].startswith("issue:")} <= {"decisions"}
    f20, f21, f22 = finding(work, 20), finding(work, 21), finding(work, 22)
    assert (f20["kind"], f20["suggested_thread"], f20["issue"]) == ("open-pr", "t", 20)
    assert f20["fix"] == "python3 scripts/issues.py --track 20 --thread t"
    assert (f21["kind"], f21["suggested_thread"]) == ("open-pr", "") and "<slug>" in f21["fix"]
    assert f22["kind"] == "untracked" and "--defer 22" in f22["fix"]
    assert "issue #22 has been in no thread" in digest(work)  # the digest keeps every finding


def test_a_deferred_finding_disappears_until_the_date_and_returns(iss, world, monkeypatch):
    work, _, _ = world
    cache(work, [issue(30, "Old", 60)])
    build(work)
    assert finding(work, 30) is not None
    assert iss.main(["--root", str(work), "--offline", "--defer", "30", "--days", "10"]) == 0
    assert finding(work, 30) is None and rows(work)[30]["deferred_until"] == "2027-01-01"
    head = git(work, "rev-parse", "HEAD")
    assert iss.main(["--root", str(work), "--offline", "--defer", "30", "--days", "10"]) == 0 and git(work, "rev-parse", "HEAD") == head
    monkeypatch.setenv("THREADS_NOW", "2026-12-31T10:00:00Z")
    build(work)
    assert finding(work, 30) is None
    monkeypatch.setenv("THREADS_NOW", "2027-01-01T10:00:00Z")
    build(work)
    assert finding(work, 30) is not None and rows(work)[30]["deferred_until"] == ""


def test_track_is_idempotent_and_refuses_unknown_threads_and_the_excluded_issue(iss, world, capsys):
    work, _, _ = world
    cache(work, [issue(40, "Old", 60)])
    a = ["--root", str(work), "--offline"]
    assert iss.main([*a, "--track", "40", "--thread", "t"]) == 0
    assert {"issue": 40} in [{"issue": i["issue"]} for i in data(work)["items"] if "issue" in i]
    assert git(work, "log", "-1", "--format=%s").startswith("issue 40: tracked in t")
    head = git(work, "rev-parse", "HEAD")
    assert iss.main([*a, "--track", "40", "--thread", "t"]) == 0 and git(work, "rev-parse", "HEAD") == head
    capsys.readouterr()
    assert iss.main([*a, "--track", "40", "--thread", "nope"]) == 1 and "does not exist" in capsys.readouterr().err
    assert iss.main([*a, "--track", "92", "--thread", "t"]) == 1
    assert iss.main([*a, "--track", "41", "--thread", "t"]) == 1 and "not an open issue" in capsys.readouterr().err
    assert iss.main([*a, "--track", "40"]) == 1
    assert rows(work)[40]["state"] == "tracked" and finding(work, 40) is None


def test_close_previews_without_yes_then_closes_with_a_timeline_note(iss, world, fake_gh, capsys):
    work, _, _ = world
    thread_with(work, "[[items]]\nissue = 50\n")
    cache(work, [issue(50, "Tracked", 60), issue(51, "Untracked", 60)])
    a = ["--root", str(work), "--offline"]
    assert iss.main([*a, "--close", "50", "--reason", "not planned"]) == 0
    assert "Would run: gh issue close 50" in capsys.readouterr().out and not fake_gh.exists()
    assert iss.main([*a, "--close", "50", "--reason", "not planned", "--yes"]) == 0
    assert fake_gh.read_text().strip() == f'issue close 50 -R {REPO} --reason not planned'
    note = [t for t in data(work)["timeline"] if t.get("link") == "issue:50"]
    assert note and "closed (not planned)" in note[0]["text"]
    head = git(work, "rev-parse", "HEAD")
    assert iss.main([*a, "--close", "50", "--reason", "not planned", "--yes"]) == 0 and git(work, "rev-parse", "HEAD") == head
    assert iss.main([*a, "--close", "51", "--reason", "not planned", "--yes"]) == 0  # untracked: recorded in issues.toml
    assert "[[closed]]" in (work / "threads/issues.toml").read_text()
    capsys.readouterr()
    for argv, msg in [(["--close", "92", "--reason", "not planned", "--yes"], "cannot"), (["--close", "99", "--reason", "not planned", "--yes"], "not an open issue"),
                      (["--close", "52", "--reason", "whatever", "--yes"], "--reason")]:
        assert iss.main([*a, *argv]) == 1 and msg in capsys.readouterr().err
    assert len(fake_gh.read_text().strip().splitlines()) == 2
