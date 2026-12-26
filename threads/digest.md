# Threads digest

Generated 2026-12-26 from the thread files and GitHub. Source of truth: the thread pages (https://bright-fakl.github.io/carto-flow-dev/threads/) and the working rules.

## How to answer

Reply with ids in any chat or session, several per message: `D-3 yes`, `D-4 no, <comment>`, `T-2 merge`.
Record an answer in the repository with `python3 scripts/answer.py D-3 yes "comment"` (carto-flow-dev), then push.
Working rules: https://github.com/bright-fakl/carto-flow-dev/blob/main/threads/WORKING-RULES.md

## Needs attention (2)

- issue #328 has an open PR (#330) but is in no thread. Fix: `python3 scripts/issues.py --track 328 --thread <slug>`
- issue #90 has been in no thread for 79 days. Fix: `python3 scripts/issues.py --track 90 --thread <slug> (or --defer 90, or --close 90 --reason "not planned" --yes)`

## Approved, waiting for action (2)

The reviewer answered these; the action is not done yet. Act on the recorded text below (not on the current thread text), verify it, then record `python3 scripts/answer.py --acted ID "what was done"`. Claim first with `--start ID "who"`; on a failure record `--note ID "why"`. Stale after 4 hours. Never mark done without the fact.

### D-71 (in-progress, no under 1 h ago): Accept PR 477, which closes rounding gaps when cells are read, not where they are made?
- Thread: [Map model: one representation for plane and sphere](https://bright-fakl.github.io/carto-flow-dev/threads/map-model/)
- Action to take (recorded when approved): Hold PR 477; an agent makes neighboring cells share their border points where they are computed.
- Missing: in progress, not yet recorded as done
- Reviewer comment: fix at the source; PR 477 held
- In progress by: agent

### D-74 (in-progress, yes under 1 h ago): File the failure of a second Voronoi cartogram from the cell table of a premorphed world run?
- Thread: [Map model: one representation for plane and sphere](https://bright-fakl.github.io/carto-flow-dev/threads/map-model/)
- Action to take (recorded when approved): Reproduce it and file an issue for 3.0.0.
- Missing: in progress, not yet recorded as done
- Reviewer comment: approved in chat; an agent also fixes it
- In progress by: agent

## Waiting for you (2)

Ordered by component (priority if set, then components with unblocked work, then those that unblock most items, then oldest); within a component decisions before tasks, blocked last, oldest first.

**flow** (2 open)

### T-56: Review and merge PR 477: second Voronoi of a cell table (469)
- Thread: [Map model: one representation for plane and sphere](https://bright-fakl.github.io/carto-flow-dev/threads/map-model/) [#477](https://github.com/bright-fakl/carto-flow/pull/477)
- Expected: Review, then press merge.
- Brief (start; full text on the thread page): PR: #477, open. Report page slug: sphere-voronoi-cell-table. What to check: with premorph, single cells differ by up to 0.9 %; the cell table still warns about edges that do not match.

### T-59: Review and merge PR 480: compaction borders no longer cross or stall (475)
- Thread: [Map model: one representation for plane and sphere](https://bright-fakl.github.io/carto-flow-dev/threads/map-model/) [#480](https://github.com/bright-fakl/carto-flow/pull/480)
- Expected: Review, then press merge.
- Brief (start; full text on the thread page): PR: #480, open, branch fix/compaction-connected-crossing to main. Report page slug: compaction-almost-touching-borders. What it does: tests for crossing borders after they are divided again, and ties nearly touching vertices so the descent does not stall.

## Reports that may need closing (2)

- sphere-grid-study: issues #418 closed; close with `python3 scripts/build_visual_checks_index.py --root . --set-status sphere-grid-study led-to`
- sphere-outline-representation: issues #417 closed; close with `python3 scripts/build_visual_checks_index.py --root . --set-status sphere-outline-representation led-to`

## Threads

- [Code audit before 3.0.0](https://bright-fakl.github.io/carto-flow-dev/threads/code-audit/): Open
- [Documentation audit before 3.0.0](https://bright-fakl.github.io/carto-flow-dev/threads/docs-audit/): Open
- [Flow cartogram on the sphere: tiny and collapsed regions](https://bright-fakl.github.io/carto-flow-dev/threads/flow-sphere-defects/): Done
- [Map model: one representation for plane and sphere](https://bright-fakl.github.io/carto-flow-dev/threads/map-model/): Waiting for you; open #480 (ready, CI running), #477 (ready, CI running); waiting: T-56, T-59
- [Rectangles in the centroid and packing layouts](https://bright-fakl.github.io/carto-flow-dev/threads/rectangles/): Done
- [Rectangles: ellipses and the sphere](https://bright-fakl.github.io/carto-flow-dev/threads/rectangles-followups/): Open
- [Release 3.0.0: remaining steps](https://bright-fakl.github.io/carto-flow-dev/threads/release-3-0-0/): Open
- [Tile layout on the sphere](https://bright-fakl.github.io/carto-flow-dev/threads/sphere-tiles/): Open
- [Test audit before 3.0.0](https://bright-fakl.github.io/carto-flow-dev/threads/test-audit/): Open
- [Thread system and workflow](https://bright-fakl.github.io/carto-flow-dev/threads/thread-system/): Done
- [Voronoi cartogram on the sphere](https://bright-fakl.github.io/carto-flow-dev/threads/voronoi-sphere/): Done
