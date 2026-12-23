# Threads digest

Generated 2026-12-23 from the thread files and GitHub. Source of truth: the thread pages (https://bright-fakl.github.io/carto-flow-dev/threads/) and the working rules.

## How to answer

Reply with ids in any chat or session, several per message: `D-3 yes`, `D-4 no, <comment>`, `T-2 merge`.
Record an answer in the repository with `python3 scripts/answer.py D-3 yes "comment"` (carto-flow-dev), then push.
Working rules: https://github.com/bright-fakl/carto-flow-dev/blob/main/threads/WORKING-RULES.md

## Needs attention (2)

- issue #328 has an open PR (#330) but is in no thread. Fix: `python3 scripts/issues.py --track 328 --thread <slug>`
- issue #90 has been in no thread for 76 days. Fix: `python3 scripts/issues.py --track 90 --thread <slug> (or --defer 90, or --close 90 --reason "not planned" --yes)`

## Approved, waiting for action (2)

The reviewer answered these; the action is not done yet. Act on the recorded text below (not on the current thread text), verify it, then record `python3 scripts/answer.py --acted ID "what was done"`. Claim first with `--start ID "who"`; on a failure record `--note ID "why"`. Stale after 4 hours. Never mark done without the fact.

### D-20 (approved, yes under 1 h ago): Follow up on PR 400: fix laea/aeqd and rotated views in animations, and leave interrupted, transverse and oblique projections?
- Thread: [Tile layout on the sphere](https://bright-fakl.github.io/carto-flow-dev/threads/sphere-tiles/)
- Action to take (recorded when approved): A PR after 399 fixes the laea and aeqd fill and cuts animation frames after interpolation, just before drawing.
- Missing: no action recorded

### D-22 (in-progress, yes under 1 h ago): 365: start with a prototype study of oriented boxes on the sphere, before any PR?
- Thread: [Rectangles: ellipses and the sphere](https://bright-fakl.github.io/carto-flow-dev/threads/rectangles-followups/)
- Action to take (recorded when approved): An agent prototypes oriented boxes with a separating-axis test in the centroid and packing layouts, outside the library, and publishes figures, measurements and a size estimate.
- Missing: in progress, not yet recorded as done
- In progress by: coordinator session (subagent)

## Waiting for you (3)

Ordered by component (priority if set, then components with unblocked work, then those that unblock most items, then oldest); within a component decisions before tasks, blocked last, oldest first.

**flow** (2 open)

### D-23: File an issue: a landmark exactly on a collapsed region with a weight above 0 raises GEOSException, flat and sphere?
- Thread: [Flow cartogram on the sphere: tiny and collapsed regions](https://bright-fakl.github.io/carto-flow-dev/threads/flow-sphere-defects/)
- Recommendation: Yes: a small existing defect found while fixing 359.
- If unanswered: Do nothing until the reviewer answers.
- If yes: A draft of the issue is shown to the reviewer before it is created.
- If no: Nothing is filed.
- Brief (start; full text on the thread page): Found by the agent working on issue #359 (PR #402). It raises in the flat projection too, so PR 402 does not change it. With weight 0, or landmarks elsewhere, it works. Not verified independently.

### T-14: Review and merge PR 402: regions collapsed to a point work on the sphere
- Thread: [Flow cartogram on the sphere: tiny and collapsed regions](https://bright-fakl.github.io/carto-flow-dev/threads/flow-sphere-defects/) [#402](https://github.com/bright-fakl/carto-flow/pull/402)
- Expected: Review, then press merge.
- Brief (start; full text on the thread page): PR: #402, regions collapsed to a point on the sphere, open (fix/sphere-collapsed-region into main). Carries out D-13. Closes #359. What it does: flow and Voronoi on the sphere accept a value-0 region collapsed to a point; Voronoi also accepts one with a weight above 0. Results without collapsed regions are identical to main.

**symbol-tiles** (1 open)

### T-12: Review and merge PR 399: view= takes a geometry, plot_tiling draws on a globe
- Thread: [Tile layout on the sphere](https://bright-fakl.github.io/carto-flow-dev/threads/sphere-tiles/) [#399](https://github.com/bright-fakl/carto-flow/pull/399)
- Expected: Review, then press merge.
- Brief (start; full text on the thread page): PR: #399, open (feat/globe-view-geometry into main, head 77661bf). Carries out D-16 as changed by D-19. Part of #311. What it does: orthographic(center) returns a projection centered on (lon, lat) or a geometry, for every projection= argument. plot_tiling has no view=; with an orthographic projection a sphere tile layout draws ocean, g...

## Threads

- [Code audit before 3.0.0](https://bright-fakl.github.io/carto-flow-dev/threads/code-audit/): Open
- [Documentation audit before 3.0.0](https://bright-fakl.github.io/carto-flow-dev/threads/docs-audit/): Open
- [Flow cartogram on the sphere: tiny and collapsed regions](https://bright-fakl.github.io/carto-flow-dev/threads/flow-sphere-defects/): Waiting for you; open #402 (ready, CI running); waiting: D-23, T-14
- [Rectangles in the centroid and packing layouts](https://bright-fakl.github.io/carto-flow-dev/threads/rectangles/): Done
- [Rectangles: ellipses and the sphere](https://bright-fakl.github.io/carto-flow-dev/threads/rectangles-followups/): Open
- [Release 3.0.0: remaining steps](https://bright-fakl.github.io/carto-flow-dev/threads/release-3-0-0/): Open
- [Tile layout on the sphere](https://bright-fakl.github.io/carto-flow-dev/threads/sphere-tiles/): Waiting for you; open #399 (ready, CI running); waiting: T-12
- [Test audit before 3.0.0](https://bright-fakl.github.io/carto-flow-dev/threads/test-audit/): Open
- [Thread system and workflow](https://bright-fakl.github.io/carto-flow-dev/threads/thread-system/): Done
- [Voronoi cartogram on the sphere](https://bright-fakl.github.io/carto-flow-dev/threads/voronoi-sphere/): Done
