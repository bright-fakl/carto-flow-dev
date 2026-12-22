#!/usr/bin/env python3
"""Record answers to open items of the thread files with one command.

    python3 scripts/answer.py D-3 yes "comment"          # a question
    python3 scripts/answer.py D-3 no, use 0.5            # no, with a comment
    python3 scripts/answer.py T-2 merge                  # a task is done
    python3 scripts/answer.py D-1 yes T-1 merge          # several ids in one call
    python3 scripts/answer.py D-5 yes                    # confirm a recommendation

What it does, with targeted text edits (the formatting and comments of the thread file stay as they are):

- a question (D-n) moves from ``[[pending]]`` to ``[[decisions]]`` of its thread: status ``decided``, today's date,
  ``by`` = reviewer (``--by`` changes it), the comment as the reason; the question, recommendation and brief are kept;
- a recommended decision (D-n with status ``recommended``) becomes ``decided`` (yes) or ``rejected`` (no);
- a task (T-n) is removed from ``[[pending]]`` and noted in ``[[timeline]]`` (a finished task is not a decision);
- the build runs again and must pass, else nothing is changed;
- only the thread file and the regenerated pages are added; one commit ("decision D-3: yes"); with ``--push`` it is pushed,
  otherwise the push command is printed. ``--assistant`` adds the co-author line.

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

ID_RE = re.compile(r"^[DT]-\d+$")
ID_START = re.compile(r"^([DT]-\d+)\s+(.+)$", re.DOTALL)
KEEP = ("question", "task", "recommendation", "brief")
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


def apply_task(text: str, entry: dict, pid: str, verdict: str, comment: str, today: str) -> str:
    lines = text.split("\n")
    start, end = _block_of(lines, "[[pending]]", pid)
    del lines[start:end]
    if start < len(lines) and start > 0 and not lines[start - 1].strip() and not lines[start].strip():
        del lines[start]
    note = f"{pid} done ({verdict}): {entry.get('task', '')}" + (f" {comment}" if comment else "")
    new = ["[[timeline]]", f"date = {today}", f"text = {_toml_value(note.strip())}"]
    if entry.get("ref"):
        new.append(f"link = {_toml_value(entry['ref'])}")
    while lines and not lines[-1].strip():
        lines.pop()
    lines += ["", *new, ""]
    return "\n".join(lines)


# ---------------------------------------------------------------------------
# Driver
# ---------------------------------------------------------------------------


def run(cmd: list[str], cwd: Path, check: bool = True) -> subprocess.CompletedProcess:
    return subprocess.run(cmd, cwd=cwd, text=True, capture_output=True, check=check)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0], formatter_class=argparse.RawDescriptionHelpFormatter, epilog=__doc__)
    ap.add_argument("--root", default=".", help="the carto-flow-dev checkout (default: current directory)")
    ap.add_argument("--by", default="reviewer", help="who decided (default: reviewer)")
    ap.add_argument("--date", default="", help="date of the answer (default: today)")
    ap.add_argument("--assistant", action="store_true", help="add the co-author line to the commit")
    ap.add_argument("--push", action="store_true", help="push after committing (default: print the command)")
    ap.add_argument("--no-commit", action="store_true", help="edit and rebuild only")
    ap.add_argument("--offline", action="store_true", help="build from threads/.gh-cache.json")
    ap.add_argument("answers", nargs="+", help='ids with answers: D-3 yes "comment" | D-3 no, reason | T-2 merge')
    args = ap.parse_args(argv)
    root = Path(args.root).resolve()
    today = args.date or date.today().isoformat()
    try:
        answers = parse_answers(args.answers)
        plan = []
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
                texts[path] = apply_task(texts[path], entry, pid, verdict, comment, today)
            else:
                texts[path] = apply_question(texts[path], entry, pid, verdict, comment, today, args.by)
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
