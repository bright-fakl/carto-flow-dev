"""Tests for scripts/answer.py: recording answers in thread files."""

from __future__ import annotations

import importlib.util
import json
import os
import subprocess
import sys
import tomllib
from pathlib import Path

import pytest

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"

THREAD = """# a comment that must survive
title = "T"
components = ["voronoi"]
updated = 2026-12-01

[[items]]
pr = 1

[[decisions]]
date = 2026-12-01
id = "D-3"
status = "decided"
by = "reviewer"
text = "Old."
reason = "r"

[[decisions]]
date = 2026-12-01
id = "D-2"
status = "recommended"
text = "Rec."
reason = "r"

[[pending]]
id = "D-1"
short = "Yes."
question = "Q?"
recommendation = "Yes, because."
on_yes = "Do A."
on_no = "Do B."
brief = '''
Repo X.
[[not a header]]
On yes do A.
'''
ref = "pr:1"
asked = 2026-12-01

[[pending]]
id = "T-1"
task = "Review it."
expect = "Review, then say 'T-1 merge'."
reply = "merge"
brief = "Review PR 1."
ref = "pr:1"
asked = 2026-12-01

[cold]
done = ["x"]
next = ["y"]
reproduce = ["z"]
risks = ["w"]
"""


@pytest.fixture(scope="module")
def ans():
    spec = importlib.util.spec_from_file_location("answer", SCRIPTS / "answer.py")
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


@pytest.fixture()
def repo(tmp_path, monkeypatch):
    for k in ("GIT_AUTHOR_NAME", "GIT_COMMITTER_NAME"):
        monkeypatch.setenv(k, "t")
    for k in ("GIT_AUTHOR_EMAIL", "GIT_COMMITTER_EMAIL"):
        monkeypatch.setenv(k, "t@example.org")
    (tmp_path / "threads" / "t").mkdir(parents=True)
    (tmp_path / "threads" / "t" / "thread.toml").write_text(THREAD, encoding="utf-8")
    (tmp_path / "other.txt").write_text("untouched\n", encoding="utf-8")
    cache = {"bright-fakl/carto-flow": {"items": {"1": {"title": "x", "state": "OPEN", "merged": False, "createdAt": "2026-12-01T00:00:00Z"}}, "open_prs": []}}
    (tmp_path / "threads" / ".gh-cache.json").write_text(json.dumps(cache), encoding="utf-8")
    (tmp_path / ".gitignore").write_text("threads/.gh-cache.json\n", encoding="utf-8")
    run = lambda *a: subprocess.run(["git", *a], cwd=tmp_path, check=True, capture_output=True, text=True)  # noqa: E731
    run("init", "-q")
    run("add", "-A")
    run("commit", "-qm", "init")
    # build once so that the generated pages are committed
    subprocess.run([sys.executable, str(SCRIPTS / "build_threads.py"), "--root", str(tmp_path), "--offline"], check=True, capture_output=True)
    run("add", "-A")
    run("commit", "-qm", "pages")
    return tmp_path, run


def last_files(run):
    return set(run("show", "--name-only", "--format=", "HEAD").stdout.split())


def test_question_moves_to_decisions_with_record_and_commit(ans, repo):
    root, run = repo
    (root / "other.txt").write_text("edited, not staged by the tool\n", encoding="utf-8")
    assert ans.main(["--root", str(root), "--offline", "--date", "2026-12-22", "D-1", "no,", "use", "0.5"]) == 0
    text = (root / "threads" / "t" / "thread.toml").read_text(encoding="utf-8")
    assert text.startswith("# a comment that must survive")
    data = tomllib.loads(text)
    assert [p["id"] for p in data["pending"]] == ["T-1"]
    d = next(x for x in data["decisions"] if x["id"] == "D-1")
    assert d["status"] == "decided" and d["by"] == "reviewer" and d["date"].isoformat() == "2026-12-22"
    assert d["reason"] == "use 0.5" and d["text"] == "Do B."
    assert d["question"] == "Q?" and d["recommendation"] == "Yes, because."
    assert "[[not a header]]" in d["brief"] and "Repo X." in d["brief"]
    assert run("log", "-1", "--format=%s").stdout.strip() == "decision D-1: no"
    files = last_files(run)
    assert "threads/t/thread.toml" in files and "threads/index.html" in files and "threads/digest.md" in files
    assert "threads/pending.json" in files
    assert "other.txt" not in files
    assert run("status", "--short").stdout.split() == ["M", "other.txt"]
    assert "Co-Authored-By" not in run("log", "-1", "--format=%B").stdout


def test_assistant_flag_adds_the_co_author_line_and_by_is_changeable(ans, repo):
    root, run = repo
    assert ans.main(["--root", str(root), "--offline", "--by", "someone", "--assistant", "D-1", "yes"]) == 0
    assert "Co-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>" in run("log", "-1", "--format=%B").stdout
    d = next(x for x in tomllib.loads((root / "threads/t/thread.toml").read_text())["decisions"] if x["id"] == "D-1")
    assert d["by"] == "someone" and d["reason"] == "no comment given" and d["text"] == "Do A."


def test_task_becomes_an_approval_not_a_decision_and_waits_for_its_action(ans, repo):
    root, run = repo
    assert ans.main(["--root", str(root), "--offline", "T-1", "merge"]) == 0
    data = tomllib.loads((root / "threads/t/thread.toml").read_text())
    assert [p["id"] for p in data["pending"]] == ["D-1"]
    assert all(d.get("id") != "T-1" for d in data["decisions"])
    a = data["approvals"][0]
    assert (a["id"], a["verdict"], a["state"], a["pr"]) == ("T-1", "merge", "approved", "pr:1")
    assert "timeline" not in data
    assert data["cold"]["done"] == ["x"]


def test_several_ids_and_a_recommended_decision(ans, repo):
    root, run = repo
    assert ans.main(["--root", str(root), "--offline", "D-1 yes", "T-1 merge", "D-2", "no,", "too", "risky"]) == 0
    data = tomllib.loads((root / "threads/t/thread.toml").read_text())
    assert "pending" not in data
    rec = next(x for x in data["decisions"] if x["id"] == "D-2")
    assert rec["status"] == "rejected" and rec["answer"] == "too risky"
    assert run("log", "-1", "--format=%s").stdout.strip() == "decisions D-1: yes, T-1: merge, D-2: no"
    assert len(run("log", "--oneline").stdout.splitlines()) == 3


def test_unknown_and_already_answered_ids_change_nothing(ans, repo, capsys):
    root, run = repo
    before = (root / "threads/t/thread.toml").read_text()
    assert ans.main(["--root", str(root), "--offline", "D-9", "yes"]) == 1
    assert "no such id" in capsys.readouterr().err
    assert ans.main(["--root", str(root), "--offline", "D-3", "yes"]) == 1
    assert "already answered" in capsys.readouterr().err
    assert ans.main(["--root", str(root), "--offline", "D-1", "maybe"]) == 1
    assert "yes or no" in capsys.readouterr().err
    assert ans.main(["--root", str(root), "--offline", "D-1", "yes", "D-9", "yes"]) == 1
    assert (root / "threads/t/thread.toml").read_text() == before
    assert run("status", "--short").stdout.strip() == ""
    assert len(run("log", "--oneline").stdout.splitlines()) == 2


def test_failed_build_restores_the_file(ans, repo, monkeypatch):
    root, run = repo
    before = (root / "threads/t/thread.toml").read_text()
    monkeypatch.setattr(ans, "run", lambda cmd, cwd, check=True: subprocess.CompletedProcess(cmd, 1, "", "boom"))
    assert ans.main(["--root", str(root), "--offline", "D-1", "yes"]) == 1
    assert (root / "threads/t/thread.toml").read_text() == before


def test_no_commit_and_parse_forms(ans, repo):
    root, run = repo
    assert ans.parse_answers(["D-3 no, use 0.5"]) == [("D-3", "no", "use 0.5")]
    assert ans.parse_answers(["T-2", "merge"]) == [("T-2", "merge", "")]
    assert ans.parse_answers(["D-1", "yes", "ok", "T-2"]) == [("D-1", "yes", "ok"), ("T-2", "", "")]
    with pytest.raises(ans.AnswerError):
        ans.parse_answers(["yes"])
    assert ans.main(["--root", str(root), "--offline", "--no-commit", "D-1", "yes"]) == 0
    assert len(run("log", "--oneline").stdout.splitlines()) == 2
    assert "M" in run("status", "--short").stdout


EXTRA = """
[[pending]]
id = "D-4"
question = "Q4?"
on_yes = "Do 4."
brief = "b4"
asked = 2026-12-01

[[pending]]
id = "D-5"
question = "Q5?"
on_yes = "Do 5."
brief = "b5"
asked = 2026-12-01
"""


def undo_repo(repo):
    root, run = repo
    path = root / "threads/t/thread.toml"
    text = path.read_text(encoding="utf-8")
    head, cold = text.split("\n[cold]\n")
    path.write_text(head + EXTRA + "\n[cold]\n" + cold, encoding="utf-8")
    run("add", "-A")
    run("commit", "-qm", "more items")
    return root, run, path


def pending_block(text, pid):
    lines = text.split("\n")
    for head, a, b in sys.modules["answer"].blocks(lines):
        if head == "[[pending]]" and f'id = "{pid}"' in lines[a:b]:
            return "\n".join(lines[a:b])
    return None


def test_undo_restores_one_block_and_keeps_later_answers(ans, repo):
    root, run, path = undo_repo(repo)
    original = path.read_text(encoding="utf-8")
    d1_before = pending_block(original, "D-1")
    assert ans.main(["--root", str(root), "--offline", "D-1", "yes"]) == 0
    assert ans.main(["--root", str(root), "--offline", "D-4", "no,", "later"]) == 0
    assert ans.main(["--root", str(root), "--offline", "D-5", "yes"]) == 0
    assert ans.main(["--root", str(root), "--offline", "--undo", "D-1"]) == 0
    text = path.read_text(encoding="utf-8")
    assert pending_block(text, "D-1") == d1_before  # byte for byte
    data = tomllib.loads(text)
    assert [p["id"] for p in data["pending"]][0] == "D-1"
    answered = {d["id"]: d for d in data["decisions"] if d.get("id")}
    assert "D-1" not in answered and answered["D-4"]["reason"] == "later" and answered["D-5"]["status"] == "decided"
    assert run("log", "-1", "--format=%s").stdout.strip() == "undo decision D-1"
    files = last_files(run)
    assert "threads/t/thread.toml" in files and "other.txt" not in files
    pend = json.loads((root / "threads/pending.json").read_text())
    assert "D-1" in {i["id"] for i in pend["items"]}


def test_undo_of_the_only_answer_restores_the_file(ans, repo):
    root, run, path = undo_repo(repo)
    before = path.read_text(encoding="utf-8")
    assert ans.main(["--root", str(root), "--offline", "D-1", "yes"]) == 0
    assert ans.main(["--root", str(root), "--offline", "--undo", "D-1"]) == 0
    assert path.read_text(encoding="utf-8") == before


def test_undo_a_task(ans, repo):
    root, run, path = undo_repo(repo)
    t1 = pending_block(path.read_text(encoding="utf-8"), "T-1")
    assert ans.main(["--root", str(root), "--offline", "T-1", "merge"]) == 0
    assert ans.main(["--root", str(root), "--offline", "--undo", "T-1"]) == 0
    text = path.read_text(encoding="utf-8")
    assert pending_block(text, "T-1") == t1
    assert "timeline" not in tomllib.loads(text)


def test_undo_two_ids_in_one_commit(ans, repo):
    root, run, path = undo_repo(repo)
    assert ans.main(["--root", str(root), "--offline", "D-1 yes"]) == 0
    assert ans.main(["--root", str(root), "--offline", "T-1 merge"]) == 0
    assert ans.main(["--root", str(root), "--offline", "--undo", "D-1", "T-1"]) == 0
    assert run("log", "-1", "--format=%s").stdout.strip() == "undo decisions D-1, T-1"


def test_undo_is_refused_when_pushed_and_allowed_when_only_later_commits_are_unpushed(ans, repo, tmp_path_factory, capsys):
    root, run, path = undo_repo(repo)
    remote = tmp_path_factory.mktemp("remote")
    subprocess.run(["git", "init", "-q", "--bare", str(remote)], check=True)
    run("remote", "add", "origin", str(remote))
    assert ans.main(["--root", str(root), "--offline", "D-1", "yes"]) == 0
    run("push", "-q", "-u", "origin", "HEAD")
    assert ans.main(["--root", str(root), "--offline", "D-4", "yes"]) == 0
    capsys.readouterr()
    before = path.read_text(encoding="utf-8")
    assert ans.main(["--root", str(root), "--offline", "--undo", "D-1"]) == 1
    err = capsys.readouterr().err
    assert "is pushed" in err and "new question" in err
    assert path.read_text(encoding="utf-8") == before
    assert ans.main(["--root", str(root), "--offline", "--undo", "D-4"]) == 0
    assert tomllib.loads(path.read_text())["pending"][-1]["id"] in {"D-4", "D-5"}


def test_undo_is_refused_when_the_block_was_edited_not_answered_or_not_in_history(ans, repo, capsys):
    root, run, path = undo_repo(repo)
    assert ans.main(["--root", str(root), "--offline", "D-1", "yes"]) == 0
    path.write_text(path.read_text(encoding="utf-8").replace('reason = "no comment given"', 'reason = "changed by hand"'), encoding="utf-8")
    capsys.readouterr()
    assert ans.main(["--root", str(root), "--offline", "--undo", "D-1"]) == 1
    assert "edited after" in capsys.readouterr().err
    assert ans.main(["--root", str(root), "--offline", "--undo", "D-4"]) == 1
    assert "not answered" in capsys.readouterr().err
    assert ans.main(["--root", str(root), "--offline", "--undo", "D-3"]) == 1  # decided by hand before the history
    assert "not in the history" in capsys.readouterr().err
    assert ans.main(["--root", str(root), "--offline", "--undo", "X"]) == 1
    assert run("log", "-1", "--format=%s").stdout.strip() == "decision D-1: yes"
