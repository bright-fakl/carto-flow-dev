#!/usr/bin/env python3
"""Bring a checkout up to date with its upstream without losing local answers.

    python3 scripts/sync.py --root . [--offline] [--assistant]

Runs ``git pull --rebase --autostash``. Local answer commits contain generated files (the thread pages, ``digest.md``,
``pending.json``) and the update workflow pushes rebuilt copies of the same files, so the rebase can stop on them.
When it stops, the conflicted files are listed; if all of them are generated files (``GENERATED`` below), each step is
resolved with the upstream copy, ``git rebase --continue`` repeats (at most ``MAX_STEPS`` steps), and when the rebase
is finished the thread pages are rebuilt from the thread files with ``build_threads.py`` and committed
("Rebuild thread pages after rebasing local answers", only the generated paths). A conflict in any other file
(thread files, scripts) runs ``git rebase --abort`` and leaves everything as it was; git's text is printed.

After a successful pull that changed anything under ``scripts/`` or ``threads/``, the pages are rebuilt with
``build_threads.py`` (``--offline`` as given) and the generated paths are committed only if they changed
("Rebuild thread pages after pull"); this keeps ``pending.json`` in step with a builder that was updated by the pull.

If re-applying the autostash conflicts only in generated files (rebuilt pages that were not committed), the committed copies
are taken, the pages are rebuilt, and the stash (which still holds the old copies) is kept.

It never pushes, resets or discards: uncommitted files of other sessions are kept by ``--autostash``.
Exit 0: the checkout is current (or has no upstream); 1: it could not be brought up to date, with the reason printed.

Stdlib only.
"""

from __future__ import annotations

import argparse
import fnmatch
import os
import subprocess
import sys
from pathlib import Path

# Files that the builders write; a conflict in them is resolved by taking upstream's copy and rebuilding.
GENERATED = (
    "threads/pending.json",
    "threads/digest.md",
    "threads/index.html",
    "threads/*/index.html",
    "index.html",
    "README.md",
)
MAX_STEPS = 50
COMMIT_MESSAGE = "Rebuild thread pages after rebasing local answers"
PULL_MESSAGE = "Rebuild thread pages after pull"
CO_AUTHOR = "Co-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>"


def is_generated(path: str) -> bool:
    return any(fnmatch.fnmatch(path, pattern) for pattern in GENERATED)


def git(root: Path, *args: str, editor: bool = False) -> subprocess.CompletedProcess:
    env = {**os.environ, "GIT_EDITOR": "true"} if editor else None
    return subprocess.run(["git", *args], cwd=root, text=True, capture_output=True, check=False, env=env)


def text_of(ran: subprocess.CompletedProcess) -> str:
    return "\n".join(part.strip() for part in (ran.stdout, ran.stderr) if part.strip())


def rebase_in_progress(root: Path) -> bool:
    for name in ("rebase-merge", "rebase-apply"):
        path = git(root, "rev-parse", "--git-path", name).stdout.strip()
        if path and (root / path).exists():
            return True
    return False


def conflicted(root: Path) -> list[str]:
    return git(root, "diff", "--name-only", "--diff-filter=U").stdout.split()


class SyncError(Exception):
    pass


def resolve_generated(root: Path) -> int:
    """Finish a stopped rebase, taking upstream's copy of generated files; returns the number of steps resolved."""
    steps = 0
    while rebase_in_progress(root):
        if steps >= MAX_STEPS:
            raise SyncError(f"the rebase needed more than {MAX_STEPS} steps; aborted")
        files = conflicted(root)
        bad = [f for f in files if not is_generated(f)]
        if bad:
            raise SyncError("conflict in " + ", ".join(bad) + " (not a generated file): resolve it by hand")
        if files:
            # in a rebase "ours" is the branch being rebased onto, that is upstream
            taken = git(root, "checkout", "--ours", "--", *files)
            if taken.returncode != 0:
                raise SyncError("could not take upstream's copy: " + text_of(taken))
            git(root, "add", "--", *files)
        cont = git(root, "rebase", "--continue", editor=True)
        steps += 1
        if cont.returncode != 0 and not rebase_in_progress(root):
            # the rebase is done but git could not re-apply the autostash; the stash is kept
            raise SyncError("git rebase --continue failed: " + text_of(cont))
        if cont.returncode != 0 and rebase_in_progress(root) and not conflicted(root):
            # a commit that held only generated files is empty now
            if git(root, "diff", "--cached", "--quiet").returncode == 0:
                git(root, "rebase", "--skip", editor=True)
            else:
                raise SyncError("git rebase --continue failed: " + text_of(cont))
    return steps


def settle_autostash(root: Path) -> str:
    """When re-applying the autostash left conflicts: if they are all in generated files (uncommitted rebuilt pages), take
    the committed copies (the rebuild that follows regenerates them; the stash keeps the old ones). Else raise."""
    files = conflicted(root)
    if not files:
        return ""
    bad = [f for f in files if not is_generated(f)]
    if bad:
        raise SyncError("your uncommitted changes conflict with upstream in " + ", ".join(bad) + "; they are kept in `git stash list`")
    taken = git(root, "checkout", "HEAD", "--", *files)
    if taken.returncode != 0:
        raise SyncError("could not resolve the stashed generated files: " + text_of(taken))
    return "; uncommitted generated files conflicted and were rebuilt (the old copies are in `git stash list`)"


def rebuild(root: Path, offline: bool, assistant: bool, subject: str = COMMIT_MESSAGE) -> str:
    build = [sys.executable, str(Path(__file__).resolve().parent / "build_threads.py"), "--root", str(root)]
    if offline:
        build.append("--offline")
    ran = subprocess.run(build, cwd=root, text=True, capture_output=True, check=False)
    if ran.returncode != 0:
        raise SyncError("the rebuild failed:\n" + text_of(ran))
    names = git(root, "ls-files", "--modified", "--others", "--exclude-standard", "--", "threads").stdout.split()
    paths = [n for n in names if is_generated(n)]
    if not paths:
        return "pages are current"
    git(root, "add", "--", *paths)
    message = subject + (f"\n\n{CO_AUTHOR}" if assistant else "")
    committed = git(root, "commit", "-m", message, "--", *paths)
    if committed.returncode != 0:
        raise SyncError("git commit failed: " + text_of(committed))
    return f"committed the rebuilt pages ({len(paths)} files)"


def sync(root: Path, offline: bool = False, assistant: bool = False) -> str:
    """Returns a one-line report; raises SyncError."""
    if git(root, "rev-parse", "--verify", "-q", "@{u}").returncode != 0:
        return "no upstream branch: nothing to sync"
    before = git(root, "rev-parse", "HEAD").stdout.strip()
    pulled = git(root, "pull", "--rebase", "--autostash")
    if pulled.returncode == 0:
        note = settle_autostash(root)
        after = git(root, "rev-parse", "HEAD").stdout.strip()
        changed = bool(before and after != before and git(root, "diff", "--name-only", before, after, "--", "scripts", "threads").stdout.split())
        if note or changed:
            # the pulled builder or thread files may differ from what the committed pages were built with
            return ("pulled" if changed else "up to date") + note + "; " + rebuild(root, offline, assistant, PULL_MESSAGE)
        return "up to date"
    if not rebase_in_progress(root):
        raise SyncError("git pull --rebase failed: " + text_of(pulled))
    first = text_of(pulled)
    try:
        steps = resolve_generated(root)
    except SyncError:
        if rebase_in_progress(root):
            git(root, "rebase", "--abort")
        raise
    if rebase_in_progress(root):
        git(root, "rebase", "--abort")
        raise SyncError("the rebase did not finish; aborted:\n" + first)
    extra = settle_autostash(root)
    report = rebuild(root, offline, assistant) + extra
    return f"rebased local answers onto upstream (generated-file conflicts resolved in {steps} step{'s' if steps != 1 else ''}); {report}"


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--root", default=".", help="the carto-flow-dev checkout (default: current directory)")
    ap.add_argument("--offline", action="store_true", help="rebuild from threads/.gh-cache.json")
    ap.add_argument("--assistant", action="store_true", help="add the co-author line to the rebuild commit")
    args = ap.parse_args(argv)
    try:
        print(sync(Path(args.root).resolve(), args.offline, args.assistant))
    except SyncError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
