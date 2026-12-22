#!/usr/bin/env python3
"""Build the thread pages and views under ``<root>/threads/``.

A thread is one small TOML file, ``threads/<slug>/thread.toml``: a unit of work that spans
issues, pull requests and reports. See ``threads/README.md`` for the fields.

Hand-written: the decisions (append-only, dated, with the reason), the pending questions,
the thread's grouping (components, release, items) and optional notes. Read from GitHub at
build time: titles, state, merge and close dates, CI result, size. Read from the report
pages: title and date. Everything else (status, timeline, counts, the stale check) is derived.

Views: overview (waiting, in review, recently done), by component, timeline, by release,
decision log, and one page per thread. Stdlib only (Python 3.11+ for ``tomllib``).

Usage:
    python3 scripts/build_threads.py --root .              # reads GitHub through `gh`
    python3 scripts/build_threads.py --root . --offline    # reads threads/.gh-cache.json
    python3 scripts/build_threads.py --root . --check      # writes nothing; lists what needs attention, exit 1 if any

An answer means "approved", not "done": an answered item that needs an action stays listed as "approved, waiting for
action" (``[[approvals]]`` in the thread file) until it is acted. A task whose pull request is merged on GitHub closes by
itself (derived at build time, nothing is written). ``THREADS_NOW`` (ISO time) replaces the clock, for tests.
"""

from __future__ import annotations

import argparse
import html
import json
import os
import re
import subprocess
import sys
import time
import tomllib
from dataclasses import dataclass, field
from datetime import date, datetime, timezone
from pathlib import Path

DEFAULT_REPO = "bright-fakl/carto-flow"
COMPONENTS = {
    "flow": "Flow cartogram",
    "voronoi": "Voronoi cartogram",
    "proportional": "Proportional cartogram",
    "symbol-centroid": "Symbols: centroid layout",
    "symbol-packing": "Symbols: packing layout",
    "symbol-tiles": "Symbols: tiles layout",
    "symbol-mosaic": "Symbols: mosaic layout",
    "compaction": "Compaction",
    "geo-utils": "Geo utilities",
    "sphere": "Sphere",
    "docs": "Documentation",
    "tooling": "Tooling",
    "release": "Release",
}
TYPES = ("feature", "fix", "study", "audit", "docs")
RELEASES = ("3.0.0", "later", "unassigned")
STATUS_ORDER = ("waiting", "review", "open", "hold", "done")
STATUS_LABEL = {
    "waiting": "Waiting for you",
    "review": "In review",
    "open": "Open",
    "hold": "On hold",
    "done": "Done",
}
VIEWS = (
    ("index.html", "Overview"),
    ("components/index.html", "By component"),
    ("timeline/index.html", "Timeline"),
    ("releases/index.html", "By release"),
    ("decisions/index.html", "Decisions"),
    ("digest.md", "Digest"),
)
RESERVED = {"components", "timeline", "releases", "decisions"}
CACHE_NAME = ".gh-cache.json"
ID_RE = re.compile(r"^([DT])-(\d+)$")
DECISION_STATUS = ("decided", "recommended", "rejected")
DIGEST_WARN_TOKENS = 6000
STALE_HOURS = 4  # an approved or in-progress item older than this is marked stale and sorted first
OPEN_WARN_DAYS = 14  # an open question older than this is listed under needs attention
APPROVAL_STATES = ("approved", "in-progress", "done")
# issues that appear in no generated file, no pending.json and no pane (the build never reads their text)
EXCLUDED_ISSUES = {92}
UNTRACKED_WARN_DAYS = 30  # an open issue in no thread for longer than this is listed under needs attention
CLAIM_STATES = ("approved", "in-progress", "done")
CLAIMS_FILE = "issues.toml"
SESSION = "from the working session"
PAGES_URL = "https://bright-fakl.github.io/carto-flow-dev/"
RULES_URL = "https://github.com/bright-fakl/carto-flow-dev/blob/main/threads/WORKING-RULES.md"
# text that points outside the repositories: local paths, scratch directories
LOCAL_RE = re.compile(r"(/tmp/|/home/|/Users/|C:\\Users|~/|scratch)", re.IGNORECASE)
RECENT_DAYS = 7

CSS = """
:root{color-scheme:light dark;--bg:#fafafa;--fg:#1a1a1a;--mut:#6a6a72;--card:#fff;--line:#e0e0e0;--link:#0645ad;
--wait:#8a5a00;--waitbg:#fff4d6;--rev:#1d4f91;--revbg:#e3eefb;--open:#4a4a5a;--openbg:#ececf1;--done:#2f6b2f;--donebg:#e4f2e4;
--bad:#a32020;--badbg:#fbe4e4;--chip:#f0f0f4;--dec:#6b3fa0;--tsk:#00796b}
@media (prefers-color-scheme:dark){:root{--bg:#1a1a1a;--fg:#eee;--mut:#9a9aa4;--card:#242424;--line:#3a3a3a;--link:#7fb3ff;
--wait:#e0b050;--waitbg:#3a3015;--rev:#8fbaf0;--revbg:#1b2c44;--open:#b4b4c4;--openbg:#2c2c34;--done:#8fbf8f;--donebg:#1d301d;
--bad:#f09090;--badbg:#401c1c;--chip:#2e2e36;--dec:#b794f4;--tsk:#4db6ac}}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--fg);line-height:1.45;font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Helvetica,Arial,sans-serif;font-size:15px}
a{color:var(--link)}
nav.top{position:sticky;top:0;z-index:5;background:var(--card);border-bottom:1px solid var(--line);display:flex;flex-wrap:wrap;gap:2px 4px;align-items:center;padding:6px 12px;padding-top:calc(6px + env(safe-area-inset-top,0px))}
nav.top .brand{font-weight:700;margin-right:10px}
nav.top a{padding:4px 10px;border-radius:6px;text-decoration:none;color:var(--fg);font-size:.9rem}
nav.top a:hover{background:var(--chip)}
nav.top a.on{background:var(--revbg);color:var(--rev);font-weight:600}
nav.top a.all{margin-left:auto}nav.top a{color:var(--mut)}
main{max-width:1060px;margin:0 auto;padding:14px 14px 40px}
h1{font-size:1.45rem;margin:.6rem 0 .2rem}
h2{font-size:1.1rem;margin:1.6rem 0 .5rem;padding-bottom:.25rem;border-bottom:2px solid var(--line);display:flex;align-items:baseline;gap:8px}
h2 .n{font-size:.8rem;font-weight:600;color:var(--mut)}
h3{font-size:1rem;margin:1rem 0 .3rem}
.lead{color:var(--mut);margin:.1rem 0 .6rem}
.mut{color:var(--mut)}
.small{font-size:.82rem}
.badge{display:inline-block;padding:1px 8px;border-radius:10px;font-size:.76rem;font-weight:600;white-space:nowrap;vertical-align:1px}
.b-waiting{background:var(--waitbg);color:var(--wait)}.b-review{background:var(--revbg);color:var(--rev)}
.b-open,.b-hold{background:var(--openbg);color:var(--open)}.b-done{background:var(--donebg);color:var(--done)}
.b-bad{background:var(--badbg);color:var(--bad)}
.tag{display:inline-block;padding:0 7px;margin:0 3px 0 0;border-radius:4px;font-size:.72rem;background:var(--chip);color:var(--mut);white-space:nowrap}
.tag.unb{background:var(--revbg);color:var(--rev)}
.tag.rel{background:transparent;border:1px solid var(--line)}
.ci{display:inline-block;width:9px;height:9px;border-radius:50%;margin-right:5px;background:#999}
.ci.pass{background:#2e9e44}.ci.fail{background:#d33}.ci.wait{background:#e0a020}
.card{background:var(--card);border:1px solid var(--line);border-radius:8px;padding:10px 14px;margin:8px 0}
.card.wait{border-left:4px solid #d98c00}
.card .hd{display:flex;flex-wrap:wrap;gap:4px 10px;align-items:baseline;margin-bottom:4px}
.card .hd .ttl{font-weight:600}
.q{padding:7px 0;border-top:1px solid var(--line)}
.q:first-of-type{border-top:none}
.q .qq{font-weight:600}
.q .rec{margin:2px 0 1px}
.nw{white-space:nowrap}
.tag.st-rec{background:var(--waitbg);color:var(--wait)}
.tag.st-dec{background:var(--donebg);color:var(--done)}
.tag.st-by{background:transparent;border:1px solid var(--line)}
.tag.id{background:var(--revbg);color:var(--rev);font-weight:700;font-size:.78rem}
code.reply{font-family:ui-monospace,Menlo,Consolas,monospace;font-size:.82rem;background:var(--chip);border:1px solid var(--line);border-radius:4px;padding:0 6px;cursor:copy;white-space:nowrap}
code.reply.copied{background:var(--donebg);color:var(--done)}
.how{background:var(--revbg);color:var(--fg);border-radius:8px;padding:8px 12px;margin:8px 0 10px;font-size:.9rem}
.how b{color:var(--rev)}
details.brief{margin:4px 0 2px}
details.brief>summary{color:var(--rev);font-size:.86rem}
div.bf{font-size:.86rem;background:var(--chip);border-radius:6px;padding:8px 10px;margin:4px 0}
div.bf dl{display:grid;grid-template-columns:9rem 1fr;gap:5px 10px;margin:0;font-size:inherit}
div.bf dt{color:var(--mut);font-weight:600}
div.bf dd{margin:0;word-break:break-word}
div.bf p{margin:6px 0}
div.bf ul,div.bf ol{margin:2px 0 2px;padding-left:1.2rem}
div.bf code{font-family:ui-monospace,Menlo,Consolas,monospace;font-size:.8rem;background:var(--card);border:1px solid var(--line);border-radius:3px;padding:0 3px}
@media(max-width:560px){div.bf dl{grid-template-columns:1fr}div.bf dt{margin-top:4px}}
pre.brief{white-space:pre-wrap;word-break:break-word;font-family:inherit;font-size:.86rem;background:var(--chip);border-radius:6px;padding:8px 10px;margin:4px 0}
button.cp{font-size:.78rem;border:1px solid var(--line);background:var(--card);color:var(--fg);border-radius:5px;padding:1px 8px;cursor:pointer;margin-right:4px}
button.cp.copied{background:var(--donebg);color:var(--done)}
ul.cold{margin:.2rem 0 .6rem;padding-left:1.2rem}
ul.cold li{margin:2px 0}
dl.cold{display:grid;grid-template-columns:9rem 1fr;gap:4px 10px;font-size:.92rem;margin:0}
dl.cold dt{color:var(--mut)}dl.cold dd{margin:0}
@media(max-width:560px){dl.cold{grid-template-columns:1fr}}
.act{margin:3px 0 0;font-size:.9rem}
.act .mut{margin-right:3px}
.q.task .qq{font-weight:600}
h3.grp{font-size:1rem;margin:1.4rem 0 .5rem;display:flex;flex-wrap:wrap;align-items:baseline;gap:4px 8px}
h3.grp .n{font-size:.8rem;font-weight:600;color:var(--mut)}
.legend{display:flex;flex-wrap:wrap;gap:4px 14px;align-items:baseline;margin:.2rem 0 .6rem;font-size:.88rem}
.item{--kc:var(--dec);background:var(--card);border:1px solid var(--line);border-left:6px solid var(--kc);border-radius:8px;padding:10px 14px;margin:0 0 14px}
.item.task{--kc:var(--tsk)}
.item.rec{--kc:var(--wait);border-left-style:dashed}
.item .ih{display:flex;flex-wrap:wrap;gap:4px 8px;align-items:baseline}
.item .ih .meta{margin-left:auto;font-size:.82rem;color:var(--mut)}
.kind{font-size:.72rem;font-weight:700;text-transform:uppercase;letter-spacing:.04em;color:var(--kc,var(--dec))}
.kind.decision{color:var(--dec)}.kind.task{color:var(--tsk)}.kind.rec{color:var(--wait)}.kind.appr{color:var(--rev)}
.item.appr{--kc:var(--rev)}.item.appr.stale{border-left-color:var(--bad)}.item.appr .miss{color:var(--wait);font-size:.9rem}
.tag.stale{background:var(--badbg);color:var(--bad)}.attn li{margin:3px 0}.attn code{font-size:.82rem}
.item .qq{font-weight:600;margin:3px 0}
.item details.brief{margin-top:6px}
.item .cf{display:flex;flex-wrap:wrap;justify-content:flex-end;align-items:center;gap:6px;border-top:1px solid var(--line);margin-top:10px;padding-top:8px}
.item .cf .lab{margin-right:auto;font-size:.78rem;color:var(--mut)}
.item .cf code.reply{border-color:var(--kc);color:var(--kc);font-weight:600;padding:1px 9px}
.q dl,.qb dl,.item dl{display:grid;grid-template-columns:8.5rem 1fr;gap:1px 8px;margin:3px 0 0;font-size:.9rem}
.q dt,.qb dt,.item dt{color:var(--mut)}.q dd,.qb dd,.item dd{margin:0}
@media(max-width:560px){.q dl,.qb dl,.item dl{grid-template-columns:1fr}.q dt,.qb dt,.item dt{margin-top:3px}}
table.t{border-collapse:collapse;width:100%;font-size:.88rem;background:var(--card);border:1px solid var(--line);border-radius:8px;overflow:hidden}
table.t th,table.t td{padding:6px 9px;border-bottom:1px solid var(--line);text-align:left;vertical-align:top}
table.t th{font-size:.76rem;color:var(--mut);background:var(--chip);font-weight:600}
table.t tr:last-child td{border-bottom:none}
.scroll{overflow-x:auto}
.row{display:flex;flex-wrap:wrap;gap:3px 10px;align-items:baseline;padding:6px 10px;border-bottom:1px solid var(--line)}
.rows{background:var(--card);border:1px solid var(--line);border-radius:8px;overflow:hidden}
.rows .row:last-child{border-bottom:none}
.row .ttl{flex:1 1 280px;min-width:0}
.row .meta{color:var(--mut);font-size:.82rem}
.chips{display:flex;flex-wrap:wrap;gap:6px;margin:.4rem 0 .8rem}
.chip{border:1px solid var(--line);background:var(--card);color:var(--fg);padding:2px 10px;border-radius:14px;font-size:.82rem;cursor:pointer;text-decoration:none}
.chip.on{background:var(--revbg);color:var(--rev);border-color:var(--rev)}
.chip .c{color:var(--mut);margin-left:4px}
.warn{background:var(--waitbg);color:var(--wait);border-radius:6px;padding:6px 10px;margin:8px 0;font-size:.88rem}
.warn.bad{background:var(--badbg);color:var(--bad)}
.dec{padding:7px 0;border-bottom:1px solid var(--line)}
.dec:last-child{border-bottom:none}
.dec .d{color:var(--mut);font-size:.8rem;margin-right:8px;white-space:nowrap}
.dec .why{color:var(--mut);font-size:.88rem;margin-top:1px}
.dec .why b{font-weight:600}
ul.tree,ul.tree ul{list-style:none;margin:0;padding-left:20px;border-left:1px solid var(--line)}
ul.tree{padding-left:0;border-left:none}
ul.tree li{margin:3px 0;padding-left:6px}
.day{font-weight:600;font-size:.85rem;color:var(--mut);margin:14px 0 2px}
.ev{display:flex;gap:8px;align-items:baseline;padding:2px 0;font-size:.9rem}
.ev .tm{flex:0 0 2.6rem;color:var(--mut);font-size:.78rem}
.ev .k{flex:0 0 4.6rem;font-size:.72rem;text-transform:uppercase;letter-spacing:.03em;color:var(--mut)}
.ev.hide{display:none}
.bar{height:8px;background:var(--chip);border-radius:4px;overflow:hidden;margin:4px 0 8px;max-width:420px}
.bar i{display:block;height:100%;background:#2e9e44}
details>summary{cursor:pointer;color:var(--mut);margin:6px 0}
.foot{margin-top:2.2rem;color:var(--mut);font-size:.8rem}
"""

COPY_JS = """
<script>
document.querySelectorAll('code.reply').forEach(function(c){
  c.title='Click to copy';
  c.addEventListener('click',function(){
    var t=c.textContent;
    if(navigator.clipboard){navigator.clipboard.writeText(t);}
    c.classList.add('copied');setTimeout(function(){c.classList.remove('copied');},900);
  });
});
document.querySelectorAll('button.cp').forEach(function(b){
  b.addEventListener('click',function(){
    var t=b.getAttribute('data-prompt');
    if(navigator.clipboard){navigator.clipboard.writeText(t);}
    b.classList.add('copied');setTimeout(function(){b.classList.remove('copied');},900);
  });
});
</script>
"""

FILTER_JS = """
<script>
(function(){
  var state={comp:'',kind:''};
  function apply(){
    document.querySelectorAll('[data-f]').forEach(function(el){
      var c=el.getAttribute('data-comps')||'', k=el.getAttribute('data-kind')||'';
      var ok=(!state.comp||c.indexOf(' '+state.comp+' ')>=0)&&(!state.kind||k===state.kind);
      el.classList.toggle('hide',!ok); el.hidden=!ok;
    });
    document.querySelectorAll('.day').forEach(function(d){
      var n=d.nextElementSibling,vis=false;
      while(n&&!n.classList.contains('day')){if(!n.hidden)vis=true;n=n.nextElementSibling;}
      d.hidden=!vis;
    });
  }
  document.querySelectorAll('.chip[data-set]').forEach(function(b){
    b.addEventListener('click',function(e){
      e.preventDefault();
      var key=b.getAttribute('data-set'),val=b.getAttribute('data-val');
      state[key]=(state[key]===val)?'':val;
      document.querySelectorAll('.chip[data-set="'+key+'"]').forEach(function(x){
        x.classList.toggle('on',x.getAttribute('data-val')===state[key]&&state[key]!=='');});
      apply();
    });
  });
})();
</script>
"""


def esc(text: object) -> str:
    return html.escape(str(text), quote=True)


# ---------------------------------------------------------------------------
# Data
# ---------------------------------------------------------------------------


@dataclass
class Item:
    kind: str  # "issue" or "pr"
    number: int
    repo: str
    parent: str = ""  # "issue:355" within the thread
    note: str = ""
    ignore: bool = False  # an open PR that needs no review task (the build does not ask for one)
    gh: dict = field(default_factory=dict)

    @property
    def key(self) -> str:
        return f"{self.kind}:{self.number}"

    @property
    def url(self) -> str:
        return f"https://github.com/{self.repo}/{'pull' if self.kind == 'pr' else 'issues'}/{self.number}"

    @property
    def label(self) -> str:
        prefix = "" if self.repo == DEFAULT_REPO else self.repo.split("/")[-1]
        return f"{prefix}#{self.number}"

    @property
    def title(self) -> str:
        return self.gh.get("title") or "(not loaded from GitHub)"

    @property
    def state(self) -> str:
        """open, draft, merged, closed, or unknown."""
        g = self.gh
        if not g:
            return "unknown"
        if self.kind == "pr":
            if g.get("merged"):
                return "merged"
            if g.get("state") == "OPEN":
                return "draft" if g.get("isDraft") else "open"
            return "closed"
        return "open" if g.get("state") == "OPEN" else "closed"

    @property
    def is_open(self) -> bool:
        return self.state in {"open", "draft"}

    @property
    def done_at(self) -> str:
        return self.gh.get("mergedAt") or self.gh.get("closedAt") or ""


@dataclass
class Thread:
    slug: str
    title: str
    summary: str
    components: list[str]
    type: str
    release: str
    items: list[Item]
    reports: list[str]
    parent: str
    related: list[str]
    status_override: str
    updated: str
    decisions: list[dict]
    pending: list[dict]
    notes: list[dict]
    tasks: list[dict]
    tasks_as_of: str
    cold: dict
    priority: int | None
    after: str
    approvals: list[dict] = field(default_factory=list)
    # derived
    status: str = "open"
    warnings: list[str] = field(default_factory=list)
    approved: list[dict] = field(default_factory=list)  # live approvals (not done), see settle()
    merged_notes: dict[str, str] = field(default_factory=dict)  # tasks answered before approvals existed whose PR is merged
    closed: list[dict] = field(default_factory=list)  # approvals recorded as done and items closed by a merged PR

    def item(self, key: str) -> Item | None:
        return next((i for i in self.items if i.key == key), None)

    @property
    def open_prs(self) -> list[Item]:
        return [i for i in self.items if i.kind == "pr" and i.is_open]

    @property
    def open_issues(self) -> list[Item]:
        return [i for i in self.items if i.kind == "issue" and i.is_open]


def _norm_date(value: object) -> str:
    if isinstance(value, (date, datetime)):
        return value.strftime("%Y-%m-%d")
    return str(value or "")


def _stamp_text(value: object) -> str:
    if isinstance(value, datetime):
        return value.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ") if value.tzinfo else value.strftime("%Y-%m-%dT%H:%M:%SZ")
    return str(value or "")


def parse_stamp(value: object) -> datetime | None:
    """An ISO date or time (``Z`` allowed) as an aware UTC datetime; None when empty or unreadable."""
    text = _stamp_text(value)
    if not text:
        return None
    try:
        got = datetime.fromisoformat(text.replace("Z", "+00:00") if "T" in text else text + "T00:00:00+00:00")
    except ValueError:
        return None
    return got if got.tzinfo else got.replace(tzinfo=timezone.utc)


def clock() -> datetime:
    """Now (UTC); ``THREADS_NOW`` replaces it."""
    return parse_stamp(os.environ.get("THREADS_NOW", "")) or datetime.now(timezone.utc)


def ago(hours: float) -> str:
    if hours < 1:
        return "under 1 h"
    return f"{int(hours)} h" if hours < 48 else f"{int(hours // 24)} d"


def load_threads(root: Path) -> list[Thread]:
    threads = []
    for path in sorted((root / "threads").glob("*/thread.toml")):
        slug = path.parent.name
        with path.open("rb") as handle:
            raw = tomllib.load(handle)
        items = []
        for entry in raw.get("items", []):
            kind = "pr" if "pr" in entry else "issue"
            if kind == "issue" and entry.get("issue") in EXCLUDED_ISSUES and not entry.get("repo"):
                continue
            items.append(
                Item(
                    kind=kind,
                    number=int(entry[kind]),
                    repo=entry.get("repo", DEFAULT_REPO),
                    parent=entry.get("parent", ""),
                    note=entry.get("note", ""),
                    ignore=entry.get("ignore") is True,
                )
            )
        t = Thread(
            slug=slug,
            title=raw["title"],
            summary=raw.get("summary", ""),
            components=list(raw.get("components", [])),
            type=raw.get("type", "feature"),
            release=raw.get("release", "unassigned"),
            items=items,
            reports=list(raw.get("reports", [])),
            parent=raw.get("parent", ""),
            related=list(raw.get("related", [])),
            status_override=raw.get("status", ""),
            updated=_norm_date(raw.get("updated", "")),
            decisions=[{**d, "date": _norm_date(d.get("date", ""))} for d in raw.get("decisions", [])],
            pending=[{**p, "asked": _norm_date(p.get("asked", ""))} for p in raw.get("pending", [])],
            notes=[{**n, "date": _norm_date(n.get("date", ""))} for n in raw.get("timeline", [])],
            tasks=list(raw.get("tasks", [])),
            tasks_as_of=_norm_date(raw.get("tasks_as_of", "")),
            cold=dict(raw.get("cold", {})),
            priority=raw.get("priority") if isinstance(raw.get("priority"), int) else None,
            after=str(raw.get("after", "")),
            approvals=[{**a, "approved": _stamp_text(a.get("approved", ""))} for a in raw.get("approvals", [])],
        )
        if "priority" in raw and t.priority is None:
            t.warnings.append("priority must be an integer (lower comes first)")
        if slug in RESERVED:
            t.warnings.append(f"slug {slug!r} is reserved")
        hits = sorted({m.group(0).lower() for m in LOCAL_RE.finditer(path.read_text(encoding="utf-8"))})
        if hits:
            t.warnings.append(f"the thread file mentions {', '.join(hits)}: point to a repository source instead")
        for comp in t.components:
            if comp not in COMPONENTS:
                t.warnings.append(f"unknown component {comp!r}")
        if t.type not in TYPES:
            t.warnings.append(f"unknown type {t.type!r}")
        if t.release not in RELEASES:
            t.warnings.append(f"unknown release {t.release!r}")
        threads.append(t)
    return threads


# ---------------------------------------------------------------------------
# GitHub
# ---------------------------------------------------------------------------

_PR_FIELDS = """title state isDraft merged createdAt closedAt mergedAt updatedAt
  additions deletions changedFiles baseRefName headRefName
  commits(last:1){nodes{commit{committedDate statusCheckRollup{state}}}}"""
_ITEM_FIELDS = "__typename ... on Issue { title state createdAt closedAt updatedAt } ... on PullRequest { " + _PR_FIELDS + " }"


def _graphql(owner: str, name: str, numbers: list[int], open_prs: bool, open_issues: bool = False) -> dict:
    parts = [f"n{n}: issueOrPullRequest(number: {n}) {{ {_ITEM_FIELDS} }}" for n in sorted(set(numbers))]
    if open_prs:
        parts.append(
            "openprs: pullRequests(states: OPEN, first: 60, orderBy:{field:CREATED_AT, direction:DESC}) "
            "{ nodes { number " + _PR_FIELDS + " closingIssuesReferences(first:5){nodes{number}} } }"
        )
    if open_issues:  # no bodies: they can contain anything
        parts.append(
            "openissues: issues(states: OPEN, first: 100, orderBy:{field:CREATED_AT, direction:DESC}) "
            "{ nodes { number title createdAt url labels(first:8){nodes{name}} } }"
        )
    query = f'query {{ repository(owner: "{owner}", name: "{name}") {{ {" ".join(parts)} }} }}'
    proc = subprocess.run(  # noqa: S603
        ["gh", "api", "graphql", "-f", f"query={query}"],  # noqa: S607
        capture_output=True,
        text=True,
        timeout=60,
        check=False,
    )
    if proc.returncode != 0:
        raise RuntimeError("gh api graphql failed")
    return json.loads(proc.stdout)["data"]["repository"]


def issue_numbers(raw: str) -> list[int]:
    """Issue numbers of a report's ``issue`` field: ``135, 272``, ``#385`` or ``74 75``; other tokens are ignored."""
    return [int(t.lstrip("#")) for t in raw.replace(",", " ").split() if t.lstrip("#").isdigit()]


def report_issues(reports: dict[str, dict]) -> dict[str, list[int]]:
    """Issues named by explorations and proposals of the main repository (a page of another repository is skipped)."""
    out = {}
    for slug, d in reports.items():
        m = re.match(r"https?://github\.com/([\w.-]+/[\w.-]+)/", d.get("url", ""))
        if m and m.group(1) != DEFAULT_REPO:
            continue
        kind = d.get("kind", "").lower() or ("pr" if d.get("pr") else "exploration")
        if kind in {"exploration", "proposal"} and issue_numbers(d.get("issue", "")):
            out[slug] = issue_numbers(d["issue"])
    return out


def closable_reports(reports: dict[str, dict], gh: dict) -> list[tuple[str, list[tuple[int, str]]]]:
    """Explorations and proposals still ``open`` whose issues are all closed: ``(slug, [(issue, state)])``.
    An issue with no GitHub data counts as not closed. Nothing is changed."""
    items = gh.get(DEFAULT_REPO, {}).get("items", {})
    out = []
    for slug, numbers in sorted(report_issues(reports).items()):
        if (reports[slug].get("status", "") or "open").lower() != "open":
            continue
        states = [(n, (items.get(str(n)) or {}).get("state", "")) for n in numbers]
        if states and all(state and state != "OPEN" for _, state in states):
            out.append((slug, states))
    return out


def closing_command(slug: str) -> str:
    return f"python3 scripts/build_visual_checks_index.py --root . --set-status {slug} led-to"


def fetch_github(threads: list[Thread], extra: list[int] | None = None) -> dict:
    """``{repo: {"items": {number: data}, "open_prs": [data]}}``; one GraphQL call per repository."""
    wanted: dict[str, list[int]] = {}
    for t in threads:
        for i in t.items:
            wanted.setdefault(i.repo, []).append(i.number)
    wanted.setdefault(DEFAULT_REPO, []).extend(extra or [])
    out: dict = {}
    for repo, numbers in wanted.items():
        owner, name = repo.split("/")
        data = _graphql(owner, name, numbers, open_prs=(repo == DEFAULT_REPO), open_issues=(repo == DEFAULT_REPO))
        out[repo] = {
            "items": {k[1:]: v for k, v in data.items() if re.fullmatch(r"n\d+", k) and v},
            "open_prs": (data.get("openprs") or {}).get("nodes", []),
            "open_issues": [
                {**n, "labels": [x["name"] for x in (n.get("labels") or {}).get("nodes", [])]}
                for n in (data.get("openissues") or {}).get("nodes", [])
                if n.get("number") not in EXCLUDED_ISSUES
            ],
        }
    return out


def attach_github(threads: list[Thread], gh: dict) -> None:
    for t in threads:
        for i in t.items:
            i.gh = gh.get(i.repo, {}).get("items", {}).get(str(i.number), {})


def _issue_state(root: Path) -> dict:
    path = root / "threads" / CLAIMS_FILE
    if not path.exists():
        return {}
    try:
        return tomllib.loads(path.read_text(encoding="utf-8"))
    except (OSError, tomllib.TOMLDecodeError):
        return {}


def load_deferred(root: Path) -> dict[int, str]:
    """``[[deferred]]`` blocks of ``threads/issues.toml``: issue number -> ``YYYY-MM-DD`` until which its finding is hidden."""
    return {
        int(d["issue"]): _norm_date(d.get("until", ""))
        for d in _issue_state(root).get("deferred", [])
        if isinstance(d.get("issue"), int) and d["issue"] not in EXCLUDED_ISSUES and d.get("until")
    }


def load_claims(root: Path) -> dict[int, dict]:
    """``threads/issues.toml``: one ``[[claims]]`` block per issue (``issue``, ``state``, ``by``, ``since``, ``what``)."""
    raw = _issue_state(root)
    return {
        int(c["issue"]): {k: str(c.get(k, "")) for k in ("state", "by", "since", "what")}
        for c in raw.get("claims", [])
        if isinstance(c.get("issue"), int) and c.get("state") in CLAIM_STATES and c["issue"] not in EXCLUDED_ISSUES
    }


def issue_rows(ctx: "Ctx") -> list[dict]:
    """The open issues of the main repository for the pane: no bodies, issues of EXCLUDED_ISSUES left out.

    state: in-progress (claimed), has-pr (an open PR closes it or is a child of its thread item), tracked (a thread item),
    untracked (in no thread)."""
    repo = ctx.gh.get(DEFAULT_REPO, {})
    prs = {}  # issue number -> open PR number
    for n in repo.get("open_prs", []):
        for ref in ((n.get("closingIssuesReferences") or {}).get("nodes") or []):
            prs.setdefault(ref.get("number"), n.get("number"))
    owner: dict[int, Thread] = {}
    for t in ctx.threads:
        for i in t.items:
            if i.kind == "issue" and i.repo == DEFAULT_REPO:
                owner.setdefault(i.number, t)
                for c in t.items:
                    if c.kind == "pr" and c.parent == i.key and c.is_open and c.repo == DEFAULT_REPO:
                        prs.setdefault(i.number, c.number)
    rows = []
    for n in repo.get("open_issues", []):
        num = n.get("number")
        if not isinstance(num, int) or num in EXCLUDED_ISSUES:
            continue
        t = owner.get(num)
        claim = ctx.claims.get(num)
        labels = [str(x) for x in n.get("labels", [])]
        if claim and claim["state"] in {"approved", "in-progress"}:
            state = "in-progress"
        elif prs.get(num):
            state = "has-pr"
        elif t is not None:
            state = "tracked"
        else:
            state = "untracked"
        created = parse_stamp(n.get("createdAt", ""))
        comp = (t.components[0] if t is not None and t.components else "") or next((x for x in labels if x in COMPONENTS), "") or "other"
        rows.append(
            {
                "number": num,
                "title": str(n.get("title", "")),
                "labels": labels,
                "created": created.strftime("%Y-%m-%d") if created else "",
                "url": f"https://github.com/{DEFAULT_REPO}/issues/{num}",
                "thread": t.slug if t is not None else "",
                "thread_url": f"{PAGES_URL}threads/{t.slug}/" if t is not None else "",
                "component": comp,
                "state": state,
                "pr": prs.get(num),
                "claim": claim,
                "deferred_until": ctx.deferred.get(num, "") if ctx.deferred.get(num, "") > ctx.now.date().isoformat() else "",
                "age_days": max(0, (ctx.now - created).days) if created else 0,
            }
        )
    order = {"in-progress": 0, "has-pr": 1, "tracked": 2, "untracked": 3}
    rows.sort(key=lambda r: (order[r["state"]], -r["age_days"], r["number"]))
    return rows


def issue_attention(ctx: "Ctx") -> list[dict]:
    """An open issue with an open PR but no thread item; an issue in no thread for more than UNTRACKED_WARN_DAYS."""
    out = []
    for r in issue_rows(ctx):
        n = r["number"]
        base = {"id": f"issue:{n}", "thread": "", "scope": "issues", "issue": n}
        if r["pr"] and not r["thread"]:
            holder = next((t.slug for t in ctx.threads for i in t.items if i.kind == "pr" and i.repo == DEFAULT_REPO and i.number == r["pr"]), "")
            fix_cmd = f"python3 scripts/issues.py --track {n} --thread {holder or '<slug>'}"
            out.append({**base, "kind": "open-pr", "suggested_thread": holder, "fix": fix_cmd,
                        "text": f"issue #{n} has an open PR (#{r['pr']}) but is in no thread"})
        elif not r["thread"] and r["age_days"] > UNTRACKED_WARN_DAYS and not r["deferred_until"]:
            out.append({**base, "kind": "untracked", "suggested_thread": "",
                        "fix": f"python3 scripts/issues.py --track {n} --thread <slug> (or --defer {n}, or --close {n} --reason \"not planned\" --yes)",
                        "text": f"issue #{n} has been in no thread for {r['age_days']} days"})
    return out


def pr_ci(data: dict) -> str:
    nodes = (data.get("commits") or {}).get("nodes") or []
    rollup = ((nodes[0].get("commit") or {}).get("statusCheckRollup") or {}) if nodes else {}
    state = rollup.get("state", "")
    return {"SUCCESS": "pass", "FAILURE": "fail", "ERROR": "fail", "PENDING": "wait", "EXPECTED": "wait"}.get(state, "")


def last_commit(data: dict) -> str:
    nodes = (data.get("commits") or {}).get("nodes") or []
    return ((nodes[0].get("commit") or {}).get("committedDate") or "") if nodes else ""


# ---------------------------------------------------------------------------
# Reports
# ---------------------------------------------------------------------------


def read_report_meta(root: Path) -> tuple[dict[str, dict], dict[tuple[str, int], list[str]]]:
    """Frontmatter of every report (title, date, kind, pr, url) and the reports of each PR."""
    meta: dict[str, dict] = {}
    by_pr: dict[tuple[str, int], list[str]] = {}
    for summary in sorted(root.glob("*/summary.md")):
        slug = summary.parent.name
        with summary.open(encoding="utf-8") as handle:
            head = handle.read(3000)
        if not head.startswith("---"):
            continue
        block = head.split("---", 2)[1] if head.count("---") >= 2 else ""
        data = {}
        for line in block.splitlines():
            key, sep, value = line.partition(":")
            if sep and key.strip() in {"title", "date", "kind", "pr", "url", "status", "issue"}:
                data[key.strip()] = value.strip().strip("\"'")
        meta[slug] = data
        if data.get("pr", "").isdigit():
            m = re.match(r"https?://github\.com/([\w.-]+/[\w.-]+)/pull/", data.get("url", ""))
            repo = m.group(1) if m else DEFAULT_REPO
            by_pr.setdefault((repo, int(data["pr"])), []).append(slug)
    return meta, by_pr


# ---------------------------------------------------------------------------
# Derivation
# ---------------------------------------------------------------------------


def derive(threads: list[Thread], reports: dict[str, dict], by_pr: dict) -> None:
    by_slug = {t.slug: t for t in threads}
    for t in threads:
        for ref in [t.parent, *t.related]:
            if ref and ref not in by_slug:
                t.warnings.append(f"unknown thread {ref!r}")
        for slug in t.reports:
            if slug not in reports:
                t.warnings.append(f"unknown report {slug!r}")
        for i in t.items:
            if i.parent and t.item(i.parent) is None:
                t.warnings.append(f"parent {i.parent!r} of {i.key} is not an item of this thread")
        for p in t.pending:
            ref = p.get("ref", "")
            item = t.item(ref)
            if not ID_RE.match(str(p.get("id", ""))):
                t.warnings.append(f"pending entry {p.get('id')!r}: the id must look like D-1 (question) or T-1 (task)")
            if ref and item is None:
                t.warnings.append(f"pending {p.get('id')}: ref {ref!r} is not an item of this thread")
            elif item is not None and not item.is_open and item.state != "unknown":
                p["_closed"] = item.state
            if re.search(r"\bTODO\b", str(p.get("brief", ""))):
                t.warnings.append(f"pending {p.get('id')}: the brief still has TODO placeholders; fill them in before the reviewer reads it")
            if not str(p.get("brief", "")).strip():
                t.warnings.append(f"pending {p.get('id')}: no action brief; a person or agent with no other context cannot act on it")
            if "owner" in p:
                t.warnings.append(f"pending {p.get('id')}: owner is no longer used; put who does what into the brief")
            if p.get("after") and not ID_RE.match(str(p["after"])) and p["after"] not in by_slug:
                t.warnings.append(f"pending {p.get('id')}: after={p['after']!r} is not an id or a thread slug")
        if t.after and not ID_RE.match(t.after) and t.after not in by_slug:
            t.warnings.append(f"after={t.after!r} is not an id or a thread slug")
        for d in t.decisions:
            if d.get("status", "decided") not in DECISION_STATUS:
                t.warnings.append(f"decision of {d.get('date')}: unknown status {d.get('status')!r}")
            if d.get("id") and not ID_RE.match(str(d["id"])):
                t.warnings.append(f"decision {d['id']!r}: the id must look like D-1 or T-1")
        if (t.pending or t.open_prs or t.open_issues) and not t.cold:
            t.warnings.append("no [cold] section: add 'Picking this up cold' (done, next, reproduce, risks)")
        live = t.pending
        if t.status_override in {"hold", "done"}:
            t.status = t.status_override
        elif live:
            t.status = "waiting"
        elif t.open_prs:
            t.status = "review"
        elif t.open_issues or any(not k.get("done") for k in t.tasks):
            t.status = "open"
        else:
            t.status = "done"


def pr_item(t: Thread, entry: dict) -> Item | None:
    """The pull request a task is about, when the thread can verify it: ``ref = "pr:N"``, else the first ``PR N`` of the
    task text, in both cases only an item of the thread. Only tasks (``T-n``) have one."""
    if not str(entry.get("id", "")).startswith("T-"):
        return None
    item = t.item(str(entry.get("ref", "")))
    if item is not None and item.kind == "pr":
        return item
    m = re.search(r"\bPR #?(\d+)", str(entry.get("task") or entry.get("title") or ""))
    return next((i for i in t.items if i.kind == "pr" and m and i.number == int(m.group(1))), None)


def has_review_task(t: Thread, item: Item) -> bool:
    """Whether the thread has a task (open, approved, done, or answered before approvals existed) about the PR ``item``."""
    for p in t.pending:
        if str(p.get("id", "")).startswith("T-") and pr_item(t, p) is item:
            return True
    for a in t.approvals:
        if str(a.get("id", "")).startswith("T-") and (a.get("pr") == item.key or pr_item(t, a) is item):
            return True
    for n in t.notes:
        m = re.match(r"^(T-\d+) done \([^)]*\): (.*)$", str(n.get("text", "")), re.DOTALL)
        if m and pr_item(t, {"id": m.group(1), "task": m.group(2), "ref": n.get("link", "")}) is item:
            return True
    return False


def settle(threads: list[Thread], now: datetime) -> None:
    """Derive what GitHub and the clock say about answered items; nothing is written to a file.

    - an open task whose pull request is merged is closed (it leaves ``pending``);
    - an approval is live (``t.approved``) until it is recorded done or its pull request is merged (``t.closed``);
    - a live approval gets its age, stale flag and what is missing. Missing data never closes anything.
    """
    for t in threads:
        keep = []
        t.closed = []
        t.merged_notes = {}
        for n in t.notes:  # a task answered in the old format: its timeline note names the task text
            m = re.match(r"^(T-\d+) done \([^)]*\): (.*)$", str(n.get("text", "")), re.DOTALL)
            if m:
                item = pr_item(t, {"id": m.group(1), "task": m.group(2), "ref": n.get("link", "")})
                if item is not None and item.state == "merged":
                    t.merged_notes[m.group(1)] = f"PR {item.number} merged"
        for p in t.pending:
            item = pr_item(t, p)
            if item is not None and item.state == "merged":
                t.closed.append({"id": str(p.get("id", "")), "title": str(p.get("task", "")), "by_github": item, "stamp": item.done_at})
            else:
                keep.append(p)
        t.pending = keep
        t.approved = []
        for a in t.approvals:
            pid = str(a.get("id", ""))
            item = t.item(str(a["pr"])) if a.get("pr") else None
            state = str(a.get("state", "approved"))
            if state == "done":
                t.closed.append({**a, "id": pid, "stamp": _stamp_text(a.get("acted", ""))})
                continue
            if item is not None and item.state == "merged":
                t.closed.append({**a, "id": pid, "by_github": item, "stamp": item.done_at})
                continue
            since = parse_stamp(a.get("started") if state == "in-progress" else a.get("approved")) or now
            hours = max(0.0, (now - since).total_seconds() / 3600)
            problem = ""
            if item is None:
                missing = ("in progress, not yet recorded as done" if state == "in-progress" else "no action recorded") + (
                    "" if not a.get("pr") else f" ({a['pr']} is not an item of the thread)"
                )
                if not a.get("pr") and pid.startswith("T-"):
                    missing += "; no verifiable link, so only `--acted` closes it"
            elif item.state == "closed":
                missing, problem = f"PR {item.number} closed, not merged", "pr-closed"
            elif item.state == "unknown":
                missing = f"PR {item.number} state unknown (GitHub data not available)"
            else:
                missing = f"PR {item.number} not merged"
            t.approved.append(
                {
                    **a,
                    "id": pid,
                    "kind": "task" if pid.startswith("T-") else "question",
                    "state": state,
                    "item": item,
                    "since": since.strftime("%Y-%m-%dT%H:%M:%SZ"),
                    "age_h": hours,
                    "stale": hours > STALE_HOURS,
                    "missing": missing,
                    "problem": problem,
                }
            )
        t.approved.sort(key=lambda a: (not a["stale"], a.get("approved", ""), a["id"]))


def attention(threads: list[Thread], now: datetime) -> list[dict]:
    """Every out-of-sync state the build can see, each with the command that fixes it: ``[{id, thread, text, fix}]``.

    Stale approvals, pull requests closed without a merge, and questions open longer than ``OPEN_WARN_DAYS``."""
    out: list[dict] = []
    for t in threads:
        for i in t.items:
            # an open PR needs a review task; a PR whose state is unknown is not flagged (fail closed)
            if i.kind == "pr" and i.state in {"open", "draft"} and not i.ignore and not has_review_task(t, i):
                out.append({"id": i.key, "thread": t.slug, "text": f"PR {i.number} of {t.slug} has no review task",
                            "fix": f'python3 scripts/answer.py --add-task pr:{i.number}   (or `ignore = true` on the item in threads/{t.slug}/thread.toml)'})
        for a in t.approved:
            pid = a["id"]
            if a["problem"] == "pr-closed":
                out.append({"id": pid, "thread": t.slug, "text": f"{pid}: {a['missing']} (approved {ago(a['age_h'])} ago)",
                            "fix": f'python3 scripts/answer.py --withdraw {pid} "PR closed, not merged"'})
            elif a["stale"] and a["state"] == "in-progress":
                out.append({"id": pid, "thread": t.slug, "text": f"{pid}: in progress by {a.get('started_by', '?')} for {ago(a['age_h'])} without a result",
                            "fix": f"python3 scripts/answer.py --release {pid}"})
            elif a["stale"]:
                out.append({"id": pid, "thread": t.slug, "text": f"{pid}: approved {ago(a['age_h'])} ago, not acted ({a['missing']})",
                            "fix": f'python3 scripts/answer.py --acted {pid} "what was done"'})
        for p in t.pending:
            pid = str(p.get("id", ""))
            item = pr_item(t, p)
            if item is not None and item.state == "closed":
                out.append({"id": pid, "thread": t.slug, "text": f"{pid}: PR {item.number} closed, not merged",
                            "fix": f"remove {pid} from threads/{t.slug}/thread.toml or point it at the new PR (ref = \"pr:N\")"})
            elif p.get("asked") and not p.get("_blocked") and age_days(p["asked"], now) > OPEN_WARN_DAYS:
                out.append({"id": pid, "thread": t.slug, "text": f"{pid}: open for {age_days(p['asked'], now)} days",
                            "fix": f'python3 scripts/answer.py {pid} {"yes" if pid.startswith("D-") else p.get("reply", "done")} "comment"'})
    return out


def check_ids(threads: list[Thread]) -> None:
    """Ids are unique over all threads, pending and decided: an id is never reused."""
    seen: dict[str, str] = {}
    for t in threads:
        for where, entries in (("pending", t.pending), ("decisions", t.decisions), ("approvals", t.approvals)):
            for e in entries:
                i = str(e.get("id", ""))
                if not i:
                    continue
                if where == "approvals" and i.startswith("D-") and seen.get(i, "").endswith("/decisions"):
                    continue  # a decision and its approval share the id
                if i in seen:
                    t.warnings.append(f"id {i} is used twice ({seen[i]} and {t.slug}/{where}); ids are never reused")
                seen[i] = f"{t.slug}/{where}"
    pending_ids = {str(p.get("id")) for t in threads for p in t.pending} | {str(a.get("id")) for t in threads for a in t.approved}
    open_slugs = {t.slug for t in threads if t.pending or t.approved}
    for t in threads:
        if t.after and ID_RE.match(t.after) and t.after not in seen:
            t.warnings.append(f"after={t.after} is not a known id")
        for p in t.pending:
            if p.get("after") and ID_RE.match(str(p["after"])) and p["after"] not in seen:
                t.warnings.append(f"pending {p.get('id')}: after={p['after']} is not a known id")
            targets = [x for x in (p.get("after", ""), t.after) if x and x != t.slug]
            # what this item waits for: open items (by id) or threads with open items (by slug)
            p["_waits"] = [x for x in dict.fromkeys(targets) if x in pending_ids or x in open_slugs]
            # a task is blocked; a question can still be answered, its work starts later
            p["_blocked"] = str(p.get("id", "")).startswith("T-") and bool(p["_waits"])


def next_ids(threads: list[Thread]) -> tuple[str, str]:
    """The next free question id and task id."""
    top = {"D": 0, "T": 0}
    for t in threads:
        for e in (*t.pending, *t.decisions, *t.approvals, *t.closed):
            m = ID_RE.match(str(e.get("id", "")))
            if m:
                top[m.group(1)] = max(top[m.group(1)], int(m.group(2)))
    return f"D-{top['D'] + 1}", f"T-{top['T'] + 1}"


def reports_of(t: Thread, by_pr: dict) -> list[str]:
    out = list(t.reports)
    for i in t.items:
        if i.kind == "pr":
            for slug in by_pr.get((i.repo, i.number), []):
                if slug not in out:
                    out.append(slug)
    return out


def last_updated(t: Thread) -> str:
    dates = [t.updated, *(d["date"] for d in t.decisions), *(p["asked"] for p in t.pending), *(n["date"] for n in t.notes)]
    return max((d for d in dates if d), default="")


def github_activity(t: Thread, reports: dict, by_pr: dict, tz) -> tuple[str, str]:
    """Latest GitHub or report activity (date, what)."""
    best, what = "", ""
    for i in t.items:
        g = i.gh
        stamps = [g.get("createdAt"), g.get("closedAt"), g.get("mergedAt")]
        stamps.append(last_commit(g) if i.kind == "pr" else g.get("updatedAt"))
        for s in filter(None, stamps):
            day = fmt_dt(s, tz)[:10]
            if day > best:
                best, what = day, f"{i.label}"
    for slug in reports_of(t, by_pr):
        d = reports.get(slug, {}).get("date", "")[:10]
        if d > best:
            best, what = d, f"report {slug}"
    return best, what


def fmt_dt(stamp: str, tz) -> str:
    if not stamp:
        return ""
    return datetime.fromisoformat(stamp.replace("Z", "+00:00")).astimezone(tz).strftime("%Y-%m-%d %H:%M")


# ---------------------------------------------------------------------------
# HTML helpers
# ---------------------------------------------------------------------------


def scan_reports(root: Path) -> dict[str, list[str]]:
    """Report pages (summary.md) that mention a scratch directory or a local path."""
    out: dict[str, list[str]] = {}
    for summary in sorted(root.glob("*/summary.md")):
        hits = sorted({m.group(0).lower() for m in LOCAL_RE.finditer(summary.read_text(encoding="utf-8"))})
        if hits:
            out[summary.parent.name] = hits
    return out


class Ctx:
    def __init__(self, threads, reports, by_pr, gh, tz, now, root):
        self.threads = threads
        self.by_slug = {t.slug: t for t in threads}
        self.reports = reports
        self.by_pr = by_pr
        self.gh = gh
        self.tz = tz
        self.now = now
        self.root = root
        self.claims = load_claims(root)
        self.deferred = load_deferred(root)
        self.hygiene = scan_reports(root)

    def tag_linked(self, slug: str) -> bool:
        return any(i.kind == "pr" for t in self.threads for i in t.items if slug in self.by_pr.get((i.repo, i.number), []))


def page(title: str, body: str, depth: int, active: str = "", extra_js: str = "") -> str:
    r = "../" * depth
    nav = "".join(
        f'<a href="{r}threads/{href}" class="{"on" if href == active else ""}">{esc(label)}</a>' for href, label in VIEWS
    )
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>{esc(title)}</title><style>{CSS}</style></head><body>
<nav class="top"><span class="brand">Threads</span>{nav}<a class="all" href="{RULES_URL}">Working rules</a><a href="{r}index.html">All reports</a></nav>
<main>
{body}
</main>{extra_js}{COPY_JS}</body></html>
"""


def comp_tags(comps: list[str]) -> str:
    return "".join(f'<span class="tag" title="{esc(COMPONENTS.get(c, c))}">{esc(c)}</span>' for c in comps)


def comps_attr(comps: list[str]) -> str:
    return " " + " ".join(comps) + " "


def status_badge(status: str) -> str:
    return f'<span class="badge b-{status}">{esc(STATUS_LABEL[status])}</span>'


def state_badge(item: Item) -> str:
    s = item.state
    cls = {"merged": "done", "closed": "open" if item.kind == "pr" else "done", "open": "review", "draft": "open"}.get(s, "open")
    if item.kind == "issue" and s == "open":
        cls = "waiting"
    text = {"merged": "merged", "closed": "closed", "open": "open", "draft": "draft", "unknown": "?"}[s]
    return f'<span class="badge b-{cls}">{text}</span>'


def thread_link(t: Thread, depth: int) -> str:
    return f'<a href="{"../" * depth}threads/{esc(t.slug)}/index.html">{esc(t.title)}</a>'


def item_link(i: Item) -> str:
    return f'<a href="{esc(i.url)}">{esc(i.label)}</a>'


def report_link(slug: str, ctx: Ctx, depth: int, label: str = "") -> str:
    title = ctx.reports.get(slug, {}).get("title", slug)
    return f'<a href="{"../" * depth}{esc(slug)}/index.html" title="{esc(title)}">{esc(label or slug)}</a>'


def age_days(stamp: str, now: datetime) -> int:
    if not stamp:
        return 0
    s = stamp if "T" in stamp else stamp + "T00:00:00+00:00"
    return max(0, (now - datetime.fromisoformat(s.replace("Z", "+00:00"))).days)


def ref_link(t: Thread, ref: str) -> str:
    item = t.item(ref)
    if item is None:
        return esc(ref)
    return f"{item_link(item)} {state_badge(item)}"


def decision_link(link: str, ctx: Ctx, depth: int) -> str:
    """``pr:373``, ``issue:355``, ``report:slug`` or a URL."""
    if not link:
        return ""
    kind, _, rest = link.partition(":")
    if kind in {"pr", "issue"} and rest.isdigit():
        i = Item(kind, int(rest), DEFAULT_REPO)
        return f'<a href="{esc(i.url)}">{esc(i.label)}</a>'
    if kind == "report":
        return report_link(rest, ctx, depth, f"report {rest}")
    if link.startswith("https://"):
        return f'<a href="{esc(link)}">source</a>'
    return esc(link)


def age_text(days: int) -> str:
    return "today" if days == 0 else f"{days} d"


def id_tag(i: object) -> str:
    return f'<span class="tag id">{esc(i)}</span>' if i else ""


def prompt_for(t: Thread, p: dict, answer: str) -> str:
    """A ready-to-paste prompt for a fresh agent or session: rules, item, answer and brief."""
    what = p.get("task") or p.get("question", "")
    lines = [
        "You are picking up an open item of the carto-flow project. Nothing else is assumed to be known to you:",
        "the thread page, the linked pull requests, issues and reports are the source of truth.",
        f"Working rules (read first): {RULES_URL}",
        f"Thread page: {PAGES_URL}threads/{t.slug}/",
        f"Item {p.get('id', '')}: {what}",
        f"Answer of the reviewer: {answer}",
        "",
        "Action brief:",
        str(p.get("brief", "not recorded")).strip(),
        "",
        "When done, record the outcome in the thread file as the working rules describe (move the entry from "
        "[[pending]] to [[decisions]] with the same id). Do not merge anything.",
    ]
    return "\n".join(lines)


REPO_NAMES = {"carto-flow": DEFAULT_REPO, "carto-flow-dev": "bright-fakl/carto-flow-dev", "isotile": "bright-fakl/isotile"}
LABEL_RE = re.compile(r"^([A-Z][A-Za-z]*(?: [A-Za-z/()-]+){0,5}):(?:\s+(\S.*))?$")
LIST_RE = re.compile(r"^\s*(?:[-*]|\d+[.)])\s+(\S.*)$")
PATH_EXT = r"(?:py|md|toml|json|ipynb|ya?ml|html|tsx?|txt|png|csv|svg)"
INLINE_RE = re.compile(
    r"(?P<code>`[^`\n]+`)"
    r"|(?P<url>https?://[^\s<>\"')\]]+)"
    r"|(?P<qual>[\w.-]+/[\w.-]+#\d+)"
    r"|(?P<named>\b(?:carto-flow-dev|carto-flow|isotile) #\d+)"
    r"|(?P<prs>\bPRs? \d+(?:(?:,| and|, and) \d+)*)"
    r"|(?P<iss>\bissues? \d+(?:(?:,| and|, and) \d+)*)"
    r"|(?P<hash>(?<![\w/&])#\d+)"
    r"|(?P<path>(?<![\w/.-])(?:(?:src|tests|docs|scripts|threads|mods|benchmarks|notebooks|\.github)/[\w./-]*\w|[\w-]+(?:/[\w.-]+)*\." + PATH_EXT + r")\b)"
)


def _link(url: str, label: str) -> str:
    return f'<a href="{esc(url)}" rel="noopener">{esc(label)}</a>'


def inline_html(text: str, numbers: dict[int, str]) -> str:
    """Escaped inline text: code, URLs and references linked. ``numbers`` maps a number to the URL of the one item
    of the thread that has it; a bare number that is not an item of the thread is left as text (it may be a planned PR)."""

    def refs(chunk: str) -> str:
        return re.sub(r"\d+", lambda m: _link(numbers[int(m.group())], m.group()) if int(m.group()) in numbers else m.group(), chunk)

    out = []
    pos = 0
    for m in INLINE_RE.finditer(text):
        out.append(esc(text[pos : m.start()]))
        pos = m.end()
        kind, raw = m.lastgroup, m.group()
        if kind == "code":
            out.append(f"<code>{esc(raw[1:-1])}</code>")
        elif kind == "url":
            url = raw.rstrip(".,;:")
            out.append(_link(url, url) + esc(raw[len(url) :]))
        elif kind == "qual":
            repo, num = raw.split("#")
            out.append(_link(f"https://github.com/{repo}/issues/{num}", raw))
        elif kind == "named":
            name, num = raw.split(" #")
            out.append(_link(f"https://github.com/{REPO_NAMES[name]}/issues/{num}", raw))
        elif kind in {"prs", "iss"}:
            word, _, rest = raw.partition(" ")
            out.append(esc(word + " ") + re.sub(r"\d+", lambda n: _link(numbers[int(n.group())], n.group()) if int(n.group()) in numbers else n.group(), rest))
        elif kind == "hash":
            n = int(raw[1:])
            out.append(_link(numbers[n], raw) if n in numbers else esc(raw))
        else:
            out.append(f"<code>{esc(raw)}</code>")
    out.append(esc(text[pos:]))
    return "".join(out)


def brief_structured(t: Thread, brief: str) -> str | None:
    """The brief as labeled rows, paragraphs and lists; None when it has no such structure (shown as plain text)."""
    by_number: dict[int, list[str]] = {}
    for i in t.items:
        by_number.setdefault(i.number, []).append(i.url)
    numbers = {n: urls[0] for n, urls in by_number.items() if len(set(urls)) == 1}
    inl = lambda x: inline_html(x, numbers)  # noqa: E731
    blocks_out: list[str] = []
    rows: list[list] = []  # [label, [paragraph lines], list-kind or "", [items]]
    structured = False

    def flush_rows() -> None:
        if not rows:
            return
        cells = []
        for label, texts, kind, items in rows:
            body = "<br>".join(inl(x) for x in texts)
            if items:
                tag = "ol" if kind == "ol" else "ul"
                body += f"<{tag}>" + "".join(f"<li>{inl(x)}</li>" for x in items) + f"</{tag}>"
            cells.append(f"<dt>{esc(label)}</dt><dd>{body}</dd>")
        blocks_out.append(f'<dl>{"".join(cells)}</dl>')
        rows.clear()

    def flush_list(items: list[str], kind: str) -> None:
        if items:
            tag = "ol" if kind == "ol" else "ul"
            blocks_out.append(f"<{tag}>" + "".join(f"<li>{inl(x)}</li>" for x in items) + f"</{tag}>")

    for para in re.split(r"\n\s*\n", brief):
        loose: list[str] = []
        items: list[str] = []
        kind = ""
        mine = 0  # rows started in this paragraph: only they take list items and continuation lines
        for line in para.split("\n"):
            if not line.strip():
                continue
            lm, mm = LIST_RE.match(line), LABEL_RE.match(line.strip())
            if lm:
                structured = True
                kind = "ol" if re.match(r"^\s*\d", line) else "ul"
                if mine and not items:
                    rows[-1][2] = kind
                if mine:
                    rows[-1][3].append(lm.group(1))
                else:
                    items.append(lm.group(1))
            elif mm:
                structured = True
                flush_list(items, kind)
                items = []
                rows.append([mm.group(1), [mm.group(2)] if mm.group(2) else [], "", []])
                mine += 1
            elif mine and not rows[-1][3]:
                rows[-1][1].append(line.strip())
            else:
                loose.append(line.strip())
        flush_list(items, kind)
        if loose:
            flush_rows()
            blocks_out.append("<p>" + "<br>".join(inl(x) for x in loose) + "</p>")
        if not rows:
            continue
    flush_rows()
    return f'<div class="bf">{"".join(blocks_out)}</div>' if structured else None


def brief_html(t: Thread, p: dict) -> str:
    brief = str(p.get("brief", "")).strip()
    if not brief:
        return '<div class="warn bad">No action brief recorded for this item.</div>'
    if str(p.get("id", "")).startswith("T-"):
        answers = [(f"Copy prompt ({p.get('reply', 'done')})", f"{p.get('id')} {p.get('reply', 'done')}")]
    else:
        answers = [("Copy prompt (yes)", f"{p.get('id')} yes"), ("Copy prompt (no)", f"{p.get('id')} no, <comment>")]
    btns = "".join(f'<button type="button" class="cp" data-prompt="{esc(prompt_for(t, p, a))}">{esc(lab)}</button>' for lab, a in answers)
    return (
        f'<details class="brief"><summary>Action brief</summary>{brief_structured(t, brief) or f'<pre class="brief">{esc(brief)}</pre>'}'
        f'<div class="small">{btns}<span class="mut">copies a prompt for a fresh agent or session: rules link, item, answer and brief</span></div></details>'
    )


def reply_codes(p: dict) -> str:
    """The copyable one-line replies of a pending entry."""
    i = esc(p.get("id", ""))
    if str(p.get("id", "")).startswith("T-"):
        return f'<code class="reply">{i} {esc(p.get("reply", "done"))}</code>'
    return f'<code class="reply">{i} yes</code> <code class="reply">{i} no, &lt;comment&gt;</code>'


def ci_text(g: dict) -> str:
    ci = pr_ci(g)
    return f'<span class="ci {ci}"></span>' + {"pass": "CI passing", "fail": "CI failing", "wait": "CI running"}.get(ci, "no CI result")


def kind_rank(entry: dict) -> int:
    return {"decision": 0, "rec": 1, "task": 2}[entry["kind"]]


def open_entries(ctx: Ctx) -> list[dict]:
    """Every open item in the one display order (see ORDER_RULE). ``rank`` is the position in the whole list,
    ``unblocks`` the number of open items that depend on an item, directly or indirectly (``after``)."""
    entries = []
    for t in ctx.threads:
        comps = t.components or ["other"]
        for p in t.pending:
            pid = str(p.get("id", ""))
            entries.append({"t": t, "p": p, "id": pid, "kind": "task" if pid.startswith("T-") else "decision",
                            "blocked": bool(p.get("_blocked")), "waits": list(p.get("_waits", [])),
                            "asked": _norm_date(p.get("asked", "")), "component": comps[0], "components": comps})
        for d in t.decisions:
            if d.get("status") == "recommended":
                entries.append({"t": t, "p": d, "id": str(d.get("id", "")), "kind": "rec", "blocked": False, "waits": [],
                                "asked": _norm_date(d.get("date", "")), "component": comps[0], "components": comps})
    # dependency graph over the open items: target -> items that wait for it
    by_id = {e["id"]: e for e in entries if e["id"]}
    dependents: dict[int, list[dict]] = {id(e): [] for e in entries}
    for e in entries:
        for target in e["waits"]:
            targets = [by_id[target]] if target in by_id else [x for x in entries if x["t"].slug == target]
            for x in targets:
                if x is not e:
                    dependents[id(x)].append(e)

    def closure(e: dict) -> dict[int, dict]:
        """The items that wait for ``e``, directly or indirectly, nearest first (insertion order)."""
        seen: dict[int, dict] = {}
        level = list(dependents[id(e)])
        direct = True
        while level:
            nxt: list[dict] = []
            for x in level:
                if id(x) not in seen and x is not e:
                    seen[id(x)] = x
                    x.setdefault("_direct_of", set())
                    if direct:
                        x["_direct_of"].add(id(e))
                    nxt.extend(dependents[id(x)])
            level, direct = nxt, False
        return seen

    def label(x: dict) -> str:
        p = x["p"]
        return str(p.get("task") or p.get("question") or p.get("text") or "")

    def unblocked_list(e: dict, reach: dict[int, dict]) -> list[dict]:
        """``{id, title, direct}`` per dependent, nearest first; the items of a thread that waits as a whole are one entry."""
        out: list[dict] = []
        seen_threads: set[str] = set()
        for x in reach.values():
            direct = id(e) in x["_direct_of"]
            t = x["t"]
            if t.after and t.after in x["waits"] and t is not e["t"]:
                if t.slug not in seen_threads:
                    seen_threads.add(t.slug)
                    out.append({"id": t.slug, "title": t.title, "direct": direct, "thread": True})
            else:
                out.append({"id": x["id"], "title": label(x), "direct": direct})
        return out

    groups: dict[str, dict] = {}
    for e in entries:
        reach = closure(e)
        e["unblocks"] = len(reach)
        e["unblocks_ids"] = unblocked_list(e, reach)
        g = groups.setdefault(e["component"], {"items": [], "reach": {}, "priority": None})
        g["items"].append(e)
        g["reach"].update(reach)
        pr = e["t"].priority
        if pr is not None and (g["priority"] is None or pr < g["priority"]):
            g["priority"] = pr

    def group_key(name: str) -> tuple:
        g = groups[name]
        return (
            g["priority"] if g["priority"] is not None else float("inf"),
            all(e["blocked"] for e in g["items"]),
            -len(g["reach"]),
            min((e["asked"] for e in g["items"] if e["asked"]), default="9999-99-99"),
            name,
        )

    group_rank = {name: n for n, name in enumerate(sorted(groups, key=group_key))}

    def number(e: dict) -> int:
        m = ID_RE.match(e["id"])
        return int(m.group(2)) if m else 0

    entries.sort(key=lambda e: (group_rank[e["component"]], e["blocked"], kind_rank(e), e["asked"] or "9999-99-99", number(e)))
    for n, e in enumerate(entries, 1):
        e["rank"] = n
        e["group_size"] = len(groups[e["component"]]["items"])
    return entries


ORDER_RULE = (
    "Ordered by component (priority if set, then components with unblocked work, then those that unblock most items, then oldest); "
    "within a component decisions before tasks, blocked last, oldest first."
)


def legend_html() -> str:
    return (
        '<p class="legend"><span><span class="kind decision">Decision</span> answer yes or no</span>'
        '<span><span class="kind rec">Recommended</span> a decision proposed, not yet decided</span>'
        '<span><span class="kind task">Task</span> do it, then reply with its own word (merge, done)</span>'
        f'<span class="mut">{ORDER_RULE}</span></p>'
    )


KIND_LABEL = {"decision": "Decision", "rec": "Recommended", "task": "Task"}


def wait_tags(e: dict) -> str:
    return ", ".join(id_tag(x) if ID_RE.match(x) else esc(x) for x in e["waits"])


def card_html(e: dict, ctx: Ctx, depth: int, full: bool, show_thread: bool) -> str:
    """One open item as a card: kind label and id on top, the content, the reply buttons at the end."""
    t, p, kind = e["t"], e["p"], e["kind"]
    closed = p.get("_closed")
    flag = (
        f'<div class="warn bad">{esc(p.get("id", ""))}: {esc(p["ref"])} is {esc(closed)}: resolve this entry '
        "(move it to decisions) or remove it.</div>"
        if closed
        else ""
    )
    asked = f'asked {esc(e["asked"])} ({age_text(age_days(e["asked"], ctx.now))})' if e["asked"] else ""
    others = comp_tags(e["components"][1:])
    meta = ""
    if show_thread:
        meta = f'<span class="meta">{thread_link(t, depth)} {others}</span>'
    elif others:
        meta = f'<span class="meta">{others}</span>'
    ub = ""
    if e["unblocks"]:
        shown = ", ".join(x["id"] for x in e["unblocks_ids"])
        tip = "; ".join(f'{x["id"]}: {x["title"]}' for x in e["unblocks_ids"])
        ub = f'<span class="tag unb" title="{esc("Waits for this one, nearest first. " + tip)}">unblocks {esc(shown)}</span>'
    head = f'<div class="ih"><span class="kind {kind}">{KIND_LABEL[kind]}</span>{id_tag(e["id"])}{ub}{meta}</div>'
    if kind == "rec":
        body = (
            f'<div class="qq">{esc(p["text"])}</div>'
            f'<div class="small mut">{decision_link(p.get("link", ""), ctx, depth)} · recommended {esc(p["date"])}</div>'
        )
        codes = reply_codes(p) if p.get("id") else ""
        foot = f'<div class="cf"><span class="lab">Reply (click to copy)</span>{codes}</div>' if codes else ""
        return f'<div class="item rec" data-id="{esc(e["id"])}">{head}{body}{foot}</div>'
    if kind == "task":
        item = t.item(p.get("ref", ""))
        facts = []
        if item is not None and item.kind == "pr":
            facts.append(item_link(item) + " " + state_badge(item))
            if item.is_open:
                facts.append(ci_text(item.gh))
            facts.append(pr_report_links(item.repo, item.number, ctx, depth))
        elif item is not None:
            facts.append(ref_link(t, p.get("ref", "")))
        blocked = ""
        if p.get("_blocked"):
            blocked = f'<div class="small"><span class="badge b-hold">blocked</span> after {wait_tags(e)} is done</div>'
        elif p.get("after"):
            blocked = f'<div class="small mut">after {id_tag(p["after"])} (done)</div>'
        body = (
            f'<div class="qq">{esc(p.get("task", ""))}</div><div class="small">{" · ".join(facts)}</div>{blocked}'
            f'<div class="act"><span class="mut">Expected:</span> {esc(p.get("expect", ""))}</div>'
            + (f'<div class="act"><span class="mut">Then:</span> {esc(p["on_yes"])}</div>' if p.get("on_yes") else "")
        )
    else:
        default = p.get("default", "")
        about = ref_link(t, p.get("ref", ""))
        if e["waits"]:
            about += f' · <span class="mut">can be answered now; work starts after {wait_tags(e)}</span>'
        if full:
            dl = f'<dt>Recommendation</dt><dd>{esc(p.get("recommendation", "not recorded"))}</dd>'
            if p.get("on_yes"):
                dl += f'<dt>If yes</dt><dd>{esc(p["on_yes"])}</dd>'
            if p.get("on_no"):
                dl += f'<dt>If no</dt><dd>{esc(p["on_no"])}</dd>'
            if default:
                dl += f"<dt>If unanswered</dt><dd>{esc(default)}</dd>"
            dl += f"<dt>About</dt><dd>{about}</dd>"
            body = f'<div class="qq">{esc(p.get("question", ""))}</div><dl>{dl}</dl>'
        else:
            yes = f'<span class="mut">If yes:</span> {esc(p["on_yes"])}' if p.get("on_yes") else ""
            no = f' <span class="mut">If no:</span> {esc(p["on_no"])}' if p.get("on_no") else ""
            dflt = f' <span class="mut small">· if unanswered: {esc(default)}</span>' if default else ""
            body = (
                f'<div class="qq">{esc(p.get("question", ""))}</div>'
                f'<div class="rec"><span class="mut">Recommend:</span> {esc(p.get("short") or p.get("recommendation", "not recorded"))}{dflt}</div>'
                f'<div class="act">{yes}{no}</div><div class="small mut">{about}</div>'
            )
    lab = "reply (click to copy)"
    if kind == "task" and pr_item(t, p) is not None:
        lab = "review, then reply merge: an agent merges it and the card closes when GitHub shows it merged"
    foot = f'<div class="cf"><span class="lab">{asked}{" · " if asked else ""}{lab}</span>{reply_codes(p)}</div>'
    return f'<div class="item {kind}" data-id="{esc(e["id"])}">{head}{flag}{body}{brief_html(t, p)}{foot}</div>'


def approved_all(ctx: Ctx) -> list[dict]:
    """Live approvals of all threads, stale first, then oldest."""
    rows = [{**a, "t": t} for t in ctx.threads for a in t.approved]
    rows.sort(key=lambda a: (not a["stale"], a.get("approved", ""), a["id"]))
    return rows


def attention_all(ctx: Ctx) -> list[dict]:
    return [{**f, "scope": f.get("scope", "decisions")} for f in attention(ctx.threads, ctx.now)] + issue_attention(ctx)


STATE_LABEL = {"approved": "approved, waiting", "in-progress": "in progress"}


def approved_card(a: dict, ctx: Ctx, depth: int, show_thread: bool) -> str:
    t = a["t"]
    state = STATE_LABEL.get(a["state"], a["state"])
    stale = '<span class="tag stale" title="not finished within the stale limit">stale</span>' if a["stale"] else ""
    who = f" by {esc(a['started_by'])}" if a["state"] == "in-progress" and a.get("started_by") else ""
    meta = f'<span class="meta">{thread_link(t, depth)}</span>' if show_thread else ""
    item = a.get("item")
    link = f" · {item_link(item)} {state_badge(item)}" if item is not None else ""
    head = (
        f'<div class="ih"><span class="kind appr">Approved</span>{id_tag(a["id"])}<span class="tag rel">{esc(state)}{who}</span>{stale}'
        f'<span class="meta">{esc(a["verdict"])} {esc(ago(a["age_h"]))} ago{" · " if meta else ""}{meta}</span></div>'
    )
    comment = f'<div class="small"><span class="mut">Your comment:</span> {esc(a["comment"])}</div>' if a.get("comment") else ""
    note = f'<div class="small"><span class="mut">Note:</span> {esc(a["note"])}</div>' if a.get("note") else ""
    acted = f'<div class="small"><span class="mut">Acted:</span> {esc(a["acted_what"])}</div>' if a.get("acted_what") else ""
    done_cmd = f'python3 scripts/answer.py --acted {a["id"]} "what was done"'
    return (
        f'<div class="item appr{" stale" if a["stale"] else ""}" data-id="{esc(a["id"])}">{head}'
        f'<div class="qq">{esc(a.get("title", ""))}{link}</div>'
        f'<div class="act"><span class="mut">Action to take (recorded when approved):</span> {esc(a.get("action") or "see the thread file")}</div>'
        f'<div class="miss">Missing: {esc(a["missing"])}</div>{comment}{acted}{note}'
        f'<div class="cf"><span class="lab">when done</span><code class="reply">{esc(done_cmd)}</code></div></div>'
    )


def approved_section(ctx: Ctx, rows: list[dict], depth: int, show_thread: bool) -> str:
    if not rows:
        return ""
    cards = "".join(approved_card(a, ctx, depth, show_thread) for a in rows)
    return (
        f'<h2>Approved, waiting for action <span class="n">{len(rows)}</span></h2>'
        '<p class="small mut">Answered, not done. Each closes when its action is recorded (<code>answer.py --acted</code>), '
        "or, for a pull request task, when GitHub shows the PR merged. Stale after "
        f"{STALE_HOURS} hours.</p>{cards}"
    )


def attention_section(ctx: Ctx, depth: int = 1) -> str:
    found = attention_all(ctx)
    if not found:
        return ""
    lis = "".join(
        f'<li>{esc(f["text"])}<br><code class="reply">{esc(f["fix"])}</code></li>' for f in found
    )
    return f'<h2>Needs attention <span class="n">{len(found)}</span></h2><div class="warn bad"><ul class="cold attn">{lis}</ul></div>'


def pending_cards(entries: list[dict], ctx: Ctx, depth: int, full: bool, grouped: bool) -> str:
    """The cards of ``entries`` (already in display order); on the overview under a header per component group."""
    out = []
    last = None
    for e in entries:
        if grouped and e["component"] != last:
            last = e["component"]
            out.append(
                f'<h3 class="grp" title="{esc(COMPONENTS.get(last, last))}">{esc(last)} <span class="n">{e["group_size"]} open</span></h3>'
            )
        out.append(card_html(e, ctx, depth, full, show_thread=grouped))
    return "".join(out)


def decision_html(d: dict, ctx: Ctx, depth: int, extra: str = "") -> str:
    """One decision: date, id, status tag, who decided, text, reason, source."""
    tags = id_tag(d.get("id"))
    if d.get("status") == "recommended":
        tags += '<span class="tag st-rec">recommended, not decided</span>'
    elif d.get("status") == "rejected":
        tags += f'<span class="tag st-by">rejected by {esc(d.get("by") or "reviewer")}</span>'
    else:
        by = d.get("by", "")
        if by == SESSION:
            tags += f'<span class="tag st-by">{esc(SESSION)}</span>'
        elif by:
            tags += f'<span class="tag st-dec">decided by {esc(by)}</span>'
    reason = d.get("reason", "")
    why = f"<b>Why:</b> {esc(reason or 'not recorded')}"
    if d.get("question"):
        why = f"<b>Question:</b> {esc(d['question'])}<br>" + why
    if d.get("answer"):
        why += f"<br><b>Reviewer's comment:</b> {esc(d['answer'])}"
    if d.get("recommendation"):
        why += f"<br><b>Recommendation was:</b> {esc(d['recommendation'])}"
    link = decision_link(d.get("link", ""), ctx, depth)
    reply = ""
    if d.get("status") == "recommended" and d.get("id"):
        reply = f' · <span class="mut">Reply:</span> <code class="reply">{esc(d["id"])} yes</code> <code class="reply">{esc(d["id"])} no, &lt;comment&gt;</code>'
    return (
        f'<span class="d">{esc(d["date"] or "undated")}</span>{tags} {esc(d["text"])}{extra}'
        f'<div class="why">{why}{" · " + link if link else ""}{reply}</div>'
    )


def size_text(g: dict) -> str:
    if not g:
        return ""
    return f'+{g.get("additions", 0)} -{g.get("deletions", 0)} · {g.get("changedFiles", 0)} files'


def pr_report_links(repo: str, number: int, ctx: Ctx, depth: int, extra: list[str] | None = None) -> str:
    slugs = list(ctx.by_pr.get((repo, number), []))
    return " ".join(report_link(s, ctx, depth, "report") for s in slugs[:2]) or '<span class="mut">no report</span>'


# ---------------------------------------------------------------------------
# Views
# ---------------------------------------------------------------------------


def recs_all(ctx: Ctx) -> list:
    return [d for t in ctx.threads for d in t.decisions if d.get("status") == "recommended"]


def md_line(text: object, limit: int = 0) -> str:
    out = " ".join(str(text).split())
    return out if not limit or len(out) <= limit else out[: limit - 1].rstrip() + "..."


def refs_of(t: Thread) -> dict[str, str]:
    """``{number: url}`` of the items of the thread whose number is unique: what a brief's ``PR 384`` or ``#311`` points to."""
    by_number: dict[int, set[str]] = {}
    for i in t.items:
        by_number.setdefault(i.number, set()).add(i.url)
    return {str(n): next(iter(urls)) for n, urls in sorted(by_number.items()) if len(urls) == 1}


def build_pending_json(ctx: Ctx) -> dict:
    """threads/pending.json: the open items and the thread status lines, for tools that must not parse TOML."""
    items = []
    order = {(e["t"].slug, e["id"], e["kind"] == "rec"): e for e in open_entries(ctx)}
    for t in ctx.threads:
        linked = lambda ref: (  # noqa: E731
            {"ref": ref, "url": i.url, "label": i.label, "state": i.state, "ci": pr_ci(i.gh) if i.kind == "pr" and i.is_open else ""}
            if (i := t.item(ref)) is not None
            else {}
        )
        for p in t.pending:
            pid = str(p.get("id", ""))
            is_task = pid.startswith("T-")
            e = order[(t.slug, pid, False)]
            items.append(
                {
                    "id": pid,
                    "kind": "task" if is_task else "question",
                    "rank": e["rank"],
                    "component": e["component"],
                    "components": e["components"],
                    "unblocks": e["unblocks"],
                    "unblocks_ids": e["unblocks_ids"],
                    "refs": refs_of(t),
                    "pr": (pr_item(t, p).key if pr_item(t, p) is not None else ""),
                    "waits": e["waits"],
                    "recommended_only": False,
                    "thread": t.slug,
                    "thread_title": t.title,
                    "title": str(p.get("task" if is_task else "question", "")),
                    "question": str(p.get("question", "")),
                    "recommendation": str(p.get("recommendation") or p.get("short") or ""),
                    "default_if_unanswered": str(p.get("default", "")),
                    "expect": str(p.get("expect", "")),
                    "reply": str(p.get("reply", "done")) if is_task else "",
                    "on_yes": str(p.get("on_yes", "")),
                    "on_no": str(p.get("on_no", "")),
                    "after": str(p.get("after", "")),
                    "blocked": bool(p.get("_blocked")),
                    "asked": _norm_date(p.get("asked", "")),
                    "link": linked(p.get("ref", "")),
                    "thread_url": f"{PAGES_URL}threads/{t.slug}/",
                    "stale": bool(p.get("_closed")),
                    "brief": str(p.get("brief", "")).strip(),
                }
            )
        for d in t.decisions:
            if d.get("status") == "recommended" and d.get("id"):
                e = order[(t.slug, str(d["id"]), True)]
                items.append(
                    {
                        "id": str(d["id"]),
                        "kind": "question",
                        "rank": e["rank"],
                        "component": e["component"],
                        "components": e["components"],
                        "unblocks": e["unblocks"],
                        "unblocks_ids": e["unblocks_ids"],
                        "refs": refs_of(t),
                        "waits": e["waits"],
                        "recommended_only": True,
                        "thread": t.slug,
                        "thread_title": t.title,
                        "title": str(d.get("text", "")),
                        "question": str(d.get("text", "")),
                        "recommendation": str(d.get("text", "")),
                        "default_if_unanswered": "",
                        "expect": "",
                        "reply": "",
                        "on_yes": "",
                        "on_no": "",
                        "after": "",
                        "blocked": False,
                        "asked": _norm_date(d.get("date", "")),
                        "link": linked(str(d.get("link", ""))),
                        "thread_url": f"{PAGES_URL}threads/{t.slug}/",
                        "stale": False,
                        "brief": str(d.get("reason", "")).strip(),
                    }
                )
    items.sort(key=lambda i: i["rank"])
    approved = []
    for a in approved_all(ctx):
        t = a["t"]
        item = a.get("item")
        approved.append(
            {
                "id": a["id"],
                "kind": a["kind"],
                "thread": t.slug,
                "thread_title": t.title,
                "title": str(a.get("title", "")),
                "verdict": str(a.get("verdict", "")),
                "comment": str(a.get("comment", "")),
                "approved": str(a.get("approved", "")),
                "state": a["state"],
                "started_by": str(a.get("started_by", "")),
                "action": str(a.get("action", "")),
                "missing": a["missing"],
                "problem": a["problem"],
                "note": str(a.get("note", "")),
                "acted_what": str(a.get("acted_what", "")),
                "stale": a["stale"],
                "age_hours": int(a["age_h"]),
                "link": {"ref": item.key, "url": item.url, "label": item.label, "state": item.state} if item is not None else {},
                "thread_url": f"{PAGES_URL}threads/{t.slug}/",
            }
        )
    threads = []
    for t in ctx.threads:
        act, _ = github_activity(t, ctx.reports, ctx.by_pr, ctx.tz)
        lu = last_updated(t)
        threads.append(
            {
                "slug": t.slug,
                "title": t.title,
                "status": t.status,
                "status_label": STATUS_LABEL[t.status],
                "components": t.components,
                "component": (t.components or ["other"])[0],
                "open": [str(p.get("id", "")) for p in t.pending],
                "stale": bool(act and lu and act > lu),
            }
        )
    return {
        "generated": ctx.now.astimezone(ctx.tz).strftime("%Y-%m-%d"),
        "items": items,
        "approved": approved,
        "acted": sorted({str(c["id"]) for t in ctx.threads for c in t.closed if c.get("id")} | {i for t in ctx.threads for i in t.merged_notes}),
        "acted_text": {
            **{i: x for t in ctx.threads for i, x in t.merged_notes.items()},
            **{str(c["id"]): f"PR {c['by_github'].number} merged" for t in ctx.threads for c in t.closed if c.get("id") and "by_github" in c},
        },
        "attention": attention_all(ctx),
        "issues": issue_rows(ctx),
        "threads": threads,
    }


def build_digest(ctx: Ctx) -> str:
    """threads/digest.md: plain markdown, the first thing a fresh session reads."""
    L = [
        "# Threads digest",
        "",
        f"Generated {ctx.now.astimezone(ctx.tz).strftime('%Y-%m-%d')} from the thread files and GitHub. "
        f"Source of truth: the thread pages ({PAGES_URL}threads/) and the working rules.",
        "",
        "## How to answer",
        "",
        "Reply with ids in any chat or session, several per message: `D-3 yes`, `D-4 no, <comment>`, `T-2 merge`.",
        "Record an answer in the repository with `python3 scripts/answer.py D-3 yes \"comment\"` (carto-flow-dev), then push.",
        f"Working rules: {RULES_URL}",
        "",
    ]
    found = attention_all(ctx)
    if found:
        L += [f"## Needs attention ({len(found)})", ""]
        L += [f"- {x['text']}. Fix: `{x['fix']}`" for x in found]
        L.append("")
    appr = approved_all(ctx)
    if appr:
        L += [
            f"## Approved, waiting for action ({len(appr)})",
            "",
            "The reviewer answered these; the action is not done yet. Act on the recorded text below (not on the current thread "
            f"text), verify it, then record `python3 scripts/answer.py --acted ID \"what was done\"`. Claim first with `--start ID \"who\"`; "
            f"on a failure record `--note ID \"why\"`. Stale after {STALE_HOURS} hours. Never mark done without the fact.",
            "",
        ]
        for a in appr:
            t = a["t"]
            head = f"### {a['id']} ({a['state']}{', STALE' if a['stale'] else ''}, {a['verdict']} {ago(a['age_h'])} ago): {md_line(a.get('title', ''), 200)}"
            L.append(head)
            L.append(f"- Thread: [{t.title}]({PAGES_URL}threads/{t.slug}/)" + (f" [{a['item'].label}]({a['item'].url})" if a.get("item") is not None else ""))
            L.append(f"- Action to take (recorded when approved): {md_line(a.get('action') or 'see the thread file')}")
            L.append(f"- Missing: {a['missing']}")
            if a.get("comment"):
                L.append(f"- Reviewer comment: {md_line(a['comment'], 300)}")
            if a["state"] == "in-progress":
                L.append(f"- In progress by: {a.get('started_by', '?')}")
            if a.get("note"):
                L.append(f"- Note: {md_line(a['note'], 300)}")
            L.append("")
    entries = open_entries(ctx)
    L += [f"## Waiting for you ({len(entries)})", "", ORDER_RULE, ""]
    last = None
    for e in entries:
        t, p, pid = e["t"], e["p"], e["id"] or "(no id)"
        if e["component"] != last:
            last = e["component"]
            L += [f"**{last}** ({e['group_size']} open)", ""]
        if e["kind"] == "rec":
            L.append(f"### {pid} (recommended, not yet decided): {md_line(p['text'], 300)}")
            L.append(f"- Thread: [{t.title}]({PAGES_URL}threads/{t.slug}/)")
            L.append("")
            continue
        is_task = e["kind"] == "task"
        title = p.get("task") if is_task else p.get("question")
        item = t.item(p.get("ref", ""))
        link = f" [{item.label}]({item.url})" if item is not None else ""
        L.append(f"### {pid}: {md_line(title)}")
        L.append(f"- Thread: [{t.title}]({PAGES_URL}threads/{t.slug}/){link}")
        if e["unblocks"]:
            L.append("- Unblocks: " + ", ".join(f"{x['id']} ({md_line(x['title'], 60)})" for x in e["unblocks_ids"]))
        if is_task:
            L.append(f"- Expected: {md_line(p.get('expect', 'not recorded'))}")
            if e["waits"]:
                L.append(f"- After: {', '.join(e['waits'])}")
        else:
            if e["waits"]:
                L.append(f"- Can be answered now; work starts after: {', '.join(e['waits'])}")
            L.append(f"- Recommendation: {md_line(p.get('short') or p.get('recommendation', 'not recorded'))}")
            L.append(f"- If unanswered: {md_line(p.get('default') or 'not recorded')}")
            if p.get("on_yes"):
                L.append(f"- If yes: {md_line(p['on_yes'])}")
            if p.get("on_no"):
                L.append(f"- If no: {md_line(p['on_no'])}")
        lines = [ln for ln in str(p.get("brief", "")).splitlines() if ln.strip() and not ln.startswith("Repositories:")][:2]
        if lines:
            L.append("- Brief (start; full text on the thread page): " + " ".join(md_line(x, 220) for x in lines))
        L.append("")
    closable = closable_reports(ctx.reports, ctx.gh)
    if closable:
        L += [f"## Reports that may need closing ({len(closable)})", ""]
        for slug, states in closable:
            L.append(f"- {slug}: issues {', '.join(f'#{n} {st.lower()}' for n, st in states)}; close with `{closing_command(slug)}`")
        L.append("")
    L += ["## Threads", ""]
    for t in ctx.threads:
        prs = []
        for i in t.open_prs:
            prs.append(f"{i.label} ({'draft' if i.state == 'draft' else 'ready'}, {'CI ' + {'pass': 'passing', 'fail': 'failing', 'wait': 'running'}.get(pr_ci(i.gh), 'no result')})")
        bits = [STATUS_LABEL[t.status]]
        if prs:
            bits.append("open " + ", ".join(prs))
        if t.pending:
            bits.append("waiting: " + ", ".join(str(x.get("id", "?")) for x in t.pending))
        L.append(f"- [{t.title}]({PAGES_URL}threads/{t.slug}/): " + "; ".join(bits))
    L.append("")
    return "\n".join(L)


def build_overview(ctx: Ctx) -> str:
    waiting = [t for t in ctx.threads if t.pending]
    n_q = sum(1 for t in waiting for p in t.pending if not str(p.get("id", "")).startswith("T-"))
    n_t = sum(len(t.pending) for t in waiting) - n_q
    # open PRs: those in threads, plus every open PR of the main repository
    in_thread: dict[int, Thread] = {}
    for t in ctx.threads:
        for i in t.items:
            if i.kind == "pr" and i.repo == DEFAULT_REPO:
                in_thread[i.number] = t
    open_rows = []
    for g in ctx.gh.get(DEFAULT_REPO, {}).get("open_prs", []):
        open_rows.append((g, in_thread.get(g["number"])))
    open_rows.sort(key=lambda r: r[0]["createdAt"], reverse=True)

    cutoff = RECENT_DAYS
    done_rows = []
    for t in ctx.threads:
        for i in t.items:
            if i.state in {"merged", "closed"} and i.done_at and age_days(i.done_at, ctx.now) <= cutoff:
                done_rows.append((i.done_at, i, t))
    done_rows.sort(key=lambda r: r[0], reverse=True)

    parts = ["<h1>Overview</h1>"]
    parts.append(
        f'<p class="lead">{n_q} question{"s" if n_q != 1 else ""}, {n_t} task{"s" if n_t != 1 else ""} and {len(recs_all(ctx))} recommendation{"s" if len(recs_all(ctx)) != 1 else ""} waiting for you · {len(open_rows)} open PR'
        f'{"s" if len(open_rows) != 1 else ""} · {len(done_rows)} item{"s" if len(done_rows) != 1 else ""} done in the last '
        f"{RECENT_DAYS} days</p>"
    )

    parts.append(
        '<div class="how"><b>How to answer.</b> Reply with the ids in any chat or session, several per message: '
        "<code>D-3 yes</code>, <code>D-4 no, use 5 instead</code>, <code>T-2 merge</code>. "
        "The id and its action brief are enough for whoever picks it up; no agent or session needs to remember anything. "
        f'These pages and the <a href="{RULES_URL}">working rules</a> are the source of truth. '
        "Click a reply line to copy it; each brief has a button that copies a prompt for a fresh agent.</div>"
    )
    parts.append(attention_section(ctx))
    parts.append(approved_section(ctx, approved_all(ctx), 1, True))
    entries = open_entries(ctx)
    parts.append(f'<h2>Waiting for you <span class="n">{len(entries)}</span></h2>')
    parts.append(legend_html())
    if entries:
        parts.append(pending_cards(entries, ctx, 1, full=False, grouped=True))
    else:
        parts.append('<p class="mut">Nothing is waiting.</p>')

    parts.append(f'<h2>In review <span class="n">{len(open_rows)}</span></h2>')
    rows = []
    for g, t in open_rows:
        num = g["number"]
        ci = pr_ci(g)
        ci_label = {"pass": "passing", "fail": "failing", "wait": "running"}.get(ci, "no result")
        who = thread_link(t, 1) if t else '<span class="badge b-bad">no thread</span>'
        draft = "draft" if g.get("isDraft") else "ready"
        rep = pr_report_links(DEFAULT_REPO, num, ctx, 1)
        pend = ""
        if t and any(p.get("ref") == f"pr:{num}" for p in t.pending):
            ids = ", ".join(str(p["id"]) for p in t.pending if p.get("ref") == f"pr:{num}")
            pend = f' <span class="badge b-waiting">waiting for you: {esc(ids)}</span>'
        rows.append(
            f'<tr><td><a href="https://github.com/{DEFAULT_REPO}/pull/{num}">#{num}</a></td>'
            f'<td>{esc(g["title"])}{pend}</td><td>{who}</td>'
            f'<td class="nw"><span class="ci {ci}"></span>{ci_label}</td><td class="small nw">{esc(size_text(g))}</td>'
            f'<td>{draft}</td><td class="small nw">{age_text(age_days(g["createdAt"], ctx.now))}</td><td>{rep}</td></tr>'
        )
    parts.append(
        '<div class="scroll"><table class="t"><thead><tr><th>PR</th><th>Title</th><th>Thread</th><th>CI</th><th>Size</th>'
        "<th>State</th><th>Open</th><th>Report</th></tr></thead><tbody>" + "".join(rows) + "</tbody></table></div>"
        if rows
        else '<p class="mut">No open PRs.</p>'
    )

    parts.append(f'<h2>Recently done <span class="n">last {RECENT_DAYS} days</span></h2>')
    rows = []
    for _, i, t in done_rows[:20]:
        rows.append(
            f'<div class="row"><span class="meta">{esc(fmt_dt(i.done_at, ctx.tz)[:10])}</span> {state_badge(i)}'
            f'<span class="ttl">{item_link(i)} {esc(i.title)}</span><span>{thread_link(t, 1)}</span></div>'
        )
    parts.append(f'<div class="rows">{"".join(rows)}</div>' if rows else '<p class="mut">Nothing yet.</p>')
    if len(done_rows) > 20:
        parts.append(f'<p class="small mut">{len(done_rows) - 20} more in the <a href="timeline/index.html">timeline</a>.</p>')

    closable = closable_reports(ctx.reports, ctx.gh)
    if closable:
        parts.append(f'<h2>Reports that may need closing <span class="n">{len(closable)}</span></h2>')
        parts.append(
            '<p class="small mut">Explorations and proposals with status open whose issues (the <code>issue:</code> field) are all closed. '
            "Nothing is changed by the build; close one with the command if it is finished.</p>"
        )
        lis = []
        for slug, states in closable:
            iss = ", ".join(
                f'<a href="https://github.com/{DEFAULT_REPO}/issues/{n}">#{n}</a> {esc(state.lower())}' for n, state in states
            )
            lis.append(f'<li>{report_link(slug, ctx, 1, ctx.reports[slug].get("title", slug))} · {iss}<br><code class="reply">{esc(closing_command(slug))}</code></li>')
        parts.append(f'<ul class="cold">{"".join(lis)}</ul>')

    n_reports = len(ctx.reports)
    linked = sum(1 for s in ctx.reports if ctx.tag_linked(s)) + len({s for t in ctx.threads for s in t.reports})
    parts.append(
        f'<p class="foot">{len(ctx.threads)} threads cover {linked} of {n_reports} reports. Next free ids: {" and ".join(next_ids(ctx.threads))}. '
        f'Built {esc(ctx.now.astimezone(ctx.tz).strftime("%Y-%m-%d"))}; GitHub state is read at build time.</p>'
    )
    bad = ctx.hygiene
    if bad:
        lis = "".join(f'<li>{report_link(slug, ctx, 1, slug)}: {esc(", ".join(hits))}</li>' for slug, hits in sorted(bad.items()))
        parts.append(
            f'<details><summary>{len(bad)} report pages mention a scratch directory or a local path (evidence may exist only outside the repositories)</summary>'
            f'<ul class="cold">{lis}</ul></details>'
        )
    return page("Threads: overview", "\n".join(parts), 1, "index.html")


def thread_row(t: Thread, depth: int, ctx: Ctx) -> str:
    prs = [i for i in t.items if i.kind == "pr"]
    iss = [i for i in t.items if i.kind == "issue"]
    bits = []
    if iss:
        bits.append(f"issues {sum(not i.is_open for i in iss)}/{len(iss)} closed")
    if prs:
        bits.append(f"PRs {sum(i.state == 'merged' for i in prs)}/{len(prs)} merged")
    if t.tasks:
        bits.append(f"tasks {sum(bool(k.get('done')) for k in t.tasks)}/{len(t.tasks)}")
    if t.pending:
        bits.append("waiting for you: " + ", ".join(str(x.get("id", "?")) for x in t.pending))
    return (
        f'<div class="row"><span class="ttl">{thread_link(t, depth)}<div class="mut small">{esc(t.summary)}</div></span>'
        f'{status_badge(t.status)}<span class="meta">{esc(" · ".join(bits))}</span>'
        f'<span>{comp_tags(t.components)}<span class="tag rel">{esc(t.release)}</span></span></div>'
    )


def build_components(ctx: Ctx) -> str:
    parts = ["<h1>By component</h1>", '<p class="lead">A thread appears under every component it touches.</p>']
    chips = []
    blocks = []
    for comp, name in COMPONENTS.items():
        members = [t for t in ctx.threads if comp in t.components]
        if not members:
            continue
        counts = {s: sum(t.status == s for t in members) for s in STATUS_ORDER}
        summary = ", ".join(f"{counts[s]} {STATUS_LABEL[s].lower()}" for s in STATUS_ORDER if counts[s])
        chips.append(f'<a class="chip" href="#{comp}">{esc(name)}<span class="c">{len(members)}</span></a>')
        block = [f'<h2 id="{comp}">{esc(name)} <span class="n">{esc(summary)}</span></h2>']
        active = [t for t in members if t.status != "done"]
        done = [t for t in members if t.status == "done"]
        active.sort(key=lambda t: STATUS_ORDER.index(t.status))
        if active:
            block.append(f'<div class="rows">{"".join(thread_row(t, 1, ctx) for t in active)}</div>')
        if done:
            block.append(
                f'<details><summary>{len(done)} done</summary><div class="rows">'
                f'{"".join(thread_row(t, 1, ctx) for t in done)}</div></details>'
            )
        blocks.append("\n".join(block))
    parts.append(f'<div class="chips">{"".join(chips)}</div>')
    parts.extend(blocks)
    return page("Threads: by component", "\n".join(parts), 2, "components/index.html")


def all_events(ctx: Ctx, t: Thread) -> list[dict]:
    ev = []

    def add(stamp, kind, text, link=""):
        ev.append({"stamp": stamp, "date": stamp[:10], "kind": kind, "text": text, "link": link, "thread": t})

    for i in t.items:
        g = i.gh
        if not g:
            continue
        name = "PR" if i.kind == "pr" else "Issue"
        ev.append(
            {
                "stamp": fmt_dt(g["createdAt"], ctx.tz),
                "date": fmt_dt(g["createdAt"], ctx.tz)[:10],
                "kind": i.kind,
                "text": f"{name} {i.label} opened: {i.title}",
                "link": i.url,
                "thread": t,
            }
        )
        if i.state in {"merged", "closed"} and i.done_at:
            verb = "merged" if i.state == "merged" else "closed"
            stamp = fmt_dt(i.done_at, ctx.tz)
            ev.append(
                {
                    "stamp": stamp,
                    "date": stamp[:10],
                    "kind": i.kind,
                    "text": f"{name} {i.label} {verb}: {i.title}",
                    "link": i.url,
                    "thread": t,
                }
            )
    for slug in reports_of(t, ctx.by_pr):
        meta = ctx.reports.get(slug)
        if meta and meta.get("date"):
            d = meta["date"][:10]
            add(d + " 00:00", "report", f"Report published: {meta.get('title', slug)}", f"report:{slug}")
    for d in t.decisions:
        if d["date"]:
            verb = "Recommended (not decided)" if d.get("status") == "recommended" else "Decided"
            add(d["date"] + " 00:00", "decision", f"{verb}: {d['text']}", d.get("link", ""))
    for p in t.pending:
        if p["asked"]:
            what = f"Task for you {p.get('id', '')}: {p.get('task', '')}" if str(p.get("id", "")).startswith("T-") else f"Question to you {p.get('id', '')}: {p.get('question', '')}"
            add(p["asked"] + " 00:00", "decision", what, p.get("ref", ""))
    def local(stamp: str) -> str:
        got = parse_stamp(stamp)
        return got.astimezone(ctx.tz).strftime("%Y-%m-%d %H:%M") if got else ""

    for a in t.approvals:
        when = local(a.get("approved", ""))
        if when:
            add(when, "decision", f"{a.get('id', '')} approved ({a.get('verdict', '')}): {a.get('title', '')}")
        if a.get("state") == "done" and local(a.get("acted", "")):
            add(local(a["acted"]), "decision", f"{a.get('id', '')} done: {a.get('acted_what', '')}".strip(": "))
    for c in t.closed:
        if "by_github" in c and c.get("stamp"):
            add(fmt_dt(c["stamp"], ctx.tz), "decision", f"{c['id']} closed: merged on GitHub ({c['by_github'].label})", c["by_github"].url)
    for n in t.notes:
        if n["date"]:
            add(n["date"] + " 00:00", "note", n["text"], n.get("link", ""))
    return ev


def event_row(e: dict, ctx: Ctx, depth: int, show_thread: bool) -> str:
    t = e["thread"]
    link = e["link"]
    text = esc(e["text"])
    kind_label = {"pr": "PR", "issue": "issue", "report": "report", "decision": "decision", "note": "note"}[e["kind"]]
    if link.startswith("https://github.com"):
        kind_cell = f'<a href="{esc(link)}">{kind_label}</a>'
    else:
        kind_cell = kind_label
        if link.startswith("report:"):
            text = f'{text} · {report_link(link[7:], ctx, depth, "report")}'
        elif link:
            text = f"{text} · {decision_link(link, ctx, depth)}"
    clock = e["stamp"][11:16] if e["stamp"][11:16] != "00:00" else ""
    who = f'<span class="small">{thread_link(t, depth)} {comp_tags(t.components)}</span>' if show_thread else ""
    return (
        f'<div class="ev" data-f data-comps="{esc(comps_attr(t.components))}" data-kind="{e["kind"]}">'
        f'<span class="k">{kind_cell}</span><span class="tm">{clock}</span><span>{text} {who}</span></div>'
    )


def build_timeline(ctx: Ctx) -> str:
    events = [e for t in ctx.threads for e in all_events(ctx, t)]
    events.sort(key=lambda e: e["stamp"], reverse=True)
    comps = [c for c in COMPONENTS if any(c in t.components for t in ctx.threads)]
    chips_c = "".join(f'<a class="chip" href="#" data-set="comp" data-val="{c}">{esc(c)}</a>' for c in comps)
    chips_k = "".join(
        f'<a class="chip" href="#" data-set="kind" data-val="{k}">{lab}</a>'
        for k, lab in (("pr", "PRs"), ("issue", "issues"), ("report", "reports"), ("decision", "decisions"), ("note", "notes"))
    )
    out = ["<h1>Timeline</h1>", f'<p class="lead">{len(events)} events across {len(ctx.threads)} threads, newest first.</p>']
    out.append(f'<div class="chips">{chips_k}</div><div class="chips">{chips_c}</div>')
    day = None
    for e in events:
        if e["date"] != day:
            day = e["date"]
            out.append(f'<div class="day">{esc(day)}</div>')
        out.append(event_row(e, ctx, 2, True))
    return page("Threads: timeline", "\n".join(out), 2, "timeline/index.html", FILTER_JS)


def build_releases(ctx: Ctx) -> str:
    out = ["<h1>By release</h1>"]
    for rel in RELEASES:
        members = [t for t in ctx.threads if t.release == rel]
        if not members:
            continue
        done = [t for t in members if t.status == "done"]
        remaining = [t for t in members if t.status != "done"]
        remaining.sort(key=lambda t: STATUS_ORDER.index(t.status))
        pct = round(100 * len(done) / len(members))
        label = {"unassigned": "No release recorded", "later": "After 3.0.0", "3.0.0": "3.0.0"}[rel]
        out.append(f'<h2>{esc(label)} <span class="n">{len(remaining)} remaining, {len(done)} done</span></h2>')
        out.append(f'<div class="bar" title="{pct}% of threads done"><i style="width:{pct}%"></i></div>')
        if remaining:
            out.append(f'<div class="rows">{"".join(thread_row(t, 2, ctx) for t in remaining)}</div>')
        if done:
            out.append(
                f'<details><summary>{len(done)} done</summary><div class="rows">'
                f'{"".join(thread_row(t, 2, ctx) for t in done)}</div></details>'
            )
    out.append(
        '<p class="foot">Release and status are per thread. A thread whose merged work ships in 3.0.0 but whose follow-ups do not '
        "is split in two threads.</p>"
    )
    return page("Threads: by release", "\n".join(out), 2, "releases/index.html")


def build_decisions(ctx: Ctx) -> str:
    rows = []
    for t in ctx.threads:
        for d in t.decisions:
            rows.append((d["date"] or "0000", d, t))
    rows.sort(key=lambda r: r[0], reverse=True)
    comps = [c for c in COMPONENTS if any(c in t.components for t in ctx.threads)]
    chips_c = "".join(f'<a class="chip" href="#" data-set="comp" data-val="{c}">{esc(c)}</a>' for c in comps)
    out = [
        "<h1>Decisions</h1>",
        f'<p class="lead">{len(rows)} entries with their reasons, newest first. "not recorded" means no source states it. '
        'Entries tagged "recommended" are not decided; answer them with their id.</p>',
        f'<div class="chips">{chips_c}</div><div class="card">',
    ]
    for _, d, t in rows:
        out.append(
            f'<div class="dec" data-f data-comps="{esc(comps_attr(t.components))}">'
            f'{decision_html(d, ctx, 2, " " + comp_tags(t.components))}'
            f'<div class="why">{thread_link(t, 2)}</div></div>'
        )
    out.append("</div>")
    return page("Threads: decisions", "\n".join(out), 2, "decisions/index.html", FILTER_JS)


def tree_html(t: Thread, ctx: Ctx) -> str:
    children: dict[str, list[Item]] = {}
    for i in t.items:
        children.setdefault(i.parent, []).append(i)

    def node(i: Item) -> str:
        rep = ""
        if i.kind == "pr":
            slugs = ctx.by_pr.get((i.repo, i.number), [])
            rep = "".join(f" · {report_link(s, ctx, 2, 'report')}" for s in slugs)
        pend = (
            "".join(
                f'<span class="badge b-waiting">waiting for you: {esc(p.get("id", ""))}</span>' for p in t.pending if p.get("ref") == i.key
            )
        )
        note = f' <span class="mut small">{esc(i.note)}</span>' if i.note else ""
        extra = ""
        if i.kind == "pr" and i.is_open:
            ci = pr_ci(i.gh)
            extra = f' <span class="small"><span class="ci {ci}"></span>{ {"pass": "CI passing", "fail": "CI failing", "wait": "CI running"}.get(ci, "no CI result") }</span>'
        sub = "".join(node(c) for c in children.get(i.key, []))
        sub = f'<ul class="tree">{sub}</ul>' if sub else ""
        return (
            f'<li>{state_badge(i)} {item_link(i)} {esc(i.title)}{extra}{rep} {pend}{note}{sub}</li>'
        )

    roots = "".join(node(i) for i in children.get("", []))
    loose = [s for s in t.reports if s not in {x for i in t.items for x in ctx.by_pr.get((i.repo, i.number), [])}]
    loose_html = "".join(
        f'<li><span class="badge b-open">{esc(ctx.reports.get(s, {}).get("kind", "report"))}</span> '
        f'{report_link(s, ctx, 2, ctx.reports.get(s, {}).get("title", s))}'
        f' <span class="mut small">{esc(ctx.reports.get(s, {}).get("date", ""))}</span></li>'
        for s in loose
    )
    return f'<ul class="tree">{roots}{loose_html}</ul>'


def _list(items: object) -> str:
    items = [items] if isinstance(items, str) else list(items or [])
    return f'<ul class="cold">{"".join(f"<li>{esc(x)}</li>" for x in items)}</ul>' if items else '<span class="mut">not recorded</span>'


def cold_html(t: Thread, ctx: Ctx) -> str:
    """Picking this up cold: derived state, branches and PRs, hand-written done/next/reproduce/risks, binding decisions."""
    c = t.cold
    rows = []
    # current state (derived)
    state = []
    for i in t.items:
        if i.kind == "pr":
            g = i.gh
            br = f' <span class="small mut">{esc(g.get("headRefName", "?"))} into {esc(g.get("baseRefName", "?"))}</span>' if g else ""
            ci = f' · {ci_text(g)}' if i.is_open and g else ""
            state.append(f"<li>{item_link(i)} {state_badge(i)} {esc(i.title)}{br}{ci}</li>")
    issues = [i for i in t.items if i.kind == "issue"]
    for i in issues:
        state.append(f"<li>{item_link(i)} {state_badge(i)} {esc(i.title)}</li>")
    rows.append(("Current state", f'<ul class="cold">{"".join(state)}</ul>' if state else '<span class="mut">no GitHub item</span>'))
    rows.append(("Done", _list(c.get("done"))))
    rows.append(("Next", _list(c.get("next"))))
    rows.append(("Reproduce", _list(c.get("reproduce"))))
    rows.append(("Open risks", _list(c.get("risks"))))
    binding = [d for d in t.decisions if d.get("status", "decided") == "decided"]
    rec = [d for d in t.decisions if d.get("status") == "recommended"]
    bl = "".join(f"<li>{esc(d['date'])} {id_tag(d.get('id'))} {esc(d['text'])}</li>" for d in binding)
    if rec:
        bl += "".join(f'<li><span class="tag st-rec">not binding</span> {id_tag(d.get("id"))} {esc(d["text"])}</li>' for d in rec)
    rows.append(("Binding decisions", f'<ul class="cold">{bl}</ul>' if bl else '<span class="mut">none recorded</span>'))
    reps = reports_of(t, ctx.by_pr)
    rows.append(("Reports", " · ".join(report_link(s, ctx, 2, ctx.reports.get(s, {}).get("title", s)) for s in reps) or '<span class="mut">none</span>'))
    open_ids = ", ".join(str(p.get("id")) for p in t.pending)
    rows.append(("Open items", esc(open_ids) if open_ids else '<span class="mut">none</span>'))
    body = "".join(f"<dt>{esc(k)}</dt><dd>{v}</dd>" for k, v in rows)
    if not t.cold:
        body = '<div class="warn bad">Not written yet: the hand-written parts (done, next, reproduce, risks) are missing.</div>' + body
    rules = f'<p class="small mut">Working rules: <a href="{RULES_URL}">WORKING-RULES.md</a>. Everything above is in repositories; if a step needs something not listed, it is not recorded.</p>'
    return f'<h2>Picking this up cold</h2><div class="card"><dl class="cold">{body}</dl>{rules}</div>'


def build_thread_page(t: Thread, ctx: Ctx) -> str:
    out = [f"<h1>{esc(t.title)}</h1>"]
    chips = f'{status_badge(t.status)} {comp_tags(t.components)}<span class="tag rel">{esc(t.type)}</span><span class="tag rel">{esc(t.release)}</span>'
    out.append(f"<div>{chips}</div>")
    out.append(f'<p class="lead">{esc(t.summary)}</p>')

    # status line
    bits = []
    if t.open_prs:
        bits.append(
            "open PR "
            + ", ".join(
                f'{item_link(i)} ({ {"pass": "CI passing", "fail": "CI failing", "wait": "CI running"}.get(pr_ci(i.gh), "no CI result") }'
                f'{", draft" if i.state == "draft" else ""})'
                for i in t.open_prs
            )
        )
    if t.open_issues:
        bits.append("open issue " + ", ".join(item_link(i) for i in t.open_issues))
    if t.tasks:
        bits.append(f"{sum(not k.get('done') for k in t.tasks)} of {len(t.tasks)} steps open")
    if not bits and t.status == "done":
        bits.append("all issues closed, all PRs merged or closed")
    lu = last_updated(t)
    out.append(
        f'<p class="small mut">{"; ".join(bits)}. Last hand-written update {esc(lu or "never")}.</p>'
    )

    # stale check
    act, what = github_activity(t, ctx.reports, ctx.by_pr, ctx.tz)
    if t.items or t.reports:
        if act and lu and act > lu:
            out.append(
                f'<div class="warn">Newer than this page: {esc(what)} on {esc(act)}, after the last update on {esc(lu)}. '
                "Check the decisions and questions below.</div>"
            )
    if not t.items:
        out.append(
            '<div class="warn">No GitHub item is linked, so the build cannot detect changes here. Check it by hand.</div>'
        )
    if any(not i.gh for i in t.items):
        out.append('<div class="warn bad">Some GitHub data could not be loaded; titles and states may be missing.</div>')
    for w in t.warnings:
        out.append(f'<div class="warn bad">Data problem: {esc(w)}</div>')

    # relations to other threads
    rel = []
    if t.parent and t.parent in ctx.by_slug:
        rel.append(f"part of {thread_link(ctx.by_slug[t.parent], 2)}")
    kids = [x for x in ctx.threads if x.parent == t.slug]
    if kids:
        rel.append("follow-ups: " + ", ".join(thread_link(k, 2) for k in kids))
    others = [ctx.by_slug[s] for s in t.related if s in ctx.by_slug]
    others += [x for x in ctx.threads if t.slug in x.related and x not in others]
    if others:
        rel.append("related: " + ", ".join(thread_link(o, 2) for o in others))
    if rel:
        out.append(f'<p class="small">{" · ".join(rel)}</p>')

    out.append(cold_html(t, ctx))

    out.append(approved_section(ctx, [{**a, "t": t} for a in t.approved], 2, False))
    mine = [e for e in open_entries(ctx) if e["t"] is t]
    if mine:
        out.append(f'<h2>Needs your answer <span class="n">{len(mine)}</span></h2>')
        out.append(legend_html())
        out.append(pending_cards(mine, ctx, 2, full=True, grouped=False))

    decided = [d for d in t.decisions if d.get("status") != "recommended"]
    if decided:
        out.append(f'<h2>Decided <span class="n">{len(decided)}</span></h2><div class="card">')
        for d in sorted(decided, key=lambda d: d["date"] or "0000", reverse=True):
            out.append(f'<div class="dec">{decision_html(d, ctx, 2)}</div>')
        out.append("</div>")

    if t.items or t.reports:
        out.append('<h2>Issues, pull requests and reports</h2>')
        out.append(f'<div class="card">{tree_html(t, ctx)}</div>')

    if t.tasks:
        out.append(
            f'<h2>Steps <span class="n">as listed {esc(t.tasks_as_of or "(date not recorded)")}; not checked against GitHub</span></h2><div class="card"><ul class="tree">'
        )
        for k in t.tasks:
            box = '<span class="badge b-done">done</span>' if k.get("done") else '<span class="badge b-open">open</span>'
            out.append(f"<li>{box} {esc(k['text'])}</li>")
        out.append("</ul></div>")

    events = sorted(all_events(ctx, t), key=lambda e: e["stamp"], reverse=True)
    out.append(f'<h2>Timeline <span class="n">{len(events)} events</span></h2>')
    out.append('<details><summary>Show the timeline</summary>')
    day = None
    for e in events:
        if e["date"] != day:
            day = e["date"]
            out.append(f'<div class="day">{esc(day)}</div>')
        out.append(event_row(e, ctx, 2, False))
    out.append("</details>")
    return page(f"Thread: {t.title}", "\n".join(out), 2)


# ---------------------------------------------------------------------------


def render_all(ctx: Ctx) -> dict[str, str]:
    """Every generated file under ``threads/`` as ``{relative path: text}``; a pure function of the data and the clock."""
    files = {
        "index.html": build_overview(ctx),
        "components/index.html": build_components(ctx),
        "timeline/index.html": build_timeline(ctx),
        "releases/index.html": build_releases(ctx),
        "decisions/index.html": build_decisions(ctx),
        "digest.md": build_digest(ctx),
        "pending.json": json.dumps(build_pending_json(ctx), indent=1, ensure_ascii=False) + "\n",
    }
    for t in ctx.threads:
        files[f"{t.slug}/index.html"] = build_thread_page(t, ctx)
    return files


def comparable_pending(data: dict) -> dict:
    """pending.json without what changes with the clock alone: the date and the ages of the approved items."""
    out = {k: v for k, v in data.items() if k not in {"generated", "attention", "issues"}}
    out["approved"] = [{k: v for k, v in a.items() if k not in {"age_hours", "stale", "problem", "missing"}} for a in data.get("approved", [])]
    return out


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--root", default=".")
    ap.add_argument("--offline", action="store_true", help=f"read threads/{CACHE_NAME} instead of GitHub")
    ap.add_argument("--check", action="store_true", help="write nothing; list what needs attention (cache only); exit 1 if any")
    args = ap.parse_args()
    root = Path(args.root).resolve()
    started = time.perf_counter()

    sys.path.insert(0, str(Path(__file__).resolve().parent))
    try:
        from build_visual_checks_index import display_timezone

        tz = display_timezone() or timezone.utc
    except Exception:  # noqa: BLE001
        tz = timezone.utc

    threads = load_threads(root)
    if not threads:
        raise SystemExit(f"No threads/*/thread.toml under {root}")
    reports, by_pr = read_report_meta(root)
    cache = root / "threads" / CACHE_NAME
    gh: dict = {}
    if args.offline or args.check:
        gh = json.loads(cache.read_text(encoding="utf-8")) if cache.exists() else {}
    else:
        try:
            gh = fetch_github(threads, [n for ns in report_issues(reports).values() for n in ns])
            cache.write_text(json.dumps(gh), encoding="utf-8")
        except (OSError, RuntimeError, subprocess.SubprocessError, ValueError, KeyError) as exc:
            # fail closed: the last known state stays; items without data show "unknown" and nothing flips
            print(f"warning: GitHub unavailable ({exc.__class__.__name__}); using the cache if present (state may be out of date)", file=sys.stderr)
            gh = json.loads(cache.read_text(encoding="utf-8")) if cache.exists() else {}
    attach_github(threads, gh)

    now = clock()
    settle(threads, now)
    derive(threads, reports, by_pr)
    check_ids(threads)
    ctx = Ctx(threads, reports, by_pr, gh, tz, now, root)
    found = attention_all(ctx)
    out = root / "threads"
    if args.check:
        files = render_all(ctx)
        current = out / "pending.json"
        try:
            old = json.loads(current.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            old = None
        if old is None or comparable_pending(old) != comparable_pending(json.loads(files["pending.json"])):
            found.append({"id": "", "thread": "", "text": "threads/pending.json is out of date with the thread files", "fix": "python3 scripts/build_threads.py --root ."})
        for f in found:
            print(f"- {f['text']}\n    fix: {f['fix']}")
        if not found:
            print("nothing needs attention")
        sys.exit(1 if found else 0)
    for slug, states in closable_reports(reports, gh):
        print(f"warning: report {slug} may be finished: its issues {', '.join(f'#{n}' for n, _ in states)} are closed but its status is open", file=sys.stderr)
    for f in found:
        print(f"warning: needs attention: {f['text']} (fix: {f['fix']})", file=sys.stderr)
    for t in threads:
        for a in t.approved:
            if a["kind"] == "task" and a["item"] is None:
                print(f"warning: {a['id']} has no verifiable link (give it ref = \"pr:N\"); only `answer.py --acted` closes it", file=sys.stderr)

    for sub in ("components", "timeline", "releases", "decisions"):
        (out / sub).mkdir(exist_ok=True)
    files = render_all(ctx)
    for name, text in files.items():
        (out / name).write_text(text, encoding="utf-8")
    est = len(files["digest.md"]) // 4
    if est > DIGEST_WARN_TOKENS:
        print(f"warning: digest.md is about {est} tokens (limit {DIGEST_WARN_TOKENS}); shorten the briefs' first lines or the recommendations", file=sys.stderr)
    for t in threads:
        for w in t.warnings:
            print(f"warning: thread {t.slug}: {w}", file=sys.stderr)
    print(f"Wrote {len(threads) + 5} thread pages in {time.perf_counter() - started:.2f} s")


if __name__ == "__main__":
    main()
