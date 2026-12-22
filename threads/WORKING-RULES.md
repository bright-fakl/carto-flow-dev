# Working rules

Rules for anyone, person or agent, who works on carto-flow (`bright-fakl/carto-flow`) and its reports
(this repository, `bright-fakl/carto-flow-dev`). They are written to be followed from a cold start: the
thread pages (`threads/`) and this file are the source of truth, not any chat or session. If something
you need is not in a page, a PR, an issue or a report, treat it as not recorded and ask the reviewer.

## Roles

- The reviewer decides what is merged and which design is chosen. Nothing is merged without the reviewer's
  explicit decision, and nothing is merged automatically (no auto-merge, no merge on green CI).
- In an agent session, work on an issue (implementation, tests, report, PR) is handed to a subagent. The coordinator
  session stays available to the reviewer and keeps the thread files and approvals up to date.
- A decision asked of the reviewer is recorded as a pending question in a thread file when it is asked, with the
  measurements in its brief or in a report. Chat carries the discussion and a pointer to the question, not the only
  copy of it.
- Whoever does the work (person or agent) proposes, implements, tests and reports. A recommendation is not a
  decision: it stays marked "recommended" in the thread file until the reviewer decides.

## Open items in the thread files

- Put the primary component first in a thread's `components`; the display groups by it.
- Set `after` on a pending item when it depends on another open item or thread (an id or a thread slug); a task waits, a question stays answerable.
- Never set `priority` on a thread unless the reviewer asked for it.
- A pushed answer is reversed with a new question, not undone (`answer.py --undo` only works before the push).
- The order rule is in `threads/README.md`; do not order items by hand in the thread file.

## Report status

- When you open a PR or issue that follows an exploration or proposal, set that page to `led-to` (or `superseded`; or `no-action` with an `outcome:` line) in the same change, and give it a `related:` link to its successor: `python3 scripts/build_visual_checks_index.py --root . --set-status <folder> led-to`. The rules are in the docstring of that script.
- When you finish a study whose follow-up is not decided yet, leave it `open`.

## Code

- Find the root cause. No workarounds, tricks or patches that only suit the data in the issue, and no special
  casing in a pipeline to hide a defect of a lower function. A fast path, if any, is keyed on geometric
  properties and gives the same answer as the general path.
- Reproduce first. Then test other inputs too (other datasets, with and without a flow pre-morph, other
  projections), so the fix is for the defect and not for one case. Check that the metric used is not too narrow.
- Avoid over-engineering. Keep new features easy to remove. Do not run inputs a method cannot or barely handles.
- US spelling. Concise, explicit, factual prose; no emojis, no vague references.
- Docstrings and docs describe behavior only: no result tables, PR or issue references, or decision history.
- Add tests, and a CHANGELOG entry under [Unreleased] for anything a user can notice. Docstring examples must
  run (`pytest --doctest-modules`; CI checks them).
- Never put a person's name, an e-mail address, a local path, a log or a traceback in anything published
  (code, PR text, reports, thread files). The study for the web tool (issue 92, pending) is not published.

## Running things

- Work in your own git worktree, on a new branch off `origin/main` (`git fetch origin` first). Do not touch other
  worktrees.
- The machine has 16 cores and 7 GB of RAM, shared with other work: at most 2 threads per process
  (`NUMBA_NUM_THREADS=2 OMP_NUM_THREADS=1`), no pytest-xdist, no oversized inputs. Run independent slow commands side
  by side (two or three processes) and keep scripts to about a minute. Use `MPLBACKEND=Agg TQDM_DISABLE=1` for scripts.
- Put the source directory on `PYTHONPATH` (`export PYTHONPATH=$PWD/src`) and use the project's virtual environment.
- Before pushing: run only the affected tests, `python -m mypy`, and pre-commit (after `git add`; run it twice
  so that the second run is clean). CI runs the full suite. Do not wait for CI and do not poll it.
- No bare `git stash` / `git stash pop`. No force push. Push only your own branch.
- Temporary files go in a scratch directory outside the repositories. Anything a decision or a claim rests on must
  be saved in a repository (report page, PR, issue, thread file) before the work is called done: scripts, tables and
  figures that exist only in a scratch directory are lost.
- If `gh issue view` or `gh pr edit` fail in your environment, use `gh api` (`repos/bright-fakl/carto-flow/issues/<n>`).

## Pull requests and reports

1. A pushed branch and a pull request against main (or the base named in the task). The PR body says what was wrong or
   missing, what changed, what is verified and what is not covered. It ends with the attribution line
   `Generated with [Claude Code](https://claude.com/claude-code)` when the work was done with it. Commit messages end
   with the co-author trailer used in the history of the repository.
2. Every PR gets a report page in this repository, with figures or without: a directory `<subject>/` with
   `summary.md` and its figures. Frontmatter: `title`, `description`, `kind` (pr, exploration, proposal), `pr`, `url`,
   `topic`, `project`, `branch`, `base`, `date`, `before`, `after`, `inputs`. See `README.md` for the fields.
   Include representative code: the call a user would make.
3. Every change of results needs before/after figures side by side, with the input outline shown beside each result,
   for the reviewer to judge. A report states what was measured on which inputs, and what was not.
4. Publish a report by pushing it to `main` of this repository and running the `Update` workflow (`update.yml`; it also
   runs hourly and rebuilds the index and the thread pages). Check that the page loads at its URL before linking it.
5. Never rename a report directory: links use it.
6. Do not merge anything. Report the PR number, the root cause or design in a few sentences, what you verified and how,
   what you did not, and any decision that is the reviewer's. If the right fix needs a design decision with real
   alternatives, or the issue is wrong, say so instead of guessing.

## Threads and decisions

A thread (`threads/<slug>/thread.toml`) groups the issues, PRs and reports of one piece of work. See `threads/README.md`.

- Questions for the reviewer are `[[pending]]` entries with an id (`D-n`) and tasks for the reviewer have an id (`T-n`).
  Ids are never reused. Each carries an action brief: what to do on yes and on no, where the code and evidence are,
  how to reproduce, and the acceptance conditions. A brief must be enough for a person or an agent that has no other
  context.
- When you open a pull request, add its review task in the same change: put the PR into the thread as an item, then run
  `python3 scripts/answer.py --add-task pr:N` (optionally with a title). It adds `T-n` with `ref = "pr:N"` and a brief
  skeleton; replace every TODO line of the brief (repositories, PR, what it does, what to check, CI, what follows the merge).
  The build lists an open PR without a review task under Needs attention, and warns while the brief still says TODO. A PR
  that needs no review task has `ignore = true` on its `[[items]]` entry.
- Issues: agents never create an issue without first showing the reviewer the draft (title, body, labels, thread) in chat and
  getting a confirmation. They use `python3 scripts/issues.py new ...` (without `--yes` it only prints the draft; run it with
  `--yes` after the confirmation) so that the issue is added to a thread, and never put local paths, e-mail addresses or the
  excluded issue (see `EXCLUDED_ISSUES`) into the text. Work on an issue is claimed with `scripts/issues.py --start N "name"`
  and recorded with `--done N "what"`; an issue with an open PR belongs in a thread.
- The reviewer answers with the id: `D-3 yes`, `D-3 no, <comment>`, `T-2 merge`, in any chat or session. Whoever
  receives the answer carries out the brief and records it with `python3 scripts/answer.py D-3 yes "comment"` in this
  repository (see `threads/README.md`): a question moves from `[[pending]]` to `[[decisions]]` with the same id, a date,
  `status = "decided"` and `by`; a task is removed from `[[pending]]`; both get an approval until the action is recorded.
- An answer means "approved", not "done". The digest lists approved items first ("Approved, waiting for action"). An agent
  that receives an approval (a message "Approvals recorded: ..." or an item in the digest) acts on the action text recorded
  in the digest or the `[[approvals]]` block, not on the current thread text. Claim it first
  (`python3 scripts/answer.py --start D-3 "name"`; if someone else holds it, stop), do the work, verify the fact (a merge:
  CI green and mergeable, then merged), and then record `python3 scripts/answer.py --acted D-3 "what was done"`. If it cannot
  be done, record why with `--note D-3 "..."` and tell the reviewer; release the claim with `--release D-3`. A PR task
  closes only when GitHub shows the PR merged. Never mark an item done without the fact.
- At the start of a session read `threads/digest.md` (generated): Needs attention, approved items, the open items, a line per
  thread, how to answer. Handle approved items that are older than 4 hours (marked stale) before new work. `python3
  scripts/answer.py --check` lists everything that is out of sync, with the fix for each.
- A decision has a date, a reason and a link to its source (a PR, an issue or a report). If no repository source states
  it but it was agreed in conversation, set `by = "from the working session"`, and save the supporting evidence in a
  report. A proposal not yet decided is `status = "recommended"`.
- Keep the section "Picking this up cold" of a thread current when the state changes: what is done, what is next, how to
  reproduce, known risks.
- Bump `updated` in the thread file when you have checked the page. The build warns when GitHub or a report shows newer
  activity than the last hand-written entry.
