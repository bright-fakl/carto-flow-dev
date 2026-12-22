# carto-decisions

A Claude Code desktop mod: a "Decisions" pane for the thread system of this repository (`threads/`).
It lists the open questions (D-n), tasks (T-n) and recommended-not-decided items, grouped by component, and records
an answer with one click. It depends on no agent or session: the buttons run `scripts/answer.py` in a local checkout of this repository.

## What it does

- Pane "Decisions" (open it with `/carto-decisions`, or set the option `openPane`). A header per component (with the
  count of open items), the cards below it, in the order of `pending.json` (the order rule of `threads/README.md`, repeated in a
  legend line). One bordered card per open item, colored by kind (decision, recommended, task) with a kind label: kind label,
  id, "unblocks N", question or task, recommendation, what happens on yes and no, the default if unanswered, links to the PR or
  issue (with its state) and the thread page, and a collapsible brief (full text, formatted like the web page: bold labels for "Label:" lines, bullets for list lines, paragraphs kept; URLs, `owner/repo#N`, `carto-flow #N` and `PR N` / `issue N` / `#N` of the thread's items are links (inline `Link` elements; `pending.json` carries a `refs` map of the thread's numbers to URLs); a **Copy brief** button); the buttons are the last row of the card.
- Buttons:
  - **Yes** (questions) or **Done (merge)** (tasks; the word is the task's own reply word): runs
    `python3 scripts/answer.py --root <repoPath> [--offline] "D-3 yes"`. The result, or the error text of the script,
    shows on the card. The pane then re-reads `threads/pending.json` (the script rebuilds it), and the card is gone once answered.
  - **No**: opens a text field. Enter records the answer `no` with the text as the reason (empty is fine).
  - **Discuss**: puts a prompt in the prompt box (id, question, recommendation, pointer to `threads/digest.md`
    and the brief in `threads/pending.json`, working rules link). It does not send it: read, then send. Without a
    prompt box the text goes to the clipboard.
  - **Brief** shows or hides the brief; **Refresh** re-reads the data.
- `answer.py` commits locally and does not push. When the checkout has commits not pushed, the pane shows
  "N recorded answers not pushed" with a **Push** button (`git push` in the checkout).
- Status line entry: "N decisions, M tasks"; cleared when nothing is open. Updated at session start, after every
  turn, after every answer and on Refresh.
- Slash command `/carto-decisions`: opens the pane and answers with one line (the number of open items).

## Troubleshooting

Every failure shows the script's text, one line saying what to do, and a **Copy details** button. The button runs `git status -sb` and `git log --oneline -5`
in the checkout and puts one block on the clipboard (`$.ui.copy`; where a surface has no clipboard it goes into the prompt box, as Discuss does): what failed
(the action and id), the whole error text, the command used, the two git outputs and the line "You can paste this into a session in the carto-flow-dev checkout."
The lines are chosen from the script's text by one table, `NEXT_STEPS` in `hooks/register.tsx` (first match wins):

| The text says | What to do |
| --- | --- |
| a conflict in a thread file ("not a generated file") | Nothing was changed. Ask an agent to resolve it; both versions are in git. |
| autostash could not be re-applied | Nothing is lost: the changes are in `git stash list` in the checkout. Ask an agent. |
| rebase needed more than N steps, `rebase --continue` failed, rebase did not finish | The rebase was aborted and nothing changed. Ask an agent. |
| rebuild or build failed | The thread files are fine. Run `python3 scripts/build_threads.py --root <checkout>` to see the error, or ask an agent. |
| an `answer.py` refusal (not answered, pushed, edited after, not in the history, ...) | none: the message says why |
| the message to the session was not delivered | The answers are recorded and listed under "Approved, waiting for action". Press Tell again, or tell the agent yourself. |
| a recovery button was refused (not approved, already in progress, cannot be withdrawn, ...) | none: the message says why (an acted item needs a new question) |
| push rejected | Press Refresh, then Push again. |
| network or remote refusal (host, access, authentication) | Your answers are safe locally. Press Refresh later. |
| anything else | Copy the details and ask an agent. |

## Click to instruct

A click on Yes, No or a task's reply records the answer (`answer.py`) and then asks the hosting session to act on it, with one
fixed-template message submitted through `$.prompt.submit` (it starts a turn when the session is idle):

> Approvals recorded: T-1 merge; D-2 yes (comment: ...). Act on them as the thread files say (digest.md, items T-1, D-2), then run answer.py --acted for each; for a PR task verify CI and mergeability first and tell the reviewer if it cannot be done.

Only ids, verdicts and the reviewer's own comment (one line, at most 300 characters) go into the text; never the brief, the
recommendation or any text an agent wrote, because the session reads the message as the reviewer's own words. The session
reads the actions from `digest.md` and the thread file. Answers given within five seconds of each other go out as one message
(one timer, cleared when the session ends). An answer that needs no action (the item closes at once) sends nothing.
A task card about a PR says: "Review, then press merge. An agent merges it and the card closes when GitHub shows it merged."

The pane's "Answered (N)" list (see Undo below; the approvals come from `pending.json`) shows the age, stale after 4 hours, what is
missing (`PR 382 not merged`), the note an agent recorded, and the action text recorded at answer time. Buttons: **Mark acted** (asks what was done, runs `answer.py --acted`), **Tell again** (submits the message for that
item again), **Withdraw** (asks for a reason, runs `answer.py --withdraw`; the question is reopened under the same id; refused once
acted). "Needs attention (N)" lists what the build found out of sync, each with its fix command; the header counts both. If the
message cannot be submitted, an error row says so and has a Tell again button; nothing is lost because the approval is in the file.

## Undo

One list, "Answered (N)", under the Push row: one row per id that is approved and not done, or answered and not pushed (joined on the id; the
header counts it). A row shows the id, verdict, question, state (approved, approved noted, in progress by X, acted, no action needed), age,
stale flag, what is missing, the note, the recorded action, a dim "not pushed" tag and the PR link. Buttons, all one style: **Undo**
(only where `answer.py --undo` accepts it: not pushed, and no approval or a plain one without claim, note or acted), **Tell again**,
**Mark acted** and **Withdraw** (these three only with an approval; Withdraw not for acted items). A row that cannot be undone says
"in progress or noted: use Withdraw instead of Undo" or "acted: needs a new question". A decision that needed no action shows
"no action needed" with Undo while it is not pushed. A row leaves the list when it is pushed and done. "Needs attention" stays separate.

Under the cards the pane lists "Answered, not pushed": the answers in the commits ahead of the upstream
(`git log --reverse @{u}..HEAD`: the subject and body of the commits `answer.py` wrote; nothing is stored in a data file), with an **Undo**
button per id. Undo runs `python3 scripts/answer.py --root <repoPath> [--offline] --undo D-1` and reloads. The script takes back only that
id: the decision block (or the timeline note of a task) is removed and the original `[[pending]]` block comes back; later answers stay. It adds a commit
and never resets or reverts. It refuses, and the pane shows the reason, when the answer is pushed (reverse it with a new question), when the block
was edited after the answer, when the id is not answered or the original block is not in the history; an answer to a recommended decision
(status change in place) cannot be undone. Without an upstream branch the list is empty.

## Automatic refresh

Two timers (`$.clock.every`), started at session start in a project directory only, cleared at `session.end` and when the mod is not
active. Tier 1 (`refreshSeconds`) is a local read: `pending.json` and `git rev-list` / `git log` for the unpushed answers; no fetch,
no pull, no writes. Tier 2 (`syncMinutes`) is the Refresh button: `scripts/sync.py`, then the same read. Both skip a tick while a
command runs (answer, undo, push, sync, tell, mark acted, withdraw), while a reason, note or text is being typed, and while
another timed run is still going (one guard, no overlap). After a failed sync the sync tier stops until Refresh is pressed
and the pane says "automatic sync paused after a failure; press Refresh"; the local tier goes on. The pane state is written only
when the data changed (no redraw otherwise). The header line reads `pending.json of <date> · refreshed hh:mm · synced hh:mm`
(local 24 h time, from the last read and the last successful sync).

It does not fetch or pull on its own more often than `syncMinutes`, does not run while the session is closed (no timers outside
a running session), does not retry a failed sync by itself, and does not rebuild anything locally: a pull that changes `scripts/`
or `threads/` makes `sync.py` rebuild the pages and commit them ("Rebuild thread pages after pull") only if they changed.

## Issues tab

The header has two buttons, `Decisions (N)` and `Issues (M)`; the selected one is bold and the choice is kept for the session.
The Decisions tab is the list above. The Issues tab lists the open issues of `pending.json` (`issues`), grouped by component
and ordered in progress, has a PR, tracked, untracked (oldest first in a state). A row has the number (a link), title, labels,
state, age, the thread and PR links, and who claimed it. Buttons:

- `Start` needs a second press (`Confirm start`; it lapses after 10 s, or when another issue, `Discuss` or a tab is chosen).
  The second press runs `scripts/issues.py --start N reviewer` and, after the 5 s debounce shared by several starts, submits one
  fixed message to the session (`Start work on issue N: ...`, only the number). If the message is refused, `Tell again` appears; the claim
  stays and `Release` takes it back.
- `Discuss` fills the prompt box with a fixed prompt about the issue number (no issue text). `Release` runs `--release N`.
- `New issue` fills the prompt box (does not submit) with the starter for a discussion with an agent, which creates the issue
  only after the reviewer confirmed the draft (`scripts/issues.py new ... --yes`). `Quick add`: a title and a one-line body, then
  the draft that the command prints without `--yes`, then `Create` (runs it with `--yes`) or `Cancel`. It has no component choice.
- **States.** `tracked`: the issue is an item of a thread of carto-flow-dev; `untracked`: it is in no thread; `in progress`: it is
  claimed (Start); `has PR`: an open PR closes it. A legend line at the top says so; each row is a bordered box whose color
  follows the state, with the title, a dim line (labels, age, thread and PR links, claimant, "deferred until"), then the buttons.
- **Findings** (an open PR but no thread; untracked for more than 30 days) are listed at the top of this tab, counted on its button,
  and not in the Needs attention list of the Decisions tab (`scope: "issues"` in `pending.json`). Each has its fix as buttons:
  `Add to thread` (`issues.py --track N --thread <slug>`, the slug of the thread that holds the PR; without one the finding
  asks for the slug and lists the threads), `Track in thread` (asks for the slug), `Defer 30 days` (`--defer N`: hides the finding
  until then; the issue stays in the list), `Close, not planned` (second press `Confirm close` within 10 s;
  `--close N --reason "not planned" --yes`).

## Syncing with the repository

Several agents may record answers in separate checkouts, so the pane keeps its checkout current:

- **Refresh** (and once at session start, after the file is first shown) runs `git fetch`, then `python3 scripts/sync.py --root <repoPath> [--offline]`, then reads `threads/pending.json` again.
  `sync.py` runs `git pull --rebase --autostash` (`--autostash` keeps uncommitted files of other sessions). Local answer commits contain generated
  files (thread pages, `digest.md`, `pending.json`) that the update workflow also rewrites, so the rebase can stop on them: if every conflicted
  file is generated, each step takes upstream's copy, the rebase continues, and at the end the pages are rebuilt from the thread files and committed
  ("Rebuild thread pages after rebasing local answers"). A conflict in any other file (a thread file) aborts the rebase and leaves everything as it was;
  the pane shows the script's text under the header and reads the file anyway. Without an upstream branch nothing is pulled.
- **Push** syncs the same way first, then runs `git push`; a failed pull stops before the push, a rejected push shows git's text.
- The header line reads `pending.json of <date> · N commits behind origin` (`up to date with origin` at 0; nothing about origin without an upstream). The count is `git rev-list --count HEAD..@{u}` after the fetch; there is no timer and no fetch loop.
- On the site, `.github/workflows/update.yml` also runs on a push to main that changes `threads/`, `scripts/`, `mods/` or the workflow, so a pushed answer reaches the pages within a minute.

Limits: the mod resolves conflicts only in generated files (the list `GENERATED` in `scripts/sync.py`) and never runs a destructive git command or pushes except through Push. Two answers to the same item conflict in the thread file: the sync stops with the rebase aborted and the error shown; resolve it by hand in the checkout. It does not watch the disk or the remote: the numbers are as of the last session start, Refresh or Push.

## Data: `threads/pending.json`

Written by `scripts/build_threads.py` beside `digest.md` (and so by `answer.py` and the update workflow): the open
items with id, kind, rank (display order), component and components, unblocks, waits, thread, title, question, recommendation, default, on_yes, on_no, link and its state, stale flag, brief; and the
status line of every thread; `approved` (the approved items waiting for action, with state, age, missing fact, note and recorded action) and `attention` (what is out of sync, with its fix command), both optional for older files. The mod reads it from the local checkout; if it is missing the pane says so
(run `python3 scripts/build_threads.py --root .` in the checkout, or pull after the update workflow ran).

## Options (`userConfig`)

| Option | Default | Meaning |
| --- | --- | --- |
| `repoPath` | empty | Absolute path of the local checkout of this repository. Empty: the mod stays inactive. |
| `projectPaths` | `carto-flow` | Comma-separated directory names or absolute paths. A name matches a folder of that name anywhere in the session's working directory path (`carto-flow` matches `/work/carto-flow/src`, not `carto-flow-dev`). |
| `offline` | off | Pass `--offline` to `answer.py` (build from the cached GitHub data). |
| `refreshSeconds` | 30 | Tier 1 of the automatic refresh: every this many seconds the pane re-reads `threads/pending.json` and the unpushed answer commits from the checkout. 0 = off. |
| `syncMinutes` | 5 | Tier 2: every this many minutes the pane does what Refresh does (`scripts/sync.py`, then a re-read). 0 = off. |
| `openPane` | off | Open the pane at session start. |

Set them in the config menu (each is a row), or in `pluginConfigs` of the settings.

## Isolation from other projects

At `session.start` the mod compares the session's working directory with `repoPath` and `projectPaths`. It is active only
inside the threads checkout or a configured project path. Otherwise it registers no command, sets no status text, and its pane hook
passes to the engine's own drawing: nothing is visible. Names are prefixed `carto-`. The mod reads files only in `repoPath`
and runs only `scripts/answer.py` and `scripts/sync.py` (which runs the git pull, rebase and rebuild) and the git commands `fetch`, `rev-list`, `log` and `push` there.

## Install from the marketplace

From a terminal session (a mod installed at user scope also loads in the desktop app's Code tab):

```
/plugin install carto-decisions --marketplace bright-fakl/carto-flow-dev
```

In the desktop app, where `/plugin` does not run: click + next to the prompt box, then Plugins, Add marketplace with `bright-fakl/carto-flow-dev`, then Add plugin. Set `repoPath` and `projectPaths` in the config menu afterwards.

## Load it

The mod is a folder; load it for one session:

    claude --plugin-dir /path/to/carto-flow-dev/mods/decisions-pane

or, for sessions the desktop app starts (no flag possible), name the folder in the environment of the app:

    CLAUDE_CODE_PLUGIN_DIRS=/path/to/carto-flow-dev/mods/decisions-pane

`/plugin install` is a terminal command and does not run in the desktop app's Code tab; this repository has no
`.claude-plugin/marketplace.json`, so there is no marketplace install yet.

## Checks

    claude plugin validate mods/decisions-pane
    claude plugin test mods/decisions-pane
    tsc -p <tsconfig>     # strict, with the engine's claude-code.d.ts; see the plugin-authoring skill

## Limitations

- Not verified in a running desktop session; the tests exercise the hooks and the tree on the terminal and desktop surfaces, not the paint.
- Answers are recorded one at a time. A comment is possible for No only (Yes/Done record without one; use `answer.py` for more).
- The pane does not show the full brief of long items beyond what fits; it is plain text.
- The status line and the pane update at session start, after a turn, after an answer and on Refresh, not when the files change on disk.
- `answer.py` without `offline` queries GitHub and can take several seconds; the call times out after 3 minutes.
