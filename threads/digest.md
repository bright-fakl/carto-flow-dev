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

### D-16 (approved, yes under 1 h ago): Globe views: let view= take a geometry, and add it to plot_tiling by drawing with plot_globe, in a PR after 396?
- Thread: [Tile layout on the sphere](https://bright-fakl.github.io/carto-flow-dev/threads/sphere-tiles/)
- Action to take (recorded when approved): A follow-up PR after 396, for plot_globe, to_globe_html and plot_tiling.
- Missing: no action recorded

## Waiting for you (3)

Ordered by component (priority if set, then components with unblocked work, then those that unblock most items, then oldest); within a component decisions before tasks, blocked last, oldest first.

**symbol-tiles** (3 open)

### D-17: Fix the same projection defect in plot_adjacency and plot_displacement?
- Thread: [Tile layout on the sphere](https://bright-fakl.github.io/carto-flow-dev/threads/sphere-tiles/)
- Recommendation: Yes: their lines, nodes and arrows stay in the layout coordinates.
- If unanswered: Do nothing until the reviewer answers.
- If yes: A PR converts all layers the way plot() converts the symbols, with tests and a report page.
- If no: It stays as it is, or say whether it should become an issue.
- Brief (start; full text on the thread page): Found while fixing D-15: in symbol_cartogram/visualization.py, plot_adjacency and plot_displacement move the symbols with projection, but their other layers do not move. Confirmed for EPSG:3857 on the US states. No issu...

### T-9: Review and merge PR 396: plot_tiling for tile layouts on the sphere
- Thread: [Tile layout on the sphere](https://bright-fakl.github.io/carto-flow-dev/threads/sphere-tiles/) [#396](https://github.com/bright-fakl/carto-flow/pull/396)
- Expected: Review, then press merge.
- Brief (start; full text on the thread page): PR: #396, plot_tiling on the sphere, open (feat/sphere-plot-tiling into main). Part of #311, which stays open. What it does: plot_tiling draws every grid tile with the symbols, in the coordinates plot uses (Equal Earth by default, or the projection argument). Fixes the globe views and point input how-tos, which listed supported...

### T-10: Review and merge PR 397: plot_tiling projection on flat tile layouts
- Thread: [Tile layout on the sphere](https://bright-fakl.github.io/carto-flow-dev/threads/sphere-tiles/) [#397](https://github.com/bright-fakl/carto-flow/pull/397)
- Expected: Review, then press merge.
- Brief (start; full text on the thread page): PR: #397, plot_tiling projection on flat tile layouts, open (fix/plot-tiling-projection into main). Carries out D-15. No issue. What it does: tiles are converted the way plot() converts the symbols, for "auto", None and a CRS. Also fixes projection=None with reprojected input.

## Threads

- [Code audit before 3.0.0](https://bright-fakl.github.io/carto-flow-dev/threads/code-audit/): Open
- [Documentation audit before 3.0.0](https://bright-fakl.github.io/carto-flow-dev/threads/docs-audit/): Open
- [Flow cartogram on the sphere: tiny and collapsed regions](https://bright-fakl.github.io/carto-flow-dev/threads/flow-sphere-defects/): Open
- [Rectangles in the centroid and packing layouts](https://bright-fakl.github.io/carto-flow-dev/threads/rectangles/): Done
- [Rectangles: ellipses and the sphere](https://bright-fakl.github.io/carto-flow-dev/threads/rectangles-followups/): Open
- [Release 3.0.0: remaining steps](https://bright-fakl.github.io/carto-flow-dev/threads/release-3-0-0/): Open
- [Tile layout on the sphere](https://bright-fakl.github.io/carto-flow-dev/threads/sphere-tiles/): Waiting for you; open #396 (ready, CI running), #397 (ready, CI running); waiting: T-9, T-10, D-17
- [Test audit before 3.0.0](https://bright-fakl.github.io/carto-flow-dev/threads/test-audit/): Open
- [Thread system and workflow](https://bright-fakl.github.io/carto-flow-dev/threads/thread-system/): Done
- [Voronoi cartogram on the sphere](https://bright-fakl.github.io/carto-flow-dev/threads/voronoi-sphere/): Done
