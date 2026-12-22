"""Tests for scripts/sync.py against real git repositories (a bare remote, a local checkout and a 'workflow' clone)."""

from __future__ import annotations

import importlib.util
import json
import subprocess
import sys
import tomllib
from pathlib import Path

import pytest

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"

THREAD = """title = "T"
components = ["voronoi"]
updated = 2026-12-01

[[items]]
pr = 1

[[pending]]
id = "D-1"
question = "Q?"
on_yes = "Do A."
on_no = "Do B."
brief = "Repo X."
ref = "pr:1"
asked = 2026-12-01

[[pending]]
id = "D-2"
question = "Q2?"
on_yes = "Do 2."
brief = "Repo X."
asked = 2026-12-01

[cold]
done = ["x"]
next = ["y"]
reproduce = ["z"]
risks = ["w"]
"""
CACHE = {"bright-fakl/carto-flow": {"items": {"1": {"title": "x", "state": "OPEN", "merged": False, "createdAt": "2026-12-01T00:00:00Z"}}, "open_prs": []}}


def load(name: str):
    spec = importlib.util.spec_from_file_location(name, SCRIPTS / f"{name}.py")
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


@pytest.fixture(scope="module")
def sy():
    return load("sync")


@pytest.fixture(scope="module")
def ans():
    return load("answer")


def git(cwd: Path, *args: str) -> str:
    return subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True, text=True).stdout


def build(root: Path) -> None:
    subprocess.run([sys.executable, str(SCRIPTS / "build_threads.py"), "--root", str(root), "--offline"], check=True, capture_output=True)


@pytest.fixture()
def world(tmp_path, monkeypatch):
    """(work checkout, workflow clone, remote): the checkout tracks the remote; all three start at one commit."""
    for k in ("GIT_AUTHOR_NAME", "GIT_COMMITTER_NAME"):
        monkeypatch.setenv(k, "t")
    for k in ("GIT_AUTHOR_EMAIL", "GIT_COMMITTER_EMAIL"):
        monkeypatch.setenv(k, "t@example.org")
    remote = tmp_path / "remote.git"
    subprocess.run(["git", "init", "-q", "--bare", "-b", "main", str(remote)], check=True)
    work = tmp_path / "work"
    (work / "threads" / "t").mkdir(parents=True)
    (work / "threads" / "t" / "thread.toml").write_text(THREAD, encoding="utf-8")
    (work / "threads" / ".gh-cache.json").write_text(json.dumps(CACHE), encoding="utf-8")
    (work / ".gitignore").write_text("threads/.gh-cache.json\n", encoding="utf-8")
    (work / "other.txt").write_text("other\n", encoding="utf-8")
    git(work, "init", "-q", "-b", "main")
    build(work)
    git(work, "add", "-A")
    git(work, "commit", "-qm", "start")
    git(work, "remote", "add", "origin", str(remote))
    git(work, "push", "-q", "-u", "origin", "main")
    wf = tmp_path / "wf"
    subprocess.run(["git", "clone", "-q", str(remote), str(wf)], check=True)
    (wf / "threads" / ".gh-cache.json").write_text(json.dumps(CACHE), encoding="utf-8")
    return work, wf, remote


def workflow_push(wf: Path) -> str:
    """What the update workflow does: rebuilt copies of the generated files, pushed."""
    for name in ("threads/index.html", "threads/digest.md", "threads/t/index.html"):
        with (wf / name).open("a", encoding="utf-8") as handle:
            handle.write("\n<!-- workflow -->\n")
    git(wf, "commit", "-qam", "Update review status from PR states")
    git(wf, "push", "-q")
    return git(wf, "rev-parse", "HEAD").strip()


def test_generated_conflicts_are_resolved_pages_rebuilt_and_remote_untouched(sy, ans, world):
    work, wf, remote = world
    assert ans.main(["--root", str(work), "--offline", "D-1", "yes"]) == 0
    assert ans.main(["--root", str(work), "--offline", "D-2", "no,", "why"]) == 0
    pushed = workflow_push(wf)
    (work / "other.txt").write_text("someone else's edit\n", encoding="utf-8")  # uncommitted, kept by the autostash
    git(work, "fetch", "-q")

    report = sy.sync(work, offline=True)

    assert "generated-file conflicts resolved" in report and "committed the rebuilt pages" in report
    data = tomllib.loads((work / "threads/t/thread.toml").read_text(encoding="utf-8"))
    assert [d["id"] for d in data["decisions"]] == ["D-1", "D-2"] and "pending" not in data
    assert "<!-- workflow -->" not in (work / "threads/index.html").read_text(encoding="utf-8")
    assert "D-1" not in {i["id"] for i in json.loads((work / "threads/pending.json").read_text())["items"]}
    log = git(work, "log", "--format=%s", "origin/main..HEAD").splitlines()
    assert log[0] == "Rebuild thread pages after rebasing local answers"
    assert "decision D-1: yes" in log and "decision D-2: no" in log
    assert git(work, "merge-base", "--is-ancestor", pushed, "HEAD") == ""  # upstream's commit is in the history
    assert git(remote, "rev-parse", "main").strip() == pushed  # sync never pushes
    assert (work / "other.txt").read_text(encoding="utf-8") == "someone else's edit\n"
    assert git(work, "status", "--short").split() == ["M", "other.txt"]
    assert not sy.rebase_in_progress(work)
    # the next sync has nothing to do
    assert sy.sync(work, offline=True) == "up to date"


def test_the_rebuild_commit_carries_the_co_author_line_on_request(sy, ans, world):
    work, wf, _ = world
    assert ans.main(["--root", str(work), "--offline", "D-1", "yes"]) == 0
    workflow_push(wf)
    sy.sync(work, offline=True, assistant=True)
    assert "Co-Authored-By: Claude Sonnet 5.5" in git(work, "log", "-1", "--format=%B")


def test_a_conflict_in_a_thread_file_aborts_and_leaves_everything_as_before(sy, ans, world):
    work, wf, remote = world
    assert ans.main(["--root", str(work), "--offline", "D-1", "yes"]) == 0
    # upstream edits the block that the local answer moved
    path = wf / "threads/t/thread.toml"
    path.write_text(path.read_text(encoding="utf-8").replace('question = "Q?"', 'question = "Q changed upstream?"'), encoding="utf-8")
    git(wf, "commit", "-qam", "edit the question")
    git(wf, "push", "-q")
    head = git(work, "rev-parse", "HEAD").strip()
    text = (work / "threads/t/thread.toml").read_text(encoding="utf-8")
    (work / "other.txt").write_text("dirty\n", encoding="utf-8")

    with pytest.raises(sy.SyncError) as err:
        sy.sync(work, offline=True)

    assert "threads/t/thread.toml" in str(err.value) and "not a generated file" in str(err.value)
    assert git(work, "rev-parse", "HEAD").strip() == head
    assert (work / "threads/t/thread.toml").read_text(encoding="utf-8") == text
    assert not sy.rebase_in_progress(work)
    assert (work / "other.txt").read_text(encoding="utf-8") == "dirty\n"
    assert git(work, "status", "--short").split() == ["M", "other.txt"]


def test_nothing_to_pull_and_no_upstream(sy, world, tmp_path):
    work, _, _ = world
    assert sy.sync(work, offline=True) == "up to date"
    lone = tmp_path / "lone"
    lone.mkdir()
    git(lone, "init", "-q")
    assert "no upstream" in sy.sync(lone)


def test_a_clean_pull_without_conflicts_does_not_rebuild(sy, world):
    work, wf, _ = world
    (wf / "other.txt").write_text("changed upstream\n", encoding="utf-8")
    git(wf, "commit", "-qam", "other")
    git(wf, "push", "-q")
    assert sy.sync(work, offline=True) == "up to date"
    assert (work / "other.txt").read_text(encoding="utf-8") == "changed upstream\n"


def test_main_prints_the_report_and_the_error(sy, ans, world, capsys):
    work, wf, _ = world
    assert sy.main(["--root", str(work), "--offline"]) == 0
    assert capsys.readouterr().out.strip() == "up to date"
    assert ans.main(["--root", str(work), "--offline", "D-1", "yes"]) == 0
    path = wf / "threads/t/thread.toml"
    path.write_text(path.read_text(encoding="utf-8").replace('question = "Q?"', 'question = "Q2 changed?"'), encoding="utf-8")
    git(wf, "commit", "-qam", "edit")
    git(wf, "push", "-q")
    capsys.readouterr()
    assert sy.main(["--root", str(work), "--offline"]) == 1
    assert capsys.readouterr().err.startswith("error: conflict in threads/t/thread.toml")


def test_generated_patterns(sy):
    for name in ("threads/pending.json", "threads/digest.md", "threads/index.html", "threads/t/index.html", "index.html", "README.md"):
        assert sy.is_generated(name)
    for name in ("threads/t/thread.toml", "scripts/sync.py", "threads/README.md", "mods/decisions-pane/README.md"):
        assert not sy.is_generated(name)
