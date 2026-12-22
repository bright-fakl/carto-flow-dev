#!/usr/bin/env python3
"""Claims on open issues, and creating issues, for the workflow (the Issues tab of the Decisions pane).

    python3 scripts/issues.py --start 391 "name"        # claim an issue (state in-progress)
    python3 scripts/issues.py --release 391             # give the claim back
    python3 scripts/issues.py --done 391 "what"         # the work is done (the issue itself is closed on GitHub)
    python3 scripts/issues.py --track 391 --thread slug  # the issue becomes an item of a thread
    python3 scripts/issues.py --defer 391 [--days 30]    # hide the "untracked too long" finding until then
    python3 scripts/issues.py --close 391 --reason "not planned" [--yes]   # close on GitHub; without --yes only print the plan
    python3 scripts/issues.py new "Title" --body "text" [--body-file F] [--thread slug|new:slug] [--component c] [--label x] [--start]
    python3 scripts/issues.py new ... --yes             # really create it (without --yes: only print the draft)

Claims are stored in ``threads/issues.toml``, one ``[[claims]]`` block per issue (``issue``, ``state`` = in-progress | done,
``by``, ``since``, ``what``), for tracked and untracked issues alike. The build reads the file; the file is rewritten whole by
this script. The commands are idempotent (a second run changes nothing) and use the options of answer.py: ``--root``,
``--offline``, ``--no-commit``, ``--push``, ``--assistant``. A claim by someone else is refused unless ``--force``.

``new`` is a preview unless ``--yes`` is given: it prints the title, body, labels and thread and exits 0, creating nothing.
The agent shows that draft to the reviewer in chat and runs the same command with ``--yes`` only after the reviewer
confirmed. With ``--yes`` it creates the issue with ``gh issue create -R bright-fakl/carto-flow``, adds it as an item to
the thread (``--thread new:<slug>`` creates a thread file with a skeleton), and records the claim with ``--start``. It
refuses an empty title or body, a local path, an e-mail address, and the excluded issue (see ``EXCLUDED_ISSUES`` in
build_threads.py) or the study it belongs to. Stdlib only.
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
import tempfile
from datetime import timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import answer as ans  # noqa: E402
import build_threads as bt  # noqa: E402

REFUSE = [
    (re.compile(r"(/home/|/Users/|C:\\Users|/tmp/)", re.IGNORECASE), "a local path"),
    (re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+"), "an e-mail address"),
    (re.compile(r"(?i)\bissue\s*#?\s*92\b|(?<![\w/])#92\b|web[- ]tool"), "the excluded issue or its study"),
]
SLUG_RE = re.compile(r"^[a-z0-9][a-z0-9-]*$")


def _toml_str(value: str) -> str:
    return json.dumps(value, ensure_ascii=False)


def read_state(root: Path) -> dict:
    """The whole of threads/issues.toml: claims, deferred findings, closed issues."""
    raw = bt._issue_state(root)
    return {
        "claims": bt.load_claims(root),
        "deferred": bt.load_deferred(root),
        "closed": [c for c in raw.get("closed", []) if isinstance(c.get("issue"), int)],
    }


def state_text(state: dict) -> str:
    out = claims_text(state["claims"]).rstrip("\n").split("\n")
    for number in sorted(state["deferred"]):
        out += ["", "[[deferred]]", f"issue = {number}", f"until = {_toml_str(state['deferred'][number])}"]
    for c in state["closed"]:
        out += ["", "[[closed]]", f"issue = {c['issue']}", f"reason = {_toml_str(str(c.get('reason', '')))}", f"date = {_toml_str(str(c.get('date', '')))}"]
    return "\n".join(out) + "\n"


def claims_text(claims: dict[int, dict]) -> str:
    out = ["# Claims, deferred findings and closed issues; written by scripts/issues.py (do not edit by hand)"]
    for number in sorted(claims):
        c = claims[number]
        out += ["", "[[claims]]", f"issue = {number}", f"state = {_toml_str(c['state'])}", f"by = {_toml_str(c['by'])}", f"since = {_toml_str(c['since'])}"]
        if c.get("what"):
            out.append(f"what = {_toml_str(c['what'])}")
    return "\n".join(out) + "\n"


def check_text(*parts: str) -> None:
    for text in parts:
        for regex, what in REFUSE:
            if regex.search(text):
                raise ans.AnswerError(f"refused: the text contains {what}")


def known_issue(root: Path, number: int) -> None:
    """Refuse the excluded issue and, when the GitHub cache has data, a number that is neither open nor a thread item."""
    if number in bt.EXCLUDED_ISSUES:
        raise ans.AnswerError(f"issue {number} cannot be claimed here")
    cache = root / "threads" / bt.CACHE_NAME
    if not cache.exists():
        return
    data = json.loads(cache.read_text(encoding="utf-8")).get(bt.DEFAULT_REPO, {})
    if "open_issues" not in data:
        return
    in_threads = any(i.kind == "issue" and i.number == number and i.repo == bt.DEFAULT_REPO for t in bt.load_threads(root) for i in t.items)
    if number not in {n.get("number") for n in data["open_issues"]} and not in_threads:
        raise ans.AnswerError(f"issue {number} is not an open issue of {bt.DEFAULT_REPO} in the GitHub cache (run the build, or check the number)")


def claim_command(root: Path, args: argparse.Namespace) -> int:
    try:
        if not args.rest or not args.rest[0].lstrip("#").isdigit():
            raise ans.AnswerError(f"--{args.mode}: give the issue number")
        number = int(args.rest[0].lstrip("#"))
        text_arg = " ".join(args.rest[1:]).strip()
        state = read_state(root)
        claims = state["claims"]
        old = claims.get(number)
        stamp = ans.stamp_now()
        if args.mode == "start":
            who = text_arg or "agent"
            known_issue(root, number)
            check_text(who)
            if old and old["state"] != "done" and old["by"] != who and not args.force:
                raise ans.AnswerError(f"issue {number} is claimed by {old['by']} (state {old['state']}); use --force to take it over")
            if old and old["state"] == "in-progress" and old["by"] == who:
                print(f"issue {number}: already claimed by {who}; nothing changed")
                return 0
            claims[number] = {"state": "in-progress", "by": who, "since": stamp, "what": ""}
            msg = f"issue {number}: started by {who}"
        elif args.mode == "release":
            if old is None:
                print(f"issue {number}: no claim; nothing changed")
                return 0
            del claims[number]
            msg = f"issue {number}: claim released"
        else:
            what = text_arg
            if not what:
                raise ans.AnswerError("--done: say what was done")
            check_text(what)
            if old is None:
                raise ans.AnswerError(f"issue {number} has no claim; start it first")
            if old["state"] == "done" and old.get("what") == what:
                print(f"issue {number}: already recorded as done; nothing changed")
                return 0
            claims[number] = {**old, "state": "done", "since": stamp, "what": what}
            msg = f"issue {number}: done"
        path = root / "threads" / bt.CLAIMS_FILE
    except ans.AnswerError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    return ans.rebuild_and_commit(root, args, {path: state_text(state)}, msg)


def track_command(root: Path, args: argparse.Namespace) -> int:
    """--track N --thread slug: the issue becomes an item of the thread."""
    try:
        number = _number(args)
        known_issue(root, number)
        if not args.thread or args.thread.startswith("new:"):
            raise ans.AnswerError("--track needs --thread <slug> of an existing thread")
        path = find_thread(root, args.thread)
        for t in bt.load_threads(root):
            if any(i.kind == "issue" and i.number == number and i.repo == bt.DEFAULT_REPO for i in t.items):
                if t.slug == args.thread:
                    print(f"issue {number}: already an item of {t.slug}; nothing changed")
                    return 0
                raise ans.AnswerError(f"issue {number} is already an item of thread {t.slug}")
        text = add_item(path.read_text(encoding="utf-8"), number)
    except ans.AnswerError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    return ans.rebuild_and_commit(root, args, {path: text}, f"issue {number}: tracked in {args.thread}")


def defer_command(root: Path, args: argparse.Namespace) -> int:
    """--defer N [--days D]: hide the "untracked too long" finding until today + D days."""
    try:
        number = _number(args)
        known_issue(root, number)
        if args.days < 1 or args.days > 365:
            raise ans.AnswerError("--days must be between 1 and 365")
        until = (bt.clock().date() + timedelta(days=args.days)).isoformat()
        state = read_state(root)
        if state["deferred"].get(number) == until:
            print(f"issue {number}: already deferred until {until}; nothing changed")
            return 0
        state["deferred"][number] = until
        path = root / "threads" / bt.CLAIMS_FILE
    except ans.AnswerError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    return ans.rebuild_and_commit(root, args, {path: state_text(state)}, f"issue {number}: finding deferred until {until}")


def close_command(root: Path, args: argparse.Namespace) -> int:
    """--close N --reason R [--yes]: close the issue on GitHub (without --yes only print what would happen)."""
    try:
        number = _number(args)
        reason = args.reason.strip()
        if reason not in {"not planned", "completed"}:
            raise ans.AnswerError('--reason must be "not planned" or "completed"')
        known_issue(root, number)
        state = read_state(root)
        if any(c["issue"] == number for c in state["closed"]):
            print(f"issue {number}: already recorded as closed; nothing changed")
            return 0
        owner = next((t for t in bt.load_threads(root) if any(i.kind == "issue" and i.number == number and i.repo == bt.DEFAULT_REPO for i in t.items)), None)
        plan = f"gh issue close {number} -R {bt.DEFAULT_REPO} --reason \"{reason}\"" + (f"; timeline note in thread {owner.slug}" if owner else "")
        if not args.yes:
            print(f"Would run: {plan}\nNothing was changed. Run the same command with --yes to close the issue.")
            return 0
        today = args.date or bt.clock().date().isoformat()
    except ans.AnswerError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    try:
        done = subprocess.run(["gh", "issue", "close", str(number), "-R", bt.DEFAULT_REPO, "--reason", reason], capture_output=True, text=True, check=False, timeout=120)  # noqa: S603, S607
    except (OSError, subprocess.SubprocessError) as exc:
        print(f"error: gh could not run ({exc.__class__.__name__}); nothing was changed", file=sys.stderr)
        return 1
    if done.returncode != 0:
        print("error: gh issue close failed; nothing was changed:\n" + done.stderr.strip(), file=sys.stderr)
        return 1
    print(f"closed issue #{number} ({reason})")
    state["claims"].pop(number, None)
    state["deferred"].pop(number, None)
    state["closed"].append({"issue": number, "reason": reason, "date": today})
    texts = {root / "threads" / bt.CLAIMS_FILE: state_text(state)}
    if owner is not None:
        path = root / "threads" / owner.slug / "thread.toml"
        text = path.read_text(encoding="utf-8").rstrip("\n")
        texts[path] = text + f'\n\n[[timeline]]\ndate = {today}\ntext = {_toml_str(f"Issue {number} closed ({reason}).")}\nlink = "issue:{number}"\n'
    rc = ans.rebuild_and_commit(root, args, texts, f"issue {number}: closed ({reason})")
    if rc:
        print(f"the issue #{number} is closed on GitHub; record it by hand", file=sys.stderr)
    return rc


def _number(args: argparse.Namespace) -> int:
    if not args.rest or not args.rest[0].lstrip("#").isdigit():
        raise ans.AnswerError(f"--{args.mode}: give the issue number")
    return int(args.rest[0].lstrip("#"))


def find_thread(root: Path, slug: str) -> Path:
    path = root / "threads" / slug / "thread.toml"
    if not path.exists():
        raise ans.AnswerError(f"thread {slug!r} does not exist (use --thread new:{slug} to create it)")
    return path


def skeleton(slug: str, title: str, component: str, number: int, today: str) -> str:
    return (
        f"title = {_toml_str(title)}\nsummary = {_toml_str('TODO: one sentence.')}\ncomponents = [{_toml_str(component)}]\n"
        f'type = "feature"\nrelease = "unassigned"\nupdated = {today}\n\n[[items]]\nissue = {number}\n\n'
        '[cold]\ndone = ["Issue opened."]\nnext = ["TODO: first step."]\nreproduce = ["TODO"]\nrisks = ["TODO"]\n'
    )


def add_item(text: str, number: int) -> str:
    lines = text.split("\n")
    items = [(s, e) for h, s, e in ans.blocks(lines) if h == "[[items]]"]
    new = ["[[items]]", f"issue = {number}"]
    if items:
        ans._insert_after(lines, items[-1][1], new)
    else:
        first = min((s for _, s, _ in ans.blocks(lines)), default=len(lines))
        lines[first:first] = [*new, ""]
    return "\n".join(lines)


def new_command(root: Path, args: argparse.Namespace) -> int:
    path = None
    try:
        title = (args.title or (args.rest[0] if args.rest else "")).strip()
        body = args.body or ""
        if args.body_file:
            body = Path(args.body_file).read_text(encoding="utf-8")
        body = body.strip()
        if not title:
            raise ans.AnswerError("refused: the title is empty")
        if not body:
            raise ans.AnswerError("refused: the body is empty")
        check_text(title, body, *args.label, args.thread or "", args.component or "")
        comp = args.component or ""
        if comp and comp not in bt.COMPONENTS:
            raise ans.AnswerError(f"unknown component {comp!r}; one of {', '.join(bt.COMPONENTS)}")
        target = args.thread or ""
        new_slug = ""
        if target.startswith("new:"):
            new_slug = target[4:]
            if not SLUG_RE.match(new_slug) or new_slug in bt.RESERVED:
                raise ans.AnswerError(f"{new_slug!r} is not a usable thread slug")
            if (root / "threads" / new_slug).exists():
                raise ans.AnswerError(f"thread {new_slug!r} exists already; use --thread {new_slug}")
            if not comp:
                raise ans.AnswerError("--thread new:<slug> needs --component")
        elif target:
            path = find_thread(root, target)
        draft = [
            f"Title: {title}",
            f"Repository: {bt.DEFAULT_REPO}",
            f"Labels: {', '.join(args.label) or '(none)'}",
            f"Component: {comp or '(none)'}",
            f"Thread: {('new thread ' + new_slug) if new_slug else (target or '(none: the issue stays untracked)')}",
            f"Claim: {'started by ' + args.who if args.start else '(none)'}",
            "Body:",
            body,
        ]
        if not args.yes:
            print("\n".join(draft))
            print("\nNothing was created. Show this draft to the reviewer; after they confirm, run the same command with --yes.")
            return 0
        today = args.date or bt.clock().date().isoformat()
    except (ans.AnswerError, OSError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    with tempfile.NamedTemporaryFile("w", suffix=".md", delete=False, encoding="utf-8") as handle:
        handle.write(body + "\n")
        body_path = handle.name
    cmd = ["gh", "issue", "create", "-R", bt.DEFAULT_REPO, "--title", title, "--body-file", body_path]
    for label in args.label:
        cmd += ["--label", label]
    try:
        created = subprocess.run(cmd, capture_output=True, text=True, check=False, timeout=120)  # noqa: S603
    except (OSError, subprocess.SubprocessError) as exc:
        print(f"error: gh could not run ({exc.__class__.__name__}); nothing was created", file=sys.stderr)
        return 1
    finally:
        Path(body_path).unlink(missing_ok=True)
    m = re.search(r"/issues/(\d+)", created.stdout)
    if created.returncode != 0 or not m:
        print("error: gh issue create failed; nothing was created:\n" + created.stderr.strip(), file=sys.stderr)
        return 1
    number = int(m.group(1))
    print(f"created issue #{number}: {created.stdout.strip().splitlines()[-1]}")
    texts: dict[Path, str] = {}
    try:
        if new_slug:
            path = root / "threads" / new_slug / "thread.toml"
            path.parent.mkdir(parents=True, exist_ok=True)
            texts[path] = skeleton(new_slug, title, comp, number, today)
        elif path is not None:
            texts[path] = add_item(path.read_text(encoding="utf-8"), number)
        if args.start:
            state = read_state(root)
            state["claims"][number] = {"state": "in-progress", "by": args.who, "since": ans.stamp_now(), "what": ""}
            texts[root / "threads" / bt.CLAIMS_FILE] = state_text(state)
    except (ans.AnswerError, OSError) as exc:
        print(f"error: the issue exists but the thread file was not changed ({exc}); add `issue = {number}` by hand", file=sys.stderr)
        return 1
    if not texts:
        return 0
    rc = ans.rebuild_and_commit(root, args, texts, f"issue {number}: opened", title)
    if rc:
        print(f"the issue #{number} exists; record it by hand: add `issue = {number}` to a thread", file=sys.stderr)
    return rc


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--root", default=".")
    ap.add_argument("--date", default="")
    ap.add_argument("--assistant", action="store_true")
    ap.add_argument("--push", action="store_true")
    ap.add_argument("--no-commit", action="store_true")
    ap.add_argument("--offline", action="store_true")
    ap.add_argument("--force", action="store_true", help="--start: take over a claim of someone else")
    ap.add_argument("--days", type=int, default=30, help="--defer: for how many days (default 30)")
    ap.add_argument("--reason", default="", help='--close: "not planned" or "completed"')
    for mode in ("start", "release", "done", "track", "defer", "close"):
        ap.add_argument(f"--{mode}", dest="mode", action="store_const", const=mode)
    ap.add_argument("--title", default="", help="new: the title (instead of the positional argument)")
    ap.add_argument("--body", default="")
    ap.add_argument("--body-file", default="")
    ap.add_argument("--thread", default="")
    ap.add_argument("--component", default="")
    ap.add_argument("--label", action="append", default=[])
    ap.add_argument("--who", default="reviewer", help="new --start: who claims the issue")
    ap.add_argument("--yes", action="store_true", help="new: create the issue (else only print the draft)")
    ap.add_argument("rest", nargs="*", help='new "title" | the issue number and text of --start/--release/--done')
    args = ap.parse_args(argv)
    root = Path(args.root).resolve()
    if args.rest and args.rest[0] == "new" and args.mode in (None, "start"):
        args.start = args.mode == "start"  # in `new`, --start claims the new issue
        args.rest = args.rest[1:]
        return new_command(root, args)
    if args.mode == "track":
        return track_command(root, args)
    if args.mode == "defer":
        return defer_command(root, args)
    if args.mode == "close":
        return close_command(root, args)
    if args.mode:
        return claim_command(root, args)
    ap.error('use --start N "who", --release N, --done N "what", or new "title"')
    return 2


if __name__ == "__main__":
    sys.exit(main())
