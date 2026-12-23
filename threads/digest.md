# Threads digest

Generated 2026-12-23 from the thread files and GitHub. Source of truth: the thread pages (https://bright-fakl.github.io/carto-flow-dev/threads/) and the working rules.

## How to answer

Reply with ids in any chat or session, several per message: `D-3 yes`, `D-4 no, <comment>`, `T-2 merge`.
Record an answer in the repository with `python3 scripts/answer.py D-3 yes "comment"` (carto-flow-dev), then push.
Working rules: https://github.com/bright-fakl/carto-flow-dev/blob/main/threads/WORKING-RULES.md

## Needs attention (2)

- issue #328 has an open PR (#330) but is in no thread. Fix: `python3 scripts/issues.py --track 328 --thread <slug>`
- issue #90 has been in no thread for 76 days. Fix: `python3 scripts/issues.py --track 90 --thread <slug> (or --defer 90, or --close 90 --reason "not planned" --yes)`

## Approved, waiting for action (1)

The reviewer answered these; the action is not done yet. Act on the recorded text below (not on the current thread text), verify it, then record `python3 scripts/answer.py --acted ID "what was done"`. Claim first with `--start ID "who"`; on a failure record `--note ID "why"`. Stale after 4 hours. Never mark done without the fact.

### D-20 (approved, yes under 1 h ago): Follow up on PR 400: fix laea/aeqd and rotated views in animations, and leave interrupted, transverse and oblique projections?
- Thread: [Tile layout on the sphere](https://bright-fakl.github.io/carto-flow-dev/threads/sphere-tiles/)
- Action to take (recorded when approved): A PR after 399 fixes the laea and aeqd fill and cuts animation frames after interpolation, just before drawing.
- Missing: no action recorded

## Waiting for you (6)

Ordered by component (priority if set, then components with unblocked work, then those that unblock most items, then oldest); within a component decisions before tasks, blocked last, oldest first.

**flow** (4 open)

### D-23: File an issue: a landmark exactly on a collapsed region with a weight above 0 raises GEOSException, flat and sphere?
- Thread: [Flow cartogram on the sphere: tiny and collapsed regions](https://bright-fakl.github.io/carto-flow-dev/threads/flow-sphere-defects/)
- Recommendation: Yes: a small existing defect found while fixing 359.
- If unanswered: Do nothing until the reviewer answers.
- If yes: A draft of the issue is shown to the reviewer before it is created.
- If no: Nothing is filed.
- Brief (start; full text on the thread page): Found by the agent working on issue #359 (PR #402). It raises in the flat projection too, so PR 402 does not change it. With weight 0, or landmarks elsewhere, it works. Not verified independently.

### D-25: 361: fix it by lowering the area floor for regions with a positive value, in 3.0.0?
- Thread: [Flow cartogram on the sphere: tiny and collapsed regions](https://bright-fakl.github.io/carto-flow-dev/threads/flow-sphere-defects/) [#361](https://github.com/bright-fakl/carto-flow/issues/361)
- Recommendation: Yes: a few lines that fix the reported case.
- If unanswered: Do nothing until the reviewer answers.
- If yes: An agent opens a PR with this fix, docs of error_floor, before/after figures and tests; after PR 402, which touches the same data.
- If no: Say whether to leave it, only report it, or wait until after 3.0.0.
- Brief (start; full text on the thread page): Cause: MorphOptions.error_floor (default 1e-3) raises small target areas, in the error and stopping test and in the target of component_scaling="flow". Antarctica stops at the floor, 9.7 times its target, and reads as o... Fix measured: Antarctica 1.08x, Falklands 1.02x, 288 instead of 420 iterations.

### D-26: Draft issues for three flow problems seen during the 361 study?
- Thread: [Flow cartogram on the sphere: tiny and collapsed regions](https://bright-fakl.github.io/carto-flow-dev/threads/flow-sphere-defects/)
- Recommendation: Yes: record them without widening the 361 fix.
- If unanswered: Do nothing until the reviewer answers.
- If yes: Each is reproduced, then its issue draft is shown to the reviewer before it is created.
- If no: Say which to file, if any.
- Brief (start; full text on the thread page): On main, reported by the study, not verified independently: - a region far below one grid cell that is not its own landmass does not reach its target.

### T-14: Review and merge PR 402: regions collapsed to a point work on the sphere
- Thread: [Flow cartogram on the sphere: tiny and collapsed regions](https://bright-fakl.github.io/carto-flow-dev/threads/flow-sphere-defects/) [#402](https://github.com/bright-fakl/carto-flow/pull/402)
- Expected: Review, then press merge.
- Brief (start; full text on the thread page): PR: #402, regions collapsed to a point on the sphere, open (fix/sphere-collapsed-region into main). Carries out D-13. Closes #359. What it does: flow and Voronoi on the sphere accept a value-0 region collapsed to a point; Voronoi also accepts one with a weight above 0. Results without collapsed regions are identical to main.

**symbol-centroid** (1 open)

### D-24: 365: implement oriented boxes on the sphere in one PR, for 3.0.0?
- Thread: [Rectangles: ellipses and the sphere](https://bright-fakl.github.io/carto-flow-dev/threads/rectangles-followups/) [#365](https://github.com/bright-fakl/carto-flow/issues/365)
- Recommendation: Yes: the prototype works and the size is moderate.
- If unanswered: Do nothing until the reviewer answers.
- If yes: An agent implements it in one PR, after the open sphere PRs, and corrects the error message.
- If no: Say whether to do it after 3.0.0, or keep the error and only correct its message.
- Brief (start; full text on the thread page): Prototype: oriented boxes with a separating-axis test work in centroid and packing. At default spacing no overlaps on US states and Europe, 1-2 pairs of about 1% on the world; with spacing=0, 12-17 world pairs, up to 7%... The small alternative (auto keeps boxes on a plane) needs more than it seems: with projection="EPSG:8857" the bundled world data is laid out, but to_geodataframe() raises for lon/lat input because one symbol lies beyond...

**symbol-tiles** (1 open)

### T-12: Review and merge PR 399: view= takes a geometry, plot_tiling draws on a globe
- Thread: [Tile layout on the sphere](https://bright-fakl.github.io/carto-flow-dev/threads/sphere-tiles/) [#399](https://github.com/bright-fakl/carto-flow/pull/399)
- Expected: Review, then press merge.
- Brief (start; full text on the thread page): PR: #399, open (feat/globe-view-geometry into main, head 77661bf). Carries out D-16 as changed by D-19. Part of #311. What it does: orthographic(center) returns a projection centered on (lon, lat) or a geometry, for every projection= argument. plot_tiling has no view=; with an orthographic projection a sphere tile layout draws ocean, g...

## Threads

- [Code audit before 3.0.0](https://bright-fakl.github.io/carto-flow-dev/threads/code-audit/): Open
- [Documentation audit before 3.0.0](https://bright-fakl.github.io/carto-flow-dev/threads/docs-audit/): Open
- [Flow cartogram on the sphere: tiny and collapsed regions](https://bright-fakl.github.io/carto-flow-dev/threads/flow-sphere-defects/): Waiting for you; open #402 (ready, CI running); waiting: D-23, T-14, D-25, D-26
- [Rectangles in the centroid and packing layouts](https://bright-fakl.github.io/carto-flow-dev/threads/rectangles/): Done
- [Rectangles: ellipses and the sphere](https://bright-fakl.github.io/carto-flow-dev/threads/rectangles-followups/): Waiting for you; waiting: D-24
- [Release 3.0.0: remaining steps](https://bright-fakl.github.io/carto-flow-dev/threads/release-3-0-0/): Open
- [Tile layout on the sphere](https://bright-fakl.github.io/carto-flow-dev/threads/sphere-tiles/): Waiting for you; open #399 (ready, CI passing); waiting: T-12
- [Test audit before 3.0.0](https://bright-fakl.github.io/carto-flow-dev/threads/test-audit/): Open
- [Thread system and workflow](https://bright-fakl.github.io/carto-flow-dev/threads/thread-system/): Done
- [Voronoi cartogram on the sphere](https://bright-fakl.github.io/carto-flow-dev/threads/voronoi-sphere/): Done
