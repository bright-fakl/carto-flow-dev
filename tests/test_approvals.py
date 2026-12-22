"""Tests for the approval states: answer.py --acted/--start/--release/--note/--withdraw/--check, the build's derived
closing and Needs attention, against real git repositories (a bare remote, a checkout, a 'workflow' clone) and fake
GitHub data in the cache. The last test runs seeded random sequences and checks the invariants."""

from __future__ import annotations

import contextlib
import importlib.util
import io
import json
import os
import random
import shutil
import subprocess
import sys
import tomllib
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
REPO = "bright-fakl/carto-flow"
T0 = "2026-12-22T10:00:00Z"

THREAD = """title = "T"
components = ["voronoi"]
updated = 2026-12-01

[[items]]
pr = 1

[[items]]
pr = 2

[[pending]]
id = "D-1"
question = "Q1?"
on_yes = "Do A."
on_no = "Do B."
brief = "Repo X."
asked = 2026-12-20

[[pending]]
id = "D-2"
question = "Q2?"
on_yes = "Do nothing, leave as is."
brief = "Repo X."
asked = 2026-12-20

[[pending]]
id = "T-1"
task = "Review PR 1 and merge it."
reply = "merge"
brief = "Review PR 1."
ref = "pr:1"
asked = 2026-12-20

[[pending]]
id = "T-2"
task = "Check the data by hand."
reply = "done"
on_yes = "Run the check."
brief = "Check it."
asked = 2026-12-20

[[pending]]
id = "T-3"
task = "Review PR 2 and merge it."
reply = "merge"
brief = "Review PR 2."
asked = 2026-12-20

[cold]
done = ["x"]
next = ["y"]
reproduce = ["z"]
risks = ["w"]
"""


def pr(state: str = "OPEN", merged: bool = False) -> dict:
    out = {"title": "x", "state": state, "merged": merged, "createdAt": "2026-12-01T00:00:00Z"}
    if merged:
        out["mergedAt"] = "2026-12-22T11:00:00Z"
    elif state == "CLOSED":
        out["closedAt"] = "2026-12-22T11:00:00Z"
    return out


def load(name: str):
    spec = importlib.util.spec_from_file_location(name, SCRIPTS / f"{name}.py")
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


@pytest.fixture(scope="module")
def ans():
    return load("answer")


@pytest.fixture(scope="module")
def sy():
    return load("sync")


def git(cwd: Path, *args: str) -> str:
    return subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True, text=True).stdout


def build(root: Path, *extra: str, env: dict | None = None) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, str(SCRIPTS / "build_threads.py"), "--root", str(root), "--offline", *extra],
                          capture_output=True, text=True, check=False, env=env)


def write_cache(root: Path, prs: dict[int, dict]) -> None:
    cache = {REPO: {"items": {str(n): d for n, d in prs.items()}, "open_prs": []}}
    (root / "threads" / ".gh-cache.json").write_text(json.dumps(cache), encoding="utf-8")


@pytest.fixture()
def world(tmp_path, monkeypatch):
    """(work checkout, workflow clone, remote); the checkout tracks the remote."""
    for k in ("GIT_AUTHOR_NAME", "GIT_COMMITTER_NAME"):
        monkeypatch.setenv(k, "t")
    for k in ("GIT_AUTHOR_EMAIL", "GIT_COMMITTER_EMAIL"):
        monkeypatch.setenv(k, "t@example.org")
    monkeypatch.setenv("THREADS_NOW", T0)
    remote = tmp_path / "remote.git"
    subprocess.run(["git", "init", "-q", "--bare", "-b", "main", str(remote)], check=True)
    work = tmp_path / "work"
    (work / "threads" / "t").mkdir(parents=True)
    (work / "threads" / "t" / "thread.toml").write_text(THREAD, encoding="utf-8")
    write_cache(work, {1: pr(), 2: pr()})
    (work / ".gitignore").write_text("threads/.gh-cache.json\n", encoding="utf-8")
    git(work, "init", "-q", "-b", "main")
    build(work)
    git(work, "add", "-A")
    git(work, "commit", "-qm", "start")
    git(work, "remote", "add", "origin", str(remote))
    git(work, "push", "-q", "-u", "origin", "main")
    wf = tmp_path / "wf"
    subprocess.run(["git", "clone", "-q", str(remote), str(wf)], check=True)
    write_cache(wf, {1: pr(), 2: pr()})
    return work, wf, remote


def now(monkeypatch, stamp: str) -> None:
    monkeypatch.setenv("THREADS_NOW", stamp)


def run(ans, root: Path, *args: str) -> int:
    return ans.main(["--root", str(root), "--offline", *args])


def data(root: Path) -> dict:
    return tomllib.loads((root / "threads/t/thread.toml").read_text(encoding="utf-8"))


def pjson(root: Path) -> dict:
    return json.loads((root / "threads/pending.json").read_text(encoding="utf-8"))


def digest(root: Path) -> str:
    return (root / "threads/digest.md").read_text(encoding="utf-8")


def approval(root: Path, pid: str) -> dict:
    return next(a for a in data(root)["approvals"] if a["id"] == pid)


def generated(root: Path) -> dict[str, str]:
    return {str(p.relative_to(root)): p.read_text(encoding="utf-8") for p in sorted((root / "threads").rglob("*")) if p.suffix in {".html", ".md", ".json"} and p.name != ".gh-cache.json"}


# ---------------------------------------------------------------------------


def test_an_answer_is_approved_not_done_and_the_digest_lists_it_first(ans, world):
    work, _, _ = world
    assert run(ans, work, "D-1", "yes", "go", "T-1", "merge", "D-2", "yes") == 0
    d = data(work)
    assert [a["id"] for a in d["approvals"]] == ["D-1", "T-1"]  # D-2 needs no action: closed at answer time
    assert {x["id"] for x in d["decisions"]} == {"D-1", "D-2"}
    a = approval(work, "D-1")
    assert (a["state"], a["action"], a["comment"], a["approved"]) == ("approved", "Do A.", "go", T0)
    assert approval(work, "T-1")["pr"] == "pr:1"
    text = digest(work)
    assert text.index("## Approved, waiting for action (2)") < text.index("## Waiting for you")
    assert "PR 1 not merged" in text and "Action to take (recorded when approved): Do A." in text
    assert [x["id"] for x in pjson(work)["approved"]] == ["D-1", "T-1"]
    assert "Approved, waiting for action" in (work / "threads/index.html").read_text(encoding="utf-8")
    # the message was never delivered: nothing is lost, nothing closes by itself
    assert {x["id"] for x in pjson(work)["items"]} == {"T-2", "T-3"}
    assert not pjson(work)["attention"]


def test_building_twice_is_identical(ans, world):
    work, _, _ = world
    run(ans, work, "D-1", "yes", "T-1", "merge")
    first = generated(work)
    assert build(work).returncode == 0 and generated(work) == first


def test_acted_but_not_recorded_lingers_goes_stale_and_acted_closes_it(ans, world, monkeypatch, capsys):
    work, _, _ = world
    run(ans, work, "D-1", "yes", "T-2", "done")
    now(monkeypatch, "2026-12-22T15:30:00Z")  # 5.5 hours later
    build(work)
    p = pjson(work)
    assert [a["id"] for a in p["approved"]] == ["D-1", "T-2"] and all(a["stale"] for a in p["approved"])
    assert {x["id"] for x in p["attention"]} == {"D-1", "T-2"}
    assert "Needs attention" in (work / "threads/index.html").read_text(encoding="utf-8")
    assert digest(work).index("## Needs attention (2)") < digest(work).index("## Approved")
    capsys.readouterr()
    assert ans.main(["--root", str(work), "--check"]) == 1
    assert "D-1: approved 5 h ago, not acted" in capsys.readouterr().out
    assert run(ans, work, "--acted", "D-1", "ran it", "--who", "agent-a") == 0
    a = approval(work, "D-1")
    assert (a["state"], a["acted_what"], a["acted_by"]) == ("done", "ran it", "agent-a")
    assert [x["id"] for x in pjson(work)["approved"]] == ["T-2"]
    assert "D-1 done: ran it" in (work / "threads/t/index.html").read_text(encoding="utf-8")


def test_a_failed_merge_is_noted_and_stays_approved(ans, world):
    work, _, _ = world
    run(ans, work, "T-1", "merge")
    assert run(ans, work, "--note", "T-1", "merge failed: conflicts with main") == 0
    head = git(work, "rev-parse", "HEAD")
    assert run(ans, work, "--note", "T-1", "merge failed: conflicts with main") == 0  # repeated: nothing changes
    assert git(work, "rev-parse", "HEAD") == head
    assert approval(work, "T-1")["state"] == "approved"
    assert "Note: merge failed: conflicts with main" in digest(work)
    assert pjson(work)["approved"][0]["note"] == "merge failed: conflicts with main"
    # acted without a merge does not close a PR task
    assert run(ans, work, "--acted", "T-1", "asked the agent") == 0
    assert approval(work, "T-1")["state"] == "approved" and "T-1" in {a["id"] for a in pjson(work)["approved"]}


def test_a_pr_merged_by_hand_closes_the_task_without_a_click(ans, world):
    work, _, _ = world
    write_cache(work, {1: pr("MERGED", True), 2: pr()})
    assert build(work).returncode == 0
    assert "T-1" not in {x["id"] for x in pjson(work)["items"]}
    assert "T-1 closed: merged on GitHub" in (work / "threads/t/index.html").read_text(encoding="utf-8")
    # an approved PR task closes the same way
    write_cache(work, {1: pr(), 2: pr()})
    run(ans, work, "T-3", "merge")
    assert [a["id"] for a in pjson(work)["approved"]] == ["T-3"]
    write_cache(work, {1: pr("MERGED", True), 2: pr("MERGED", True)})
    build(work)
    assert pjson(work)["approved"] == [] and "T-3" not in {x["id"] for x in pjson(work)["items"]}


def test_a_pr_closed_unmerged_is_flagged_and_never_closes(ans, world, capsys):
    work, _, _ = world
    run(ans, work, "T-3", "merge")
    write_cache(work, {1: pr("CLOSED"), 2: pr("CLOSED")})
    result = build(work)
    found = {x["id"]: x["text"] for x in pjson(work)["attention"]}
    assert found["T-3"].startswith("T-3: PR 2 closed, not merged") and "T-1: PR 1 closed, not merged" in found["T-1"]
    assert "needs attention" in result.stderr
    assert "T-3" in {a["id"] for a in pjson(work)["approved"]}
    capsys.readouterr()
    assert ans.main(["--root", str(work), "--check"]) == 1
    assert "--withdraw T-3" in capsys.readouterr().out


def test_a_wrong_verdict_is_withdrawn_with_history_and_refused_once_acted(ans, world):
    work, _, _ = world
    run(ans, work, "D-1", "no,", "wrong")
    git(work, "push", "-q")  # pushed: --undo would refuse
    assert run(ans, work, "--undo", "D-1") == 1
    assert run(ans, work, "--withdraw", "D-1", "I meant yes") == 0
    d = data(work)
    assert "D-1" in {p["id"] for p in d["pending"]} and "D-1" not in {x["id"] for x in d.get("decisions", [])}
    assert not d.get("approvals")
    assert "D-1 approval withdrawn (no" in d["timeline"][0]["text"] and "I meant yes" in d["timeline"][0]["text"]
    assert next(p for p in d["pending"] if p["id"] == "D-1")["on_yes"] == "Do A."
    head = git(work, "rev-parse", "HEAD")
    assert run(ans, work, "--withdraw", "D-1", "I meant yes") == 0 and git(work, "rev-parse", "HEAD") == head
    # it can be answered again under the same id; once acted it cannot be withdrawn
    assert run(ans, work, "D-1", "yes") == 0
    assert run(ans, work, "--acted", "D-1", "done it") == 0
    assert run(ans, work, "--withdraw", "D-1", "no") == 1


def test_duplicate_agents_are_stopped_by_the_claim(ans, world, capsys):
    work, _, _ = world
    run(ans, work, "D-1", "yes")
    assert run(ans, work, "--start", "D-1", "agent-a") == 0
    assert approval(work, "D-1")["state"] == "in-progress"
    head = git(work, "rev-parse", "HEAD")
    assert run(ans, work, "--start", "D-1", "agent-a") == 0 and git(work, "rev-parse", "HEAD") == head
    capsys.readouterr()
    assert run(ans, work, "--start", "D-1", "agent-b") == 1
    assert "already in progress by agent-a" in capsys.readouterr().err
    assert run(ans, work, "--start", "D-1", "agent-b", "--force") == 0
    assert approval(work, "D-1")["started_by"] == "agent-b"
    assert run(ans, work, "--release", "D-1") == 0
    assert approval(work, "D-1")["state"] == "approved" and "started_by" not in approval(work, "D-1")
    assert run(ans, work, "--release", "D-1") == 0  # repeated
    assert run(ans, work, "--start", "D-2", "x") == 1  # not approved


def test_an_unpushed_answer_is_listed_by_check(ans, world, capsys):
    work, _, _ = world
    run(ans, work, "D-2", "yes")
    capsys.readouterr()
    assert ans.main(["--root", str(work), "--check"]) == 1
    assert "not pushed" in capsys.readouterr().out
    git(work, "push", "-q")
    assert ans.main(["--root", str(work), "--check"]) == 0


def test_check_lists_an_out_of_date_pending_json_and_open_questions_older_than_14_days(ans, world, monkeypatch, capsys):
    work, _, _ = world
    git(work, "push", "-q")
    p = work / "threads/t/thread.toml"
    p.write_text(p.read_text(encoding="utf-8").replace("Q2?", "Q2 changed?"), encoding="utf-8")
    capsys.readouterr()
    assert ans.main(["--root", str(work), "--check"]) == 1
    assert "pending.json is out of date" in capsys.readouterr().out
    build(work)
    assert ans.main(["--root", str(work), "--check"]) == 0
    now(monkeypatch, "2027-01-10T10:00:00Z")
    build(work)
    assert {"D-1", "D-2", "T-1", "T-2", "T-3"} <= {x["id"] for x in pjson(work)["attention"]}


def test_github_unreachable_keeps_the_last_known_state_and_flips_nothing(ans, world, tmp_path):
    work, _, _ = world
    run(ans, work, "T-1", "merge", "T-3", "merge")
    write_cache(work, {1: pr()})  # PR 2 is unknown to the cache
    fake = tmp_path / "bin"
    fake.mkdir()
    (fake / "gh").write_text("#!/bin/sh\nexit 1\n", encoding="utf-8")
    (fake / "gh").chmod(0o755)
    env = {**os.environ, "PATH": f"{fake}{os.pathsep}{os.environ['PATH']}"}
    before = {a["id"]: a for a in pjson(work)["approved"]}
    out = subprocess.run([sys.executable, str(SCRIPTS / "build_threads.py"), "--root", str(work)], capture_output=True, text=True, env=env, check=False)
    assert out.returncode == 0 and "GitHub unavailable" in out.stderr
    after = {a["id"]: a for a in pjson(work)["approved"]}
    assert after["T-1"]["missing"] == "PR 1 not merged" and after["T-3"]["missing"].startswith("PR 2 state unknown")
    assert set(after) == set(before) and all(a["state"] == "approved" and not a["problem"] for a in after.values())
    assert not pjson(work)["attention"]


def test_a_sync_conflict_with_a_workflow_rebuild_resolves_with_approved_items(ans, sy, world):
    work, wf, remote = world
    run(ans, work, "D-1", "yes", "T-1", "merge")
    for name in ("threads/index.html", "threads/digest.md", "threads/t/index.html", "threads/pending.json"):
        with (wf / name).open("a", encoding="utf-8") as handle:
            handle.write("\n<!-- workflow -->\n")
    git(wf, "commit", "-qam", "Update review status from PR states")
    git(wf, "push", "-q")
    git(work, "fetch", "-q")
    assert "committed the rebuilt pages" in sy.sync(work, offline=True)
    assert [a["id"] for a in data(work)["approvals"]] == ["D-1", "T-1"]
    assert [a["id"] for a in pjson(work)["approved"]] == ["D-1", "T-1"]
    assert "<!-- workflow -->" not in digest(work)


def test_a_rebuilt_but_uncommitted_page_that_conflicts_with_upstream_is_rebuilt_by_sync(ans, sy, world):
    work, wf, _ = world
    run(ans, work, "D-1", "yes")
    with (work / "threads/digest.md").open("a", encoding="utf-8") as handle:
        handle.write("\nlocal rebuild, not committed\n")
    with (wf / "threads/digest.md").open("a", encoding="utf-8") as handle:
        handle.write("\nworkflow rebuild\n")
    git(wf, "commit", "-qam", "Update review status from PR states")
    git(wf, "push", "-q")
    git(work, "fetch", "-q")
    sy.sync(work, offline=True)
    assert git(work, "diff", "--name-only", "--diff-filter=U") == ""
    assert "<<<<<<<" not in digest(work) and "local rebuild" not in digest(work)
    assert "D-1" in digest(work) and git(work, "stash", "list") != ""


def test_a_task_without_a_verifiable_link_warns_at_build_and_is_closed_by_acted(ans, world, capsys):
    work, _, _ = world
    run(ans, work, "T-2", "done")
    assert data(work)["approvals"][0]["state"] == "approved"
    result = build(work)
    assert "T-2 has no verifiable link" in result.stderr
    assert "no verifiable link" in pjson(work)["approved"][0]["missing"]
    assert run(ans, work, "--acted", "T-2", "ran the check") == 0
    assert pjson(work)["approved"] == [] and "T-2" not in {x["id"] for x in pjson(work)["items"]}


def test_the_action_is_a_snapshot_of_the_text_at_answer_time(ans, world):
    work, _, _ = world
    run(ans, work, "D-1", "yes")
    p = work / "threads/t/thread.toml"
    p.write_text(p.read_text(encoding="utf-8").replace('text = "Do A."', 'text = "Do something else."'), encoding="utf-8")
    build(work)
    assert approval(work, "D-1")["action"] == "Do A."
    assert pjson(work)["approved"][0]["action"] == "Do A." and "Do A." in digest(work)


def test_undo_takes_back_an_unpushed_approval_and_refuses_after_a_claim(ans, world):
    work, _, _ = world
    run(ans, work, "D-1", "yes", "T-1", "merge")
    assert run(ans, work, "--undo", "D-1", "T-1") == 0
    d = data(work)
    assert {"D-1", "T-1"} <= {p["id"] for p in d["pending"]} and not d.get("approvals") and not d.get("decisions")
    run(ans, work, "D-1", "yes")
    run(ans, work, "--start", "D-1", "agent-a")
    assert run(ans, work, "--undo", "D-1") == 1


def test_undo_of_an_acted_item_says_to_ask_a_new_question(ans, world, capsys):
    work, _, _ = world
    run(ans, work, "D-1", "yes")
    run(ans, work, "--acted", "D-1", "done it")
    capsys.readouterr()
    assert run(ans, work, "--undo", "D-1") == 1
    assert "ask a new question" in capsys.readouterr().err
    run(ans, work, "T-2", "done")
    run(ans, work, "--start", "T-2", "agent-a")
    assert run(ans, work, "--undo", "T-2") == 1
    assert "use --withdraw" in capsys.readouterr().err


def test_pending_json_lists_the_acted_ids(ans, world):
    work, _, _ = world
    run(ans, work, "D-1", "yes")
    run(ans, work, "--acted", "D-1", "done it")
    assert "D-1" in pjson(work)["acted"]


def test_a_stale_in_progress_claim_is_listed_with_its_release_command(ans, world, monkeypatch):
    work, _, _ = world
    run(ans, work, "D-1", "yes")
    run(ans, work, "--start", "D-1", "agent-a")
    now(monkeypatch, "2026-12-22T15:00:01Z")
    build(work)
    found = pjson(work)["attention"]
    assert found[0]["text"].startswith("D-1: in progress by agent-a for 5 h") and found[0]["fix"].endswith("--release D-1")


# ---------------------------------------------------------------------------
# Invariants over random sequences
# ---------------------------------------------------------------------------

OPS = ("answer", "answer", "answer", "undo", "withdraw", "start", "release", "acted", "note", "merge", "close", "workflow", "sync", "advance")
IDS = ("D-1", "D-2", "T-1", "T-2", "T-3")


def fast_build(ans, monkeypatch) -> None:
    """Run the builds that answer.py starts in this process (one interpreter start less per step)."""
    bt = sys.modules["build_threads"]
    real = ans.run

    def run(cmd, cwd, check=True):
        if len(cmd) > 2 and str(cmd[1]).endswith("build_threads.py"):
            out, err = io.StringIO(), io.StringIO()
            argv, code = sys.argv, 0
            sys.argv = [cmd[1], *cmd[2:]]
            try:
                with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
                    bt.main()
            except SystemExit as exc:
                code = int(exc.code or 0)
            except Exception as exc:  # noqa: BLE001
                err.write(repr(exc))
                code = 1
            finally:
                sys.argv = argv
            return subprocess.CompletedProcess(cmd, code, out.getvalue(), err.getvalue())
        return real(cmd, cwd, check)

    monkeypatch.setattr(ans, "run", run)


def build_here(root: Path, *extra: str) -> subprocess.CompletedProcess:
    bt = sys.modules["build_threads"]
    out, err = io.StringIO(), io.StringIO()
    argv, code = sys.argv, 0
    sys.argv = ["build_threads.py", "--root", str(root), "--offline", *extra]
    try:
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            bt.main()
    except SystemExit as exc:
        code = int(exc.code or 0)
    finally:
        sys.argv = argv
    return subprocess.CompletedProcess([], code, out.getvalue(), err.getvalue())


class Sandbox:
    def __init__(self, base: Path, template: Path, ans, sy, rng: random.Random):
        self.ans, self.sy, self.rng = ans, sy, rng
        self.remote = base / "remote.git"
        shutil.copytree(template, self.remote)
        self.work, self.wf = base / "work", base / "wf"
        subprocess.run(["git", "clone", "-q", str(self.remote), str(self.work)], check=True, capture_output=True)
        subprocess.run(["git", "clone", "-q", str(self.remote), str(self.wf)], check=True, capture_output=True)
        self.prs = {1: pr(), 2: pr()}
        write_cache(self.work, self.prs)
        write_cache(self.wf, self.prs)
        self.clock = 0
        self.ok: dict[str, int] = {}

    def call(self, *args: str) -> int:
        err = io.StringIO()
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(err):
            rc = self.ans.main(["--root", str(self.work), "--offline", *args])
        key = args[0] if args[0].startswith("--") else "answer"
        self.ok[key] = self.ok.get(key, 0) + (rc == 0)
        return rc

    def step(self, op: str) -> tuple[str, ...]:
        done = self._step(op)
        return done

    def _step(self, op: str) -> tuple[str, ...]:
        pid = self.rng.choice(IDS)
        d = data(self.work)
        mine = [a["id"] for a in d.get("approvals", [])] if op in {"start", "release", "acted", "note", "withdraw", "undo"} else []
        if op == "undo":
            mine += [x["id"] for x in d.get("decisions", []) if x.get("id")]
        if mine and self.rng.random() < 0.85:
            pid = self.rng.choice(mine)
        if op == "answer":
            self.call(pid, "yes" if pid.startswith("D-") else "merge", "c")
        elif op == "undo":
            self.call("--undo", pid)
        elif op == "withdraw":
            self.call("--withdraw", pid, "why")
        elif op == "start":
            self.call("--start", pid, self.rng.choice(("agent-a", "agent-b")), *(["--force"] if self.rng.random() < 0.3 else []))
        elif op == "release":
            self.call("--release", pid)
        elif op == "acted":
            self.call("--acted", pid, "did it", *(["--force"] if self.rng.random() < 0.3 else []))
        elif op == "note":
            self.call("--note", pid, "a note")
        elif op in {"merge", "close"}:
            n = self.rng.choice((1, 2))
            self.prs[n] = pr("MERGED", True) if op == "merge" else pr("CLOSED")
            write_cache(self.work, self.prs)
            write_cache(self.wf, self.prs)
            build_here(self.work)
        elif op == "workflow":
            git(self.wf, "pull", "-q", "--rebase")
            build_here(self.wf)
            with (self.wf / "threads/digest.md").open("a", encoding="utf-8") as handle:
                handle.write(f"\n<!-- workflow {self.rng.random()} -->\n")
            git(self.wf, "commit", "-qam", "Update review status from PR states")
            git(self.wf, "push", "-q")
        elif op == "sync":
            git(self.work, "fetch", "-q")
            with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                self.sy.sync(self.work, offline=True)
        else:
            self.clock += self.rng.choice((1, 3, 5))
            os.environ["THREADS_NOW"] = (datetime(2026, 12, 22, 10, tzinfo=timezone.utc) + timedelta(hours=self.clock)).strftime("%Y-%m-%dT%H:%M:%SZ")
        return (op, pid)

    def invariants(self, trail: list) -> None:
        w = self.work
        res = build_here(w)
        assert res.returncode == 0, (trail, res.stderr)
        first = generated(w)
        build_here(w)
        assert generated(w) == first, ("build is not repeatable", trail)
        p = pjson(w)
        d = data(w)
        approved_ids = {a["id"] for a in p["approved"]}
        open_ids = {i["id"] for i in p["items"]}
        done_ids = {a["id"] for a in d.get("approvals", []) if a.get("state") == "done"}
        merged = {n for n, v in self.prs.items() if v.get("merged")}
        for a in d.get("approvals", []):
            closed = a.get("state") == "done" or (a.get("pr") and int(a["pr"].split(":")[1]) in merged)
            assert closed or a["id"] in approved_ids, ("approved item neither closed nor listed", a["id"], trail)
            if not closed:
                stale = next(x for x in p["approved"] if x["id"] == a["id"])["stale"]
                problem = next(x for x in p["approved"] if x["id"] == a["id"])["problem"]
                if stale or problem:
                    assert a["id"] in {x["id"] for x in p["attention"]}, ("stale or problem item not under needs attention", a["id"], trail)
        assert not (open_ids & approved_ids) and not (open_ids & done_ids) and not (approved_ids & done_ids), trail
        checked = build_here(w, "--check")
        assert (checked.returncode == 1) == bool(p["attention"]), ("check disagrees with needs attention", trail, checked.stdout)

    def repeat_is_harmless(self, args: tuple[str, ...]) -> None:
        self.call(*args)
        mid = (git(self.work, "rev-parse", "HEAD"), generated(self.work))
        self.call(*args)
        assert (git(self.work, "rev-parse", "HEAD"), generated(self.work)) == mid, ("second run changed something", args)


def test_random_sequences_keep_the_invariants(ans, sy, tmp_path_factory, monkeypatch):
    for k, v in (("GIT_AUTHOR_NAME", "t"), ("GIT_COMMITTER_NAME", "t"), ("GIT_AUTHOR_EMAIL", "t@example.org"), ("GIT_COMMITTER_EMAIL", "t@example.org")):
        monkeypatch.setenv(k, v)
    monkeypatch.setenv("THREADS_NOW", T0)
    fast_build(ans, monkeypatch)
    base = tmp_path_factory.mktemp("seq")
    seed_work = base / "seed"
    (seed_work / "threads" / "t").mkdir(parents=True)
    (seed_work / "threads" / "t" / "thread.toml").write_text(THREAD, encoding="utf-8")
    write_cache(seed_work, {1: pr(), 2: pr()})
    (seed_work / ".gitignore").write_text("threads/.gh-cache.json\n", encoding="utf-8")
    git(seed_work, "init", "-q", "-b", "main")
    build(seed_work)
    git(seed_work, "add", "-A")
    git(seed_work, "commit", "-qm", "start")
    template = base / "template.git"
    subprocess.run(["git", "clone", "-q", "--bare", str(seed_work), str(template)], check=True, capture_output=True)
    totals: dict[str, int] = {}
    for n in range(200):
        monkeypatch.setenv("THREADS_NOW", T0)
        rng = random.Random(n)
        box = Sandbox(base / f"s{n}", template, ans, sy, rng) if (base / f"s{n}").mkdir() is None else None
        assert box is not None
        trail: list = []
        for _ in range(rng.randint(6, 12)):
            op = rng.choice(OPS)
            try:
                done = box.step(op)
            except Exception as exc:
                raise AssertionError((n, trail, op, git(box.work, "status", "--short"), str(exc)[:300])) from exc
            trail.append(done)
            box.invariants(trail)
            if op in {"start", "release", "acted", "note", "withdraw"}:
                args = {"start": ("--start", done[1], "agent-a"), "release": ("--release", done[1]), "acted": ("--acted", done[1], "did it"),
                        "note": ("--note", done[1], "a note"), "withdraw": ("--withdraw", done[1], "why")}[op]
                box.repeat_is_harmless(args)
        for key, count in box.ok.items():
            totals[key] = totals.get(key, 0) + count
        shutil.rmtree(base / f"s{n}", ignore_errors=True)
    # the sequences really reached every recovery path
    for key in ("answer", "--undo", "--withdraw", "--start", "--release", "--acted", "--note"):
        assert totals.get(key, 0) >= 15, (key, totals)


def test_undo_of_a_task_whose_pr_is_merged_is_refused_and_so_when_the_state_is_unknown(ans, world, capsys):
    work, _, _ = world
    run(ans, work, "T-1", "merge")
    write_cache(work, {1: pr("MERGED", True), 2: pr()})
    capsys.readouterr()
    assert run(ans, work, "--undo", "T-1") == 1
    assert "the PR is merged; it cannot be undone" in capsys.readouterr().err
    write_cache(work, {2: pr()})  # no data for PR 1: fail closed
    assert run(ans, work, "--undo", "T-1") == 1
    assert "is not known" in capsys.readouterr().err
    write_cache(work, {1: pr(), 2: pr()})
    assert run(ans, work, "--undo", "T-1") == 0


def test_a_pull_that_changes_the_builder_rebuilds_and_commits_the_pages(ans, sy, world):
    work, wf, _ = world
    # upstream changes a file under scripts/ (a stand-in for a new builder) without rebuilding the pages
    (wf / "scripts").mkdir(exist_ok=True)
    (wf / "scripts" / "note.txt").write_text("changed\n", encoding="utf-8")
    p = wf / "threads/t/thread.toml"
    p.write_text(p.read_text(encoding="utf-8").replace('question = "Q1?"', 'question = "Q1 reworded?"'), encoding="utf-8")
    git(wf, "add", "-A")
    git(wf, "commit", "-qm", "reword and script change")
    git(wf, "push", "-q")
    assert "Q1 reworded" not in pjson(work)["items"][0]["question"]
    report = sy.sync(work, offline=True)
    assert report.startswith("pulled") and "committed the rebuilt pages" in report
    assert any(i["question"] == "Q1 reworded?" for i in pjson(work)["items"])
    assert git(work, "log", "-1", "--format=%s") .strip() == "Rebuild thread pages after pull"
    assert git(work, "status", "--short").strip() == ""
    # nothing changed upstream: no new commit
    head = git(work, "rev-parse", "HEAD")
    assert sy.sync(work, offline=True) == "up to date" and git(work, "rev-parse", "HEAD") == head


# ---------------------------------------------------------------------------
# Every open pull request has a review task (the build check and --add-task)


def add_item(root: Path, text: str, slug: str = "t") -> None:
    p = root / "threads" / slug / "thread.toml"
    body = p.read_text(encoding="utf-8")
    p.write_text(body.replace("[[pending]]", text + "\n[[pending]]", 1), encoding="utf-8")


def flagged(root: Path) -> list[str]:
    return [x["text"] for x in pjson(root)["attention"] if "no review task" in x["text"]]


def test_an_open_pr_without_a_review_task_is_flagged_with_its_fix(ans, world, capsys):
    work, _, _ = world
    add_item(work, "[[items]]\npr = 3\n")
    write_cache(work, {1: pr(), 2: pr(), 3: pr()})
    result = build(work, "--check")
    assert result.returncode == 1 and "PR 3 of t has no review task" in result.stdout
    assert "answer.py --add-task pr:3" in result.stdout
    build(work)
    assert flagged(work) == ["PR 3 of t has no review task"]  # PRs 1 and 2 have T-1 and T-3 (by ref and by text)
    assert "PR 3 of t has no review task" in digest(work)
    capsys.readouterr()
    assert ans.main(["--root", str(work), "--offline", "--check"]) == 1
    assert "PR 3 of t has no review task" in capsys.readouterr().out
    write_cache(work, {1: pr(), 2: pr(), 3: pr() | {"isDraft": True}})
    build(work)
    assert flagged(work) == ["PR 3 of t has no review task"]  # a draft counts


def test_no_finding_with_a_task_an_approval_a_done_task_ignore_or_a_closed_unknown_pr(ans, world):
    work, _, _ = world
    add_item(work, "[[items]]\npr = 3\nignore = true\n\n[[items]]\npr = 4\n\n[[items]]\npr = 5\n\n[[items]]\npr = 6\n")
    write_cache(work, {1: pr(), 2: pr(), 3: pr(), 4: pr("MERGED", True), 5: pr("CLOSED")})  # 6: no data
    build(work)
    assert flagged(work) == []
    # answered (approved) and recorded done: still covered
    run(ans, work, "T-1", "merge")
    run(ans, work, "--acted", "T-1", "merged by hand", "--force")
    run(ans, work, "T-3", "merge")
    build(work)
    assert flagged(work) == []
    assert {a["id"]: a["state"] for a in data(work)["approvals"]} == {"T-1": "done", "T-3": "approved"}


def test_add_task_makes_a_unique_task_once_with_a_todo_brief_and_the_finding_goes(ans, world, capsys):
    work, _, _ = world
    other = work / "threads" / "u"
    other.mkdir()
    (other / "thread.toml").write_text(
        'title = "U"\ncomponents = ["voronoi"]\nupdated = 2026-12-01\n\n[[items]]\npr = 7\n\n[[timeline]]\ndate = 2026-12-01\ntext = "T-9 done (x): y"\n\n[cold]\ndone = ["x"]\nnext = ["y"]\nreproduce = ["z"]\nrisks = ["w"]\n',
        encoding="utf-8",
    )
    add_item(work, "[[items]]\npr = 3\n")
    write_cache(work, {1: pr(), 2: pr(), 3: pr() | {"title": "Add the thing"}, 7: pr("MERGED", True)})
    git(work, "add", "-A")
    git(work, "commit", "-qm", "more")
    capsys.readouterr()
    assert run(ans, work, "--add-task", "pr:3") == 0
    task = next(p for p in data(work)["pending"] if p.get("ref") == "pr:3")
    assert task["id"] == "T-10"  # T-3 here, T-9 in the other thread
    assert task["reply"] == "merge" and "Add the thing" in task["task"] and "TODO" in task["brief"]
    assert flagged(work) == []
    assert "T-10: the brief still has TODO placeholders" in build(work).stderr
    assert git(work, "log", "-1", "--format=%s").strip().startswith("task T-10")
    head = git(work, "rev-parse", "HEAD")
    capsys.readouterr()
    assert run(ans, work, "--add-task", "pr:3") == 1  # idempotent: a second call changes nothing
    assert "already has a task" in capsys.readouterr().err and git(work, "rev-parse", "HEAD") == head
    assert run(ans, work, "--add-task", "pr:99") == 1 and "not an item of any thread" in capsys.readouterr().err
    assert run(ans, work, "--add-task", "pr:7") == 1 and "is merged" in capsys.readouterr().err
    assert run(ans, work, "--add-task", "issue:3") == 1
    # the task can be answered like any other
    assert run(ans, work, "T-10", "merge") == 0 and flagged(work) == []
