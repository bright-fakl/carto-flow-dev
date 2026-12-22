---
title: "Design of the thread system: reports, thread pages, decisions and the Decisions pane"
description: "Why the thread pages, ids, briefs, digest, answer command and desktop pane exist, what was considered, what went wrong, and the minimal kit to copy into another project."
outcome: "Reference document for reuse in other projects; nothing follows."
kind: exploration
topic: infra
project: carto-flow
date: 2026-12-22
status: no-action
closed: 2026-12-22 00:01
---

# Design of the thread system

This page records the design and the reasons behind it, so that another project can reuse the approach. It describes the state of 2026-12-22. The current rules for working in this repository are in `threads/WORKING-RULES.md`, and the data format is in `threads/README.md`. This page does not replace them.

## The problem

- Work ran on many issues and pull requests at the same time, mostly through short-lived agents. The reviewer's chat was one long thread in which all issues were interleaved, although the work has a tree shape: an issue has pull requests, follow-up issues, studies and decisions.
- Code was produced faster than it could be reviewed. The bottleneck is the reviewer's time and attention, not the number of agents.
- The visual check reports (one page per pull request or study) hold the evidence of one change. They do not give an overview, the decisions with their reasons, or the history of an issue and its related issues.
- The hand-maintained plan (one flat table) went stale: rows were appended and rarely corrected.
- No agent or session can be assumed to exist when something has to be picked up: sessions end, context is compacted, agents cannot be resumed after a restart, and the assistant may not be the same one.

## Requirements that came out of this

1. An overview of where things stand, and the means to revisit the timeline, the decisions and the related items of one issue quickly.
2. The reviewer acts on open items by answering short questions. The chat carries only the points that matter; details live in pages.
3. Nothing needed to act may depend on an agent or session: a fresh session, a fresh agent or the reviewer alone must be able to pick up any item.
4. Convenience: going through decisions interactively, with back and forth on an open question, must stay possible, at a token cost close to one session per working period and not one per decision.
5. The least possible hand-maintained state, so that it cannot go stale unnoticed.
6. Views by status, by component, by time, by release and by decision.
7. The interface decides whether this is an improvement. Judge it on real data before adopting it.

## Principles

- **The repository is the source of truth.** Decisions, briefs, working rules and state are files under version control, published as static pages. Chat, scratch directories and an agent's memory are not records.
- **Generate what can be derived.** Pull request state, CI result, merge dates, issue state, titles and labels come from GitHub at build time. Only decisions, pending questions and short notes are written by hand.
- **Hand-written entries are append-only and dated,** so they cannot become wrong, only incomplete. Incompleteness is made visible: a thread page warns when GitHub shows newer activity than the last hand-written entry, a pending question whose pull request or issue is closed is flagged, and an open pull request that belongs to no thread gets a badge.
- **A fact without a source says "not recorded".** The system never invents a decision or a reason. A decision that exists only in the working session is tagged as such.
- **Workers are short-lived and start from a brief.** A task ends with a pull request, a report and a thread update. Discussion happens in a coordinator session, not with the worker that produced the question.
- **The record comes before the action.** Whoever receives an answer records it first.

## Architecture

| Piece | What it is | Why |
|---|---|---|
| Report pages | One folder per pull request or study with `summary.md` (frontmatter, figures, code) | Evidence of one change; stable URLs that issues and pull requests link to, so the folders are never moved |
| Thread files | One `thread.toml` per issue tree: components, type, release, issues, pull requests, reports, decisions, pending items, a cold-start section, timeline notes | The tree structure of the work, and the only hand-written layer |
| Generated pages | Overview, by component, timeline, by release, decision log, one page per thread | The same data, grouped differently, at no extra upkeep |
| Pending items with ids | Questions `D-n` and tasks `T-n`, never reused, each with a recommendation, what happens on yes and on no, the default if unanswered, a dependency (`after`) and an action brief | A short reply such as `D-3 yes` is enough to act; the brief makes the item executable by anyone |
| Action brief | Repositories, branch and pull request, evidence links, files, how to reproduce, acceptance conditions, link to the working rules | Replaces the memory of whoever asked |
| Cold-start section | State derived from GitHub plus hand-written done, next, reproduce, risks and binding decisions | A new agent or person can continue a thread without the history |
| Digest | A compact generated text file: how to answer, pending items, one line per thread | The first file a fresh session reads, a few thousand tokens |
| Answer command | One script call records an answer, moves the item to the decision log, rebuilds and commits | Makes recording cheap, so it happens |
| Working rules | One file in the repository for all agents | Rules in a scratch directory or in a memory file disappear |
| Decisions pane | A desktop mod showing the open items as cards with buttons that call the answer command | Answering without a session, and with an overview in view |

The build runs in the same scheduled workflow as the report index, so the pages follow the state of GitHub within the hour. The thread build step may fail without blocking the report index.

## The review workflow

1. A worker finishes and leaves a pull request, a report and a thread update with its open questions and briefs.
2. The reviewer opens the overview or the pane and sees what waits, ordered by component, decisions first, blocked items last.
3. The reviewer answers by id, in any session or in the pane, or edits one line in the thread file. Several answers fit in one message.
4. The answer is recorded in the thread file (status decided, date, who decided) and committed. Until then it is not binding and the item stays open.
5. The next piece of work starts from the thread page and the brief. A coordinator session may start it, a person may paste the brief into a fresh session, or the pane's Discuss button may open the conversation.

## Alternatives considered

- **One session per decision.** Loses context each time and costs tokens. Replaced by batching decisions in one coordinator session, made safe by recording each answer as it is given.
- **Resuming the agent that asked.** Not reliable: agents are gone after a restart. The brief replaces this.
- **Answering by comment on GitHub.** Attractive because it needs no session and works from a phone. Not built; the builder could read comments of the reviewer's account and mark items decided.
- **Ids per thread.** Global ids are shorter to type in a reply.
- **Moving or renaming report folders into a tree.** Would break published links. A metadata layer and generated views give the tree without moving anything.
- **Rebuilding old closed threads.** Only the skeleton can be recovered reliably (issue, pull requests, reports, dates, outcome). Reasons for decisions are recoverable only where an issue comment, pull request body or report states them. Active threads were filled in; closed ones appear as a line with links.
- **Recording finished tasks as decisions.** Rejected: a merge is visible from GitHub and the timeline.
- **A live "running agents" list on a published page.** Not derivable and goes stale at once. Kept to the chat.

## The Decisions pane (desktop mod)

- It reads a generated `pending.json` and shows cards grouped by component. Buttons call the answer command directly; Discuss fills the prompt box and leaves sending to the reviewer; a footer offers a push when recorded answers are ahead of the remote.
- A scope guard keeps it inactive in any session outside the configured project folders, and every name is prefixed. Install it at the local (project, personal) scope.
- Reading the working directory, running a process, a text input and filling the prompt are available in the API; a collapsible element is not, so the brief toggle is a button with state.

## What went wrong, and what to do differently

- **A silent guard is hard to debug.** The mod stayed inactive with no message. Write the reason for an inactive state to the debug log.
- **Option storage differs from the prose in the docs.** Plugin options are stored under `pluginConfigs[<plugin>].options`, not directly under the plugin key; check the types file, not a prose line.
- **Two copies of one plugin.** A folder named in the environment and an installed copy of the same name conflict, and the installed one fails to load. Use one route.
- **Split setups.** With the desktop app on Windows and the CLI in WSL, the app keeps its own settings folder. Project-level plugin settings of a WSL session cannot be changed in the app, so install from a terminal inside WSL. The app showed no add-marketplace option in the version used; the CLI route worked.
- **Evidence left in scratch directories.** Prototype code and scripts behind figures were found only in session scratch folders. Save one-off scripts next to their report, keep prototypes that patch library code as a pushed branch or tag in the library repository, and keep reusable checks as development tools in the library repository.
- **A recommendation recorded as a decision.** An early draft listed an unanswered recommendation as decided. Decisions carry a status (decided, recommended, rejected) and who decided.
- **Public repository hygiene.** Reports and thread files are public: no local paths, logs, tracebacks, personal names or data of a private study. The builder warns about local and scratch paths in thread files and reports.
- **Concurrent writers.** The scheduled workflow commits generated files, so a local answer commit can meet a rejected push. Pull with rebase before pushing.

## The minimal kit for another project

1. A repository that publishes static pages (GitHub Pages), with one folder per report and `summary.md` frontmatter (title, description, kind, topic, project, date; for pull requests also the number and branch).
2. A thread file per issue tree and a stdlib-only builder that queries GitHub once per repository and writes the overview, component, timeline, release, decision and thread pages, a digest and a machine-readable list of open items.
3. Ids for pending items, a recommendation and a default for each, and a brief that makes the item executable by someone with no other context.
4. An answer script that records an answer and commits it.
5. A working-rules file in the repository, referenced by every brief.
6. The scheduled workflow that rebuilds the pages, with the thread step allowed to fail.
7. Optionally the pane mod, installed per project, with a scope guard.

Start with the overview, one real thread page and the decision list, judge them on real data, and add the rest when they prove their worth.

## Not verified

- The GitHub-comment answer route does not exist yet.
- The pane was judged by the reviewer in the desktop app only; its layout could not be screenshotted in this work.
- The token cost of the coordinator workflow was reasoned, not measured.
