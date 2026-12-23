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

### D-19 (in-progress, yes under 1 h ago): Map plots take projection= (with orthographic(center) for a globe), globe functions take view=?
- Thread: [Tile layout on the sphere](https://bright-fakl.github.io/carto-flow-dev/threads/sphere-tiles/)
- Action to take (recorded when approved): PR 399 is changed to this rule: plot_tiling loses view= and draws a globe for an orthographic projection, orthographic(center) is added, and orthographic views are cut at the horizon.
- Missing: in progress, not yet recorded as done
- In progress by: coordinator session (subagent changing PR 399)

### D-20 (approved, yes under 1 h ago): Follow up on PR 400: fix laea/aeqd and rotated views in animations, and leave interrupted, transverse and oblique projections?
- Thread: [Tile layout on the sphere](https://bright-fakl.github.io/carto-flow-dev/threads/sphere-tiles/)
- Action to take (recorded when approved): A PR after 399 fixes the laea and aeqd fill and cuts animation frames after interpolation, just before drawing.
- Missing: no action recorded

## Waiting for you (2)

Ordered by component (priority if set, then components with unblocked work, then those that unblock most items, then oldest); within a component decisions before tasks, blocked last, oldest first.

**symbol-centroid** (1 open)

### D-22: 365: start with a prototype study of oriented boxes on the sphere, before any PR?
- Thread: [Rectangles: ellipses and the sphere](https://bright-fakl.github.io/carto-flow-dev/threads/rectangles-followups/) [#365](https://github.com/bright-fakl/carto-flow/issues/365)
- Recommendation: Yes: the approach is untried and its size unknown.
- If unanswered: Do nothing until the reviewer answers.
- If yes: An agent prototypes oriented boxes with a separating-axis test in the centroid and packing layouts, outside the library, and publishes figures, measurements and a size estimate.
- If no: Say which instead: implement directly, or only make projection="auto" keep box shapes in a plane so that they no longer raise.
- Brief (start; full text on the thread page): Issue: carto-flow #365. shape="square" and "rectangle" raise on the sphere, and projection="auto" with geographic world data goes to the sphere in the centroid and packing layouts, so it raises too. Proposal in the issue: oriented boxes in the local frame of each pair, with a separating-axis test. Open: whether packing's push and contact steps and the overlap counts work with tilted boxes, and how much code it take...

**symbol-tiles** (1 open)

### T-12: Review and merge PR 399: view= takes a geometry, plot_tiling draws on a globe
- Thread: [Tile layout on the sphere](https://bright-fakl.github.io/carto-flow-dev/threads/sphere-tiles/) [#399](https://github.com/bright-fakl/carto-flow/pull/399)
- Expected: Review, then press merge.
- Brief (start; full text on the thread page): PR: #399, geometry as view= and globe drawing for plot_tiling, open (feat/globe-view-geometry into main). Carries out D-16. Part of #311. What it does: view= of plot_globe and to_globe_html takes (lon, lat), a geometry, GeoSeries or GeoDataFrame. plot_tiling(view=...) draws the grid on a globe. Also fixes a ValueError of plot_globe with a {category: color...

## Threads

- [Code audit before 3.0.0](https://bright-fakl.github.io/carto-flow-dev/threads/code-audit/): Open
- [Documentation audit before 3.0.0](https://bright-fakl.github.io/carto-flow-dev/threads/docs-audit/): Open
- [Flow cartogram on the sphere: tiny and collapsed regions](https://bright-fakl.github.io/carto-flow-dev/threads/flow-sphere-defects/): Open
- [Rectangles in the centroid and packing layouts](https://bright-fakl.github.io/carto-flow-dev/threads/rectangles/): Done
- [Rectangles: ellipses and the sphere](https://bright-fakl.github.io/carto-flow-dev/threads/rectangles-followups/): Waiting for you; waiting: D-22
- [Release 3.0.0: remaining steps](https://bright-fakl.github.io/carto-flow-dev/threads/release-3-0-0/): Open
- [Tile layout on the sphere](https://bright-fakl.github.io/carto-flow-dev/threads/sphere-tiles/): Waiting for you; open #399 (ready, CI failing); waiting: T-12
- [Test audit before 3.0.0](https://bright-fakl.github.io/carto-flow-dev/threads/test-audit/): Open
- [Thread system and workflow](https://bright-fakl.github.io/carto-flow-dev/threads/thread-system/): Done
- [Voronoi cartogram on the sphere](https://bright-fakl.github.io/carto-flow-dev/threads/voronoi-sphere/): Done
