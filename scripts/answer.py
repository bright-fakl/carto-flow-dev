#!/usr/bin/env python3
"""Record answers to open items of the thread files with one command.

    python3 scripts/answer.py D-3 yes "comment"          # a question
    python3 scripts/answer.py D-3 no, use 0.5            # no, with a comment
    python3 scripts/answer.py T-2 merge                  # a task is done
    python3 scripts/answer.py D-1 yes T-1 merge          # several ids in one call
    python3 scripts/answer.py D-5 yes                    # confirm a recommendation
    python3 scripts/answer.py --undo D-1 T-2             # take back answers that are not pushed yet

    python3 scripts/answer.py --acted D-3 "what was done"   # the approved action is done
    python3 scripts/answer.py --start D-3 "agent name"      # claim an approved item (in progress)
    python3 scripts/answer.py --release D-3                 # give a claim back
    python3 scripts/answer.py --note D-3 "merge failed: ..."  # a note on the card of an approved item
    python3 scripts/answer.py --withdraw D-3 "reason"       # reopen the question under the same id (not acted yet)
    python3 scripts/answer.py --check                       # list every out-of-sync state; exit 1 if any
    python3 scripts/answer.py --add-task pr:387 ["title"]   # a review task for an open PR (skeleton brief with TODOs)

What it does, with targeted text edits (the formatting and comments of the thread file stay as they are):

- an answer means "approved", not "done". A question (D-n) moves from ``[[pending]]`` to ``[[decisions]]`` of its thread
  (status ``decided``, today's date, ``by`` = reviewer (``--by`` changes it), the comment as the reason; the question,
  recommendation and brief are kept). When the chosen "on" text asks for an action, an ``[[approvals]]`` block is added
  as well, with a snapshot of that text and the time: the item then stays listed as "approved, waiting for action" until
  ``--acted``. No action is needed (the item is closed at once) when the item has ``action = false``, when the "on" text
  is empty, or when it starts with "do nothing", "no action", "leave as is" or "keep as is". Every task needs one;
- a recommended decision (D-n with status ``recommended``) becomes ``decided`` (yes) or ``rejected`` (no);
- a task (T-n) is removed from ``[[pending]]`` and becomes an approval. A task about a pull request of the thread
  (``ref = "pr:N"``, else the first ``PR N`` of its text) is closed by the build when GitHub shows the PR merged, never by
  the answer; any other task is closed by ``--acted``;
- the build runs again and must pass, else nothing is changed;
- only the thread file and the regenerated pages are added; one commit ("decision D-3: yes"); with ``--push`` it is pushed,
  otherwise the push command is printed. ``--assistant`` adds the co-author line.

``--undo`` takes back answers one block at a time, never the whole file: it finds the commit that recorded each id (the
history of the thread files), requires that the commit is not on the upstream branch (without an upstream every
commit counts as not pushed), removes the decision block (or the timeline note of a task) from the current file and puts
the original ``[[pending]]`` block back where it was (after its former neighbor, else after the last pending block).
Answers recorded after it stay. It refuses when the commit is pushed (reverse it with a new question), when the block
was edited after the answer, when the id is not answered, and when the original block is not in the history. It adds a
commit ("undo decision D-1"); it never resets or reverts.

The recovery commands are idempotent (a second run changes nothing) and print what they did; they use the same options
(``--offline``, ``--no-commit``, ``--push``, ``--assistant``):

- ``--acted ID "what"``: the action is done: state ``done`` with who (``--who``, default agent), when and what. Refuses an
  item that is not approved. For a PR task whose PR is not merged it records what was done and the card stays until GitHub
  shows the merge (``--force`` closes it anyway, for a PR closed without a merge).
- ``--start ID "who"`` claims an item (state ``in-progress``); a claim by someone else is refused unless ``--force``.
  ``--release ID`` returns it to ``approved``.
- ``--note ID "text"`` puts a note on the card (the latest note wins; the history has the older ones).
- ``--withdraw ID "reason"`` reopens the question under the same id from its original block in git, pushed or not; the
  approval stays in the timeline. Refused when the item is acted or its PR is merged: ask a new question instead.
- ``--add-task pr:N ["title"]`` appends a review task ``T-n`` (the next free id over all thread files) to the thread that has the
  PR as an item: ``ref = "pr:N"``, reply ``merge``, and a brief skeleton whose placeholders say TODO (the build warns until they
  are filled in). It refuses when the PR already has a task (open, approved or done), is unknown to every thread, or is merged or
  closed. The build lists an open PR with no review task under Needs attention (not for an item with ``ignore = true``).
- ``--check`` prints every out-of-sync state with its fix and exits 1 if there is any: approved or in-progress items older
  than the stale limit, PRs closed without a merge, open questions older than 14 days, ``pending.json`` out of date with
  the thread files, answer commits not pushed. The first four also appear under "Needs attention" in the pages.

Stdlib only.
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
import tomllib
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_threads as bt  # noqa: E402

ID_RE = re.compile(r"^[DT]-\d+$")
ID_START = re.compile(r"^([DT]-\d+)\s+(.+)$", re.DOTALL)
KEEP = ("question", "task", "recommendation", "brief")
NO_ACTION_RE = re.compile(r"^\W*(do nothing|nothing|no action|leave (it )?as is|keep (it )?as is|no change)\b", re.IGNORECASE)
CO_AUTHOR = "Co-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>"


class AnswerError(Exception):
    pass


# ---------------------------------------------------------------------------
# Text blocks of a TOML file
# ---------------------------------------------------------------------------


def _in_string(line: str, state: str | None) -> str | None:
    """Track multi-line strings (''' or \"\"\") across lines; returns the delimiter still open, or None."""
    i = 0
    while i < len(line):
        if state:
            j = line.find(state, i)
            if j < 0:
                return state
            state, i = None, j + 3
        else:
            nxt = min((k for k in (line.find("'''", i), line.find('"""', i)) if k >= 0), default=-1)
            if nxt < 0:
                return None
            state, i = line[nxt : nxt + 3], nxt + 3
    return state


def blocks(lines: list[str]) -> list[tuple[str, int, int]]:
    """Top-level tables as (header, first line, end line exclusive); trailing blank lines are not part of a block."""
    heads: list[tuple[str, int]] = []
    state: str | None = None
    for n, line in enumerate(lines):
        if state is None and re.match(r"^\[\[?[\w.-]+\]\]?\s*(#.*)?$", line):
            heads.append((line.split("#")[0].strip(), n))
        state = _in_string(line, state)
    out = []
    for k, (head, start) in enumerate(heads):
        end = heads[k + 1][1] if k + 1 < len(heads) else len(lines)
        while end > start + 1 and not lines[end - 1].strip():
            end -= 1
        out.append((head, start, end))
    return out


def fields(lines: list[str]) -> list[tuple[str, list[str]]]:
    """Fields of a block body as (key, its lines), multi-line strings kept whole."""
    out: list[tuple[str, list[str]]] = []
    state: str | None = None
    for line in lines:
        m = re.match(r"^(\w+)\s*=", line) if state is None else None
        if m:
            out.append((m.group(1), [line]))
        elif out:
            out[-1][1].append(line)
        state = _in_string(line, state)
    return out


def _toml_value(value: object) -> str:
    if isinstance(value, date):
        return value.isoformat()
    return json.dumps(value, ensure_ascii=False)


# ---------------------------------------------------------------------------
# Parsing the command line
# ---------------------------------------------------------------------------


def parse_answers(tokens: list[str]) -> list[tuple[str, str, str]]:
    """Tokens to (id, verdict, comment). An id token starts a new answer; the words after it are the answer."""
    flat: list[str] = []
    for tok in tokens:
        m = ID_START.match(tok)
        flat.extend([m.group(1), m.group(2)] if m else [tok])
    groups: list[tuple[str, list[str]]] = []
    for tok in flat:
        if ID_RE.match(tok):
            groups.append((tok, []))
        elif groups:
            groups[-1][1].append(tok)
        else:
            raise AnswerError(f"expected an id such as D-3 or T-2 first, got {tok!r}")
    out = []
    for pid, words in groups:
        text = " ".join(words).strip()
        m = re.match(r"^([A-Za-z][\w-]*)[,:;]?\s*(.*)$", text, re.DOTALL)
        verdict, comment = (m.group(1).lower(), m.group(2).strip()) if m else ("", text)
        out.append((pid, verdict, comment))
    if not out:
        raise AnswerError("no id given")
    seen = set()
    for pid, _, _ in out:
        if pid in seen:
            raise AnswerError(f"{pid} is given twice")
        seen.add(pid)
    return out


# ---------------------------------------------------------------------------
# Editing a thread file
# ---------------------------------------------------------------------------


def find_item(root: Path, pid: str) -> tuple[Path, dict, str]:
    """(thread file, entry, where) with where = pending | decision; raises for unknown and answered ids."""
    found = []
    for path in sorted((root / "threads").glob("*/thread.toml")):
        data = tomllib.loads(path.read_text(encoding="utf-8"))
        for p in data.get("pending", []):
            if p.get("id") == pid:
                found.append((path, p, "pending"))
        for d in data.get("decisions", []):
            if d.get("id") == pid:
                found.append((path, d, "decision"))
    if not found:
        got = find_approval(root, pid)
        if got is not None:
            raise AnswerError(f"{pid} is already approved ({got[1].get('state', 'approved')}); use --acted, --start, --note or --withdraw")
        raise AnswerError(f"{pid}: no such id in any thread file")
    path, entry, where = found[0]
    if where == "decision" and entry.get("status", "decided") != "recommended":
        raise AnswerError(f"{pid} is already answered ({entry.get('status', 'decided')} on {entry.get('date')}; see {path.parent.name})")
    return path, entry, where


def _block_of(lines: list[str], header: str, pid: str) -> tuple[int, int]:
    for head, start, end in blocks(lines):
        if head == header and any(re.match(rf'^id\s*=\s*"{re.escape(pid)}"\s*$', ln) for ln in lines[start:end]):
            return start, end
    raise AnswerError(f"{pid}: block {header} not found in the text")


def _remove_block(lines: list[str], start: int, end: int) -> None:
    """Delete a block and the blank line it leaves behind."""
    del lines[start:end]
    if start < len(lines) and start > 0 and not lines[start - 1].strip() and not lines[start].strip():
        del lines[start]
    while len(lines) > 1 and not lines[-1].strip() and not lines[-2].strip():
        lines.pop()


def _insert_after(lines: list[str], index: int, new: list[str]) -> None:
    tail = [""] if index < len(lines) and lines[index].strip() else []
    lines[index:index] = ["", *new, *tail]


def apply_question(text: str, entry: dict, pid: str, verdict: str, comment: str, today: str, by: str) -> str:
    lines = text.split("\n")
    start, end = _block_of(lines, "[[pending]]", pid)
    body = fields(lines[start + 1 : end])
    keep = {k: ls for k, ls in body if k in KEEP or k == "id"}
    chosen = entry.get("on_yes" if verdict == "yes" else "on_no") or ""
    text_line = chosen or verdict.capitalize()
    new = ["[[decisions]]", f"date = {today}", *keep["id"], 'status = "decided"', f"by = {_toml_value(by)}",
           f"text = {_toml_value(text_line)}", f"reason = {_toml_value(comment or 'no comment given')}"]
    for key in ("question", "recommendation", "brief"):
        if key in keep:
            new += keep[key]
    if entry.get("ref"):
        new.append(f"link = {_toml_value(entry['ref'])}")
    del lines[start:end]
    # remove one blank line left behind
    if start < len(lines) and start > 0 and not lines[start - 1].strip() and not lines[start].strip():
        del lines[start]
    heads = blocks(lines)
    last = [b for b in heads if b[0] == "[[decisions]]"]
    at = last[-1][2] if last else min(start, len(lines))
    _insert_after(lines, at, new)
    return "\n".join(lines)


def apply_recommended(text: str, pid: str, verdict: str, comment: str, today: str, by: str) -> str:
    lines = text.split("\n")
    start, end = _block_of(lines, "[[decisions]]", pid)
    status = "decided" if verdict == "yes" else "rejected"
    seg = lines[start:end]
    out = []
    has_by = False
    for ln in seg:
        if re.match(r"^status\s*=", ln):
            ln = f'status = "{status}"'
        elif re.match(r"^by\s*=", ln):
            ln, has_by = f"by = {_toml_value(by)}", True
        elif re.match(r"^date\s*=", ln):
            ln = f"date = {today}"
        out.append(ln)
    if not has_by:
        out.append(f"by = {_toml_value(by)}")
    if comment:
        out.append(f"answer = {_toml_value(comment)}")
    lines[start:end] = out
    return "\n".join(lines)


def needs_action(entry: dict, pid: str, verdict: str) -> bool:
    """Whether an answer must be followed by an action (see the module docstring)."""
    if entry.get("action") is False:
        return False
    if pid.startswith("T-"):
        return True
    chosen = str(entry.get("on_yes" if verdict == "yes" else "on_no") or "").strip()
    return bool(chosen) and not NO_ACTION_RE.match(chosen)


def append_block(text: str, new: list[str]) -> str:
    lines = text.split("\n")
    while lines and not lines[-1].strip():
        lines.pop()
    return "\n".join([*lines, "", *new, ""])


def approval_block(entry: dict, pid: str, verdict: str, comment: str, stamp: str, by: str, pr: str) -> list[str]:
    """The ``[[approvals]]`` block: a snapshot of the question and of the action text at answer time."""
    if pid.startswith("T-"):
        title, action = str(entry.get("task", "")), str(entry.get("on_yes") or entry.get("task", ""))
    else:
        title = str(entry.get("question", ""))
        action = str(entry.get("on_yes" if verdict == "yes" else "on_no") or "")
    new = ["[[approvals]]", f"id = {_toml_value(pid)}", f"approved = {_toml_value(stamp)}", f"verdict = {_toml_value(verdict)}",
           f"by = {_toml_value(by)}", f"title = {_toml_value(title)}", f"action = {_toml_value(action)}"]
    if comment:
        new.append(f"comment = {_toml_value(comment)}")
    if pr:
        new.append(f"pr = {_toml_value(pr)}")
    new.append('state = "approved"')
    return new


def apply_task(text: str, entry: dict, pid: str, verdict: str, comment: str, stamp: str, by: str, pr: str) -> str:
    lines = text.split("\n")
    start, end = _block_of(lines, "[[pending]]", pid)
    del lines[start:end]
    if start < len(lines) and start > 0 and not lines[start - 1].strip() and not lines[start].strip():
        del lines[start]
    return append_block("\n".join(lines), approval_block(entry, pid, verdict, comment, stamp, by, pr))


# ---------------------------------------------------------------------------
# Undo
# ---------------------------------------------------------------------------


def _git(root: Path, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run(["git", *args], cwd=root, text=True, capture_output=True, check=False)


def _has_pending(text: str, pid: str) -> bool:
    try:
        _block_of(text.split("\n"), "[[pending]]", pid)
    except AnswerError:
        return False
    return True


def _blocks_text(text: str) -> list[tuple[str, str]]:
    lines = text.split("\n")
    return [(head, "\n".join(lines[a:b])) for head, a, b in blocks(lines)]


def _answer_blocks(text: str, pid: str, task: bool) -> list[tuple[str, str]]:
    """The blocks an answer left in ``text``: the decision with the id (questions), its approval, and for a task
    answered before approvals existed the timeline note."""
    out = []
    for head, block in _blocks_text(text):
        has_id = re.search(rf'^id\s*=\s*"{re.escape(pid)}"\s*$', block, re.M)
        if head == "[[approvals]]" and has_id:
            out.append((head, block))
        elif task and head == "[[timeline]]" and re.search(rf'^text\s*=\s*"{re.escape(pid)} done', block, re.M):
            out.append((head, block))
        elif not task and head == "[[decisions]]" and has_id:
            out.append((head, block))
    return out


def find_answer_commit(root: Path, pid: str) -> tuple[str, str, str] | None:
    """(commit, thread file relative to root, text of the original pending block) of the newest commit that moved
    the pending block ``pid`` out of a thread file; None when the history has none."""
    # `git log -S/-G` would miss the answer commit: the id line is unchanged context in the diff.
    log = _git(root, "log", "-n", "500", "--name-only", "--relative", "--format=commit %H", "--", "threads/*/thread.toml")
    commit = ""
    for line in log.stdout.splitlines():
        if line.startswith("commit "):
            commit = line.split()[1]
            continue
        name = line.strip()
        if not name or not commit:
            continue
        before = _git(root, "show", f"{commit}^:./{name}")
        after = _git(root, "show", f"{commit}:./{name}")
        if before.returncode != 0 or after.returncode != 0:
            continue
        if _has_pending(before.stdout, pid) and not _has_pending(after.stdout, pid):
            lines = before.stdout.split("\n")
            start, end = _block_of(lines, "[[pending]]", pid)
            return commit, name, "\n".join(lines[start:end])
    return None


def is_pushed(root: Path, commit: str) -> bool:
    """Whether the commit is on the upstream branch; without an upstream nothing is pushed."""
    if _git(root, "rev-parse", "--verify", "-q", "@{u}").returncode != 0:
        return False
    return _git(root, "merge-base", "--is-ancestor", commit, "@{u}").returncode == 0


def _refuse_when_pr_merged(root: Path, path: Path, pid: str, original: str) -> None:
    """A task whose PR is merged (or whose state is not known, fail closed) is acted: undoing it would make no sense."""
    try:
        entry = tomllib.loads(original)["pending"][0]
    except (tomllib.TOMLDecodeError, KeyError, IndexError):
        return
    threads = [t for t in bt.load_threads(root) if t.slug == path.parent.name]
    if not threads:
        return
    cache = root / "threads" / bt.CACHE_NAME
    bt.attach_github(threads, json.loads(cache.read_text(encoding="utf-8")) if cache.exists() else {})
    item = bt.pr_item(threads[0], entry)
    if item is not None and item.state == "merged":
        raise AnswerError(f"{pid}: the PR is merged; it cannot be undone (ask a new question instead)")
    if item is not None and item.state == "unknown":
        raise AnswerError(f"{pid}: the state of PR {item.number} is not known (GitHub data missing), so the undo is refused; refresh and try again")


def undo_one(root: Path, pid: str, texts: dict[Path, str]) -> tuple[Path, str]:
    """Undo one answer in ``texts`` (thread file -> current text); returns (file, kind of entry)."""
    task = pid.startswith("T-")
    for path in sorted((root / "threads").glob("*/thread.toml")):
        if _has_pending(texts.get(path) or path.read_text(encoding="utf-8"), pid):
            raise AnswerError(f"{pid} is not answered: it is still an open item")
    found = find_answer_commit(root, pid)
    if found is None:
        raise AnswerError(f"{pid}: the original block is not in the history (an answer written by hand cannot be undone)")
    commit, name, original = found
    if is_pushed(root, commit):
        raise AnswerError(f"{pid} is pushed (commit {commit[:8]}): reversing it needs a new question, not an undo")
    path = root / name
    if task:
        _refuse_when_pr_merged(root, path, pid, original)
    current = texts.get(path) or path.read_text(encoding="utf-8")
    after = _git(root, "show", f"{commit}:./{name}").stdout
    recorded = _answer_blocks(after, pid, task)
    now = _answer_blocks(current, pid, task)
    if not recorded or not now:
        raise AnswerError(f"{pid}: the answer block is not in the thread file any more")
    if any(h == "[[approvals]]" and re.search(r'^state\s*=\s*"done"', b, re.M) for h, b in now):
        raise AnswerError(f"{pid} is acted (done): it cannot be undone; ask a new question instead")
    if recorded != now:
        raise AnswerError(f"{pid}: the answer was edited after it was recorded (started, noted or acted); use --withdraw, or ask a new question")
    before_lines = _git(root, "show", f"{commit}^:./{name}").stdout.split("\n")
    start, _ = _block_of(before_lines, "[[pending]]", pid)
    prev = [t for t in blocks(before_lines) if t[2] <= start]
    prev_text = "\n".join(before_lines[prev[-1][1] : prev[-1][2]]) if prev else None

    lines = current.split("\n")
    head = now[0][0]
    for want_head, want_block in now:
        for h, a, b in blocks(lines):
            if h == want_head and "\n".join(lines[a:b]) == want_block:
                _remove_block(lines, a, b)
                break
    anchor = None
    if prev_text is not None:
        anchor = next((b for _, a, b in blocks(lines) if "\n".join(lines[a:b]) == prev_text), None)
    if anchor is None:
        pend = [b for h, _, b in blocks(lines) if h == "[[pending]]"]
        anchor = pend[-1] if pend else max((b for _, _, b in blocks(lines)), default=len(lines))
    _insert_after(lines, anchor, original.split("\n"))
    texts[path] = "\n".join(lines)
    return path, head


# ---------------------------------------------------------------------------
# Approvals: acted, start, release, note, withdraw, check
# ---------------------------------------------------------------------------


def find_approval(root: Path, pid: str) -> tuple[Path, dict] | None:
    for path in sorted((root / "threads").glob("*/thread.toml")):
        for a in tomllib.loads(path.read_text(encoding="utf-8")).get("approvals", []):
            if a.get("id") == pid:
                return path, a
    return None


def set_fields(text: str, pid: str, updates: dict[str, object]) -> str:
    """Set (or, with None, remove) single-line fields of the approvals block of ``pid``; other lines stay."""
    lines = text.split("\n")
    start, end = _block_of(lines, "[[approvals]]", pid)
    body = lines[start:end]
    for key, value in updates.items():
        idx = [n for n, ln in enumerate(body) if re.match(rf"^{key}\s*=", ln)]
        if value is None:
            for n in reversed(idx):
                del body[n]
        elif idx:
            body[idx[0]] = f"{key} = {_toml_value(value)}"
        else:
            body.append(f"{key} = {_toml_value(value)}")
    lines[start:end] = body
    return "\n".join(lines)


def github_item(root: Path, path: Path, approval: dict) -> "bt.Item | None":
    """The pull request item of an approval with the state last cached (no network); None without a ``pr`` link."""
    if not approval.get("pr"):
        return None
    threads = [t for t in bt.load_threads(root) if t.slug == path.parent.name]
    cache = root / "threads" / bt.CACHE_NAME
    gh = json.loads(cache.read_text(encoding="utf-8")) if cache.exists() else {}
    bt.attach_github(threads, gh)
    return threads[0].item(str(approval["pr"])) if threads else None


def stamp_now() -> str:
    return bt.clock().strftime("%Y-%m-%dT%H:%M:%SZ")


def rebuild_and_commit(root: Path, args: argparse.Namespace, texts: dict[Path, str], msg: str, body: str = "") -> int:
    """Write ``texts``, rebuild (restoring the files when the build fails), commit the thread files and generated pages."""
    originals = {p: (p.read_text(encoding="utf-8") if p.exists() else None) for p in texts}
    try:
        for path, text in texts.items():
            tomllib.loads(text)
            path.write_text(text, encoding="utf-8")
        build = [sys.executable, str(Path(__file__).resolve().parent / "build_threads.py"), "--root", str(root)]
        if args.offline:
            build.append("--offline")
        result = run(build, root, check=False)
        if result.returncode != 0:
            raise AnswerError("the build failed; nothing was changed:\n" + result.stderr.strip())
    except (AnswerError, tomllib.TOMLDecodeError) as exc:
        for path, text in originals.items():
            if text is None:
                path.unlink(missing_ok=True)
            else:
                path.write_text(text, encoding="utf-8")
        print(f"error: {exc}", file=sys.stderr)
        return 1
    if args.no_commit:
        return 0
    paths = sorted(str(p.relative_to(root)) for p in texts)
    paths += sorted(str(p.relative_to(root)) for p in (root / "threads").rglob("index.html"))
    paths += ["threads/digest.md", "threads/pending.json"]
    paths = [p for p in dict.fromkeys(paths) if (root / p).exists()]
    full = msg + (f"\n\n{body}" if body else "") + (f"\n\n{CO_AUTHOR}" if args.assistant else "")
    run(["git", "add", "--", *paths], root)
    committed = run(["git", "commit", "-m", full, "--", *paths], root, check=False)
    if committed.returncode != 0:
        print("error: git commit failed:\n" + (committed.stdout + committed.stderr).strip(), file=sys.stderr)
        return 1
    print(f"committed: {msg}")
    if args.push:
        pushed = run(["git", "push"], root, check=False)
        if pushed.returncode != 0:
            print("error: git push failed:\n" + pushed.stderr.strip(), file=sys.stderr)
            return 1
        print("pushed")
    else:
        print("push with: git push")
    return 0


def _need_approval(root: Path, pid: str) -> tuple[Path, dict]:
    if not ID_RE.match(pid):
        raise AnswerError(f"expected an id such as D-3 or T-2, got {pid!r}")
    got = find_approval(root, pid)
    if got is None:
        try:
            find_item(root, pid)
        except AnswerError:
            raise AnswerError(f"{pid} is not approved (no approval recorded)") from None
        raise AnswerError(f"{pid} is not approved: it is still an open item; answer it first")
    return got


def _id_and_text(tokens: list[str], what: str, required: bool = True) -> tuple[str, str]:
    if not tokens:
        raise AnswerError(f"{what}: give an id")
    pid, text = tokens[0], " ".join(tokens[1:]).strip()
    if required and not text:
        raise AnswerError(f"{what}: give the text after the id")
    return pid, text


def approval_command(root: Path, args: argparse.Namespace) -> int:
    """acted, start, release, note, withdraw: edit one approval; every one is a no-op when repeated."""
    mode = args.mode
    try:
        pid, text = _id_and_text(args.answers, f"--{mode}", required=mode != "release")
        if mode == "withdraw":
            return withdraw(root, args, pid, text)
        path, a = _need_approval(root, pid)
        state = a.get("state", "approved")
        stamp = stamp_now()
        if mode == "acted":
            if state == "done":
                print(f"{pid} is already done ({a.get('acted_what', '')}); nothing changed")
                return 0
            item = github_item(root, path, a)
            merged = item is not None and item.state == "merged"
            if a.get("pr") and not merged and not args.force:
                if a.get("acted_what") == text:
                    print(f"{pid}: already recorded; it closes when GitHub shows PR {item.number if item else a['pr']} merged")
                    return 0
                updates: dict[str, object] = {"acted": stamp, "acted_by": args.who, "acted_what": text}
                note = f"recorded; the card closes when GitHub shows {a['pr']} merged (--force closes it anyway)"
            else:
                updates = {"state": "done", "acted": stamp, "acted_by": args.who, "acted_what": text}
                note = "done"
            msg = f"approval {pid}: acted"
        elif mode == "start":
            if state == "done":
                raise AnswerError(f"{pid} is already done")
            if state == "in-progress":
                if a.get("started_by") == text:
                    print(f"{pid} is already in progress by {text}; nothing changed")
                    return 0
                if not args.force:
                    raise AnswerError(f"{pid} is already in progress by {a.get('started_by', '?')} since {a.get('started', '?')}; use --force to take it over")
            updates = {"state": "in-progress", "started": stamp, "started_by": text}
            note, msg = f"in progress by {text}", f"approval {pid}: started by {text}"
        elif mode == "release":
            if state == "done":
                raise AnswerError(f"{pid} is already done")
            if state == "approved":
                print(f"{pid} is not claimed; nothing changed")
                return 0
            updates = {"state": "approved", "started": None, "started_by": None}
            note, msg = "released", f"approval {pid}: released"
        else:  # note
            if state == "done":
                raise AnswerError(f"{pid} is already done")
            if a.get("note") == text:
                print(f"{pid}: the note is already recorded; nothing changed")
                return 0
            updates = {"note": text}
            note, msg = "note recorded", f"approval {pid}: note"
        new = set_fields(path.read_text(encoding="utf-8"), pid, updates)
    except AnswerError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    rc = rebuild_and_commit(root, args, {path: new}, msg, text if mode in {"acted", "note"} else "")
    if rc == 0:
        print(f"{pid}: {note}")
    return rc


def withdraw(root: Path, args: argparse.Namespace, pid: str, reason: str) -> int:
    for path in sorted((root / "threads").glob("*/thread.toml")):
        if _has_pending(path.read_text(encoding="utf-8"), pid):
            print(f"{pid} is already open; nothing changed")
            return 0
    path, a = _need_approval(root, pid)
    item = github_item(root, path, a)
    if a.get("state") == "done" or (item is not None and item.state == "merged"):
        raise AnswerError(f"{pid} is acted (done): it cannot be withdrawn; ask a new question instead")
    found = find_answer_commit(root, pid)
    if found is None:
        raise AnswerError(f"{pid}: the original question is not in the history, so it cannot be reopened")
    _, name, original = found
    if root / name != path:
        raise AnswerError(f"{pid}: the original question was in another file ({name})")
    lines = path.read_text(encoding="utf-8").split("\n")
    if pid.startswith("D-"):
        for h, s0, e0 in blocks(lines):
            if h == "[[decisions]]" and any(re.match(rf'^id\s*=\s*"{re.escape(pid)}"\s*$', ln) for ln in lines[s0:e0]):
                _remove_block(lines, s0, e0)
                break
    s0, e0 = _block_of(lines, "[[approvals]]", pid)
    _remove_block(lines, s0, e0)
    pend = [b for h, _, b in blocks(lines) if h == "[[pending]]"]
    anchor = pend[-1] if pend else max((b for _, _, b in blocks(lines)), default=len(lines))
    _insert_after(lines, anchor, original.split("\n"))
    today = args.date or bt.clock().date().isoformat()
    note = f"{pid} approval withdrawn ({a.get('verdict', '')}, approved {str(a.get('approved', ''))[:10]}): {reason}"
    new = append_block("\n".join(lines), ["[[timeline]]", f"date = {today}", f"text = {_toml_value(note)}"])
    rc = rebuild_and_commit(root, args, {path: new}, f"approval {pid}: withdrawn", reason)
    if rc == 0:
        print(f"{pid}: reopened as an open question (the approval stays in the timeline)")
    return rc


def next_task_id(root: Path) -> str:
    """The next free T-n over every thread file (open, answered, decided, in the timeline): ids are never reused."""
    top = 0
    for path in (root / "threads").glob("*/thread.toml"):
        for m in re.finditer(r"\bT-(\d+)\b", path.read_text(encoding="utf-8")):
            top = max(top, int(m.group(1)))
    return f"T-{top + 1}"


def add_task(root: Path, args: argparse.Namespace) -> int:
    """--add-task pr:N ["title"]: a review task with a skeleton brief."""
    try:
        if not args.answers or not re.fullmatch(r"pr:\d+", args.answers[0]):
            raise AnswerError("--add-task: give the PR as pr:N, for example pr:387")
        ref = args.answers[0]
        threads = bt.load_threads(root)
        cache = root / "threads" / bt.CACHE_NAME
        bt.attach_github(threads, json.loads(cache.read_text(encoding="utf-8")) if cache.exists() else {})
        owners = [(t, i) for t in threads for i in t.items if i.key == ref]
        if not owners:
            raise AnswerError(f"{ref} is not an item of any thread; add it to a thread file first")
        if len(owners) > 1:
            raise AnswerError(f"{ref} is an item of several threads ({', '.join(t.slug for t, _ in owners)}); add the task by hand")
        t, item = owners[0]
        if bt.has_review_task(t, item):
            raise AnswerError(f"PR {item.number} already has a task in {t.slug}; nothing changed")
        if item.state in {"merged", "closed"}:
            raise AnswerError(f"PR {item.number} is {item.state}: it needs no review task")
        pid = next_task_id(root)
        title = " ".join(args.answers[1:]).strip() or f"Review PR {item.number}" + (f" ({item.gh['title']})" if item.gh.get("title") else "") + " and merge it."
        known = f'PR: {item.label}, "{item.gh["title"]}", {item.state}' if item.gh.get("title") else "PR: TODO (number, title, branch, draft or ready)"
        today = args.date or bt.clock().date().isoformat()
        block = [
            "[[pending]]", f"id = {_toml_value(pid)}", f"task = {_toml_value(title)}", 'expect = "Review, then press merge."',
            'reply = "merge"', f"ref = {_toml_value(ref)}", f"asked = {today}", "brief = " + "'" * 3,
            "Repositories: TODO (code repository, reports repository)", known + " (TODO: branch and base)",
            "What it does: TODO (from the PR body)", "What to check: TODO (the figures, tests and numbers a reviewer needs)",
            "CI: TODO (result; also shown on the page at build time)", f'On "{pid} merge": TODO (merge method, what follows, what not to touch)',
            "'" * 3,
        ]
        path = root / "threads" / t.slug / "thread.toml"
        lines = path.read_text(encoding="utf-8").split("\n")
        pend = [b for h, _, b in blocks(lines) if h == "[[pending]]"]
        anchor = pend[-1] if pend else max((b for _, _, b in blocks(lines)), default=len(lines))
        _insert_after(lines, anchor, block)
        text = "\n".join(lines)
    except AnswerError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    rc = rebuild_and_commit(root, args, {path: text}, f"task {pid}: review {ref}", title)
    if rc == 0:
        print(f"added {pid} for {ref} in {t.slug}; fill in the TODO lines of its brief")
    return rc


def check_command(root: Path, args: argparse.Namespace) -> int:
    """Every out-of-sync state: the build's findings plus the answer commits that are not pushed."""
    ran = run([sys.executable, str(Path(__file__).resolve().parent / "build_threads.py"), "--root", str(root), "--check"], root, check=False)
    lines = [ln for ln in ran.stdout.splitlines() if ln.strip() and ln != "nothing needs attention"]
    if ran.returncode not in (0, 1):
        print("error: the check could not run:\n" + ran.stderr.strip(), file=sys.stderr)
        return 2
    if _git(root, "rev-parse", "--verify", "-q", "@{u}").returncode == 0:
        out = _git(root, "log", "@{u}..HEAD", "--format=%h %s", "--", "threads/*/thread.toml").stdout.strip().splitlines()
        if out:
            lines.append(f"- {len(out)} commit(s) that change thread files are not pushed ({'; '.join(out[:3])})\n    fix: git push")
    if lines:
        print("\n".join(lines))
        return 1
    print("nothing needs attention")
    return 0


# ---------------------------------------------------------------------------
# Driver
# ---------------------------------------------------------------------------


def run(cmd: list[str], cwd: Path, check: bool = True) -> subprocess.CompletedProcess:
    return subprocess.run(cmd, cwd=cwd, text=True, capture_output=True, check=check)


def undo_main(root: Path, args: argparse.Namespace) -> int:
    ids = args.answers
    try:
        if any(not ID_RE.match(i) for i in ids) or len(set(ids)) != len(ids):
            raise AnswerError("--undo takes ids such as D-1 or T-2, each once")
        originals: dict[Path, str] = {}
        texts: dict[Path, str] = {}
        files = []
        for pid in ids:
            path, _ = undo_one(root, pid, texts)
            originals.setdefault(path, path.read_text(encoding="utf-8"))
            files.append(path)
        for path, text in texts.items():
            tomllib.loads(text)
            path.write_text(text, encoding="utf-8")
        build = [sys.executable, str(Path(__file__).resolve().parent / "build_threads.py"), "--root", str(root)]
        if args.offline:
            build.append("--offline")
        result = run(build, root, check=False)
        if result.returncode != 0:
            for path, text in originals.items():
                path.write_text(text, encoding="utf-8")
            raise AnswerError("the build failed; nothing was changed:\n" + result.stderr.strip())
    except AnswerError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    print("undone " + ", ".join(ids))
    if args.no_commit:
        return 0
    paths = sorted({str(p.relative_to(root)) for p in files})
    paths += sorted(str(p.relative_to(root)) for p in (root / "threads").rglob("index.html"))
    paths += ["threads/digest.md", "threads/pending.json"]
    paths = [p for p in dict.fromkeys(paths) if (root / p).exists()]
    msg = ("undo decisions " if len(ids) > 1 else "undo decision ") + ", ".join(ids)
    full = msg + (f"\n\n{CO_AUTHOR}" if args.assistant else "")
    run(["git", "add", "--", *paths], root)
    committed = run(["git", "commit", "-m", full, "--", *paths], root, check=False)
    if committed.returncode != 0:
        print("error: git commit failed:\n" + (committed.stdout + committed.stderr).strip(), file=sys.stderr)
        return 1
    print(f"committed: {msg}")
    if args.push:
        pushed = run(["git", "push"], root, check=False)
        if pushed.returncode != 0:
            print("error: git push failed:\n" + pushed.stderr.strip(), file=sys.stderr)
            return 1
        print("pushed")
    else:
        print("push with: git push")
    return 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0], formatter_class=argparse.RawDescriptionHelpFormatter, epilog=__doc__)
    ap.add_argument("--root", default=".", help="the carto-flow-dev checkout (default: current directory)")
    ap.add_argument("--by", default="reviewer", help="who decided (default: reviewer)")
    ap.add_argument("--date", default="", help="date of the answer (default: today)")
    ap.add_argument("--assistant", action="store_true", help="add the co-author line to the commit")
    ap.add_argument("--push", action="store_true", help="push after committing (default: print the command)")
    ap.add_argument("--no-commit", action="store_true", help="edit and rebuild only")
    ap.add_argument("--offline", action="store_true", help="build from threads/.gh-cache.json")
    ap.add_argument("--undo", action="store_true", help="take back the answers of the given ids (not pushed yet)")
    for mode in ("acted", "start", "release", "note", "withdraw", "check", "add-task"):
        ap.add_argument(f"--{mode}", dest="mode", action="store_const", const=mode, help=f"approval command: {mode} (see the module text)")
    ap.add_argument("--force", action="store_true", help="--start: take over a claim; --acted: close a PR task without a merge")
    ap.add_argument("--who", default="agent", help="--acted: who did it (default: agent)")
    ap.add_argument("answers", nargs="*", help='ids with answers: D-3 yes "comment" | D-3 no, reason | T-2 merge')
    args = ap.parse_args(argv)
    root = Path(args.root).resolve()
    today = args.date or bt.clock().date().isoformat()
    if args.mode == "check":
        return check_command(root, args)
    if args.mode == "add-task":
        return add_task(root, args)
    if args.mode:
        return approval_command(root, args)
    if not args.answers:
        ap.error("give ids with answers, or one of --undo/--acted/--start/--release/--note/--withdraw/--check")
    if args.undo:
        return undo_main(root, args)
    try:
        answers = parse_answers(args.answers)
        plan = []
        stamp = stamp_now()
        slug_threads = {t.slug: t for t in bt.load_threads(root)}
        for pid, verdict, comment in answers:
            path, entry, where = find_item(root, pid)
            if pid.startswith("D-"):
                if verdict not in {"yes", "no"}:
                    raise AnswerError(f"{pid}: a question is answered with yes or no (got {verdict!r}); add a comment after it")
            elif not verdict:
                verdict = entry.get("reply", "done")
            plan.append((pid, verdict, comment, path, entry, where))

        originals = {p[3]: p[3].read_text(encoding="utf-8") for p in plan}
        texts = dict(originals)
        for pid, verdict, comment, path, entry, where in plan:
            if where == "decision":
                texts[path] = apply_recommended(texts[path], pid, verdict, comment, today, args.by)
            elif pid.startswith("T-"):
                item = bt.pr_item(slug_threads[path.parent.name], entry)
                texts[path] = apply_task(texts[path], entry, pid, verdict, comment, stamp, args.by, item.key if item else "")
            else:
                texts[path] = apply_question(texts[path], entry, pid, verdict, comment, today, args.by)
                if needs_action(entry, pid, verdict):
                    texts[path] = append_block(texts[path], approval_block(entry, pid, verdict, comment, stamp, args.by, ""))
        for path, text in texts.items():
            tomllib.loads(text)  # must still parse
            path.write_text(text, encoding="utf-8")
        build = [sys.executable, str(Path(__file__).resolve().parent / "build_threads.py"), "--root", str(root)]
        if args.offline:
            build.append("--offline")
        result = run(build, root, check=False)
        if result.returncode != 0:
            for path, text in originals.items():
                path.write_text(text, encoding="utf-8")
            raise AnswerError("the build failed; nothing was changed:\n" + result.stderr.strip())
    except AnswerError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1

    label = ", ".join(f"{pid}: {verdict}" for pid, verdict, *_ in plan)
    print("recorded " + label)
    if args.no_commit:
        return 0
    paths = sorted({str(p[3].relative_to(root)) for p in plan})
    paths += sorted(str(p.relative_to(root)) for p in (root / "threads").rglob("index.html"))
    paths += ["threads/digest.md", "threads/pending.json"]
    paths = [p for p in dict.fromkeys(paths) if (root / p).exists()]
    msg = ("decisions " if len(plan) > 1 else "decision ") + label
    body = "\n".join(f"{pid}: {(e.get('question') or e.get('task') or e.get('text', '')).strip()}" for pid, _, _, _, e, _ in plan)
    full = f"{msg}\n\n{body}" + (f"\n\n{CO_AUTHOR}" if args.assistant else "")
    if run(["git", "rev-parse", "--is-inside-work-tree"], root, check=False).returncode != 0:
        print("not a git repository: edited and rebuilt only", file=sys.stderr)
        return 0
    run(["git", "add", "--", *paths], root)
    committed = run(["git", "commit", "-m", full, "--", *paths], root, check=False)
    if committed.returncode != 0:
        print("error: git commit failed:\n" + (committed.stdout + committed.stderr).strip(), file=sys.stderr)
        return 1
    print(f"committed: {msg}")
    if args.push:
        pushed = run(["git", "push"], root, check=False)
        if pushed.returncode != 0:
            print("error: git push failed:\n" + pushed.stderr.strip(), file=sys.stderr)
            return 1
        print("pushed")
    else:
        print("push with: git push")
    return 0


if __name__ == "__main__":
    sys.exit(main())
