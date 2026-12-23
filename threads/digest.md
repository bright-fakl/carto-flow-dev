# Threads digest

Generated 2026-12-23 from the thread files and GitHub. Source of truth: the thread pages (https://bright-fakl.github.io/carto-flow-dev/threads/) and the working rules.

## How to answer

Reply with ids in any chat or session, several per message: `D-3 yes`, `D-4 no, <comment>`, `T-2 merge`.
Record an answer in the repository with `python3 scripts/answer.py D-3 yes "comment"` (carto-flow-dev), then push.
Working rules: https://github.com/bright-fakl/carto-flow-dev/blob/main/threads/WORKING-RULES.md

## Needs attention (2)

- issue #328 has an open PR (#330) but is in no thread. Fix: `python3 scripts/issues.py --track 328 --thread <slug>`
- issue #90 has been in no thread for 76 days. Fix: `python3 scripts/issues.py --track 90 --thread <slug> (or --defer 90, or --close 90 --reason "not planned" --yes)`

## Waiting for you (3)

Ordered by component (priority if set, then components with unblocked work, then those that unblock most items, then oldest); within a component decisions before tasks, blocked last, oldest first.

**symbol-tiles** (3 open)

### D-14: 311: approve the sphere tilegram design with its recommendations?
- Thread: [Tile layout on the sphere](https://bright-fakl.github.io/carto-flow-dev/threads/sphere-tiles/) [#311](https://github.com/bright-fakl/carto-flow/issues/311)
- Recommendation: Yes: sphere lattice in format 1.0; auto falls back to Equal Earth when the grid is too large.
- If unanswered: Do nothing until the reviewer answers.
- If yes: The design is implemented as written, after plot_tiling; then sphere_on_auto is turned on. Work starts with Start in the pane.
- If no: Say which choice differs.
- Brief (start; full text on the thread page): Design: https://bright-fakl.github.io/carto-flow-dev/sphere-tilegram-design/ Lattice type "sphere": tiles with center and corners, edges, optional corner_edges; a tile reference is its index. About 2 MB for the largest grid (6012 tiles).

### D-15: Fix plot_tiling(projection=...) on flat tile layouts, where only the symbols are reprojected?
- Thread: [Tile layout on the sphere](https://bright-fakl.github.io/carto-flow-dev/threads/sphere-tiles/)
- Recommendation: Yes: tiles and symbols no longer line up.
- If unanswered: Do nothing until the reviewer answers.
- If yes: A PR draws tiles and symbols in the same coordinates, or raises where the tiles cannot be reprojected, with a test and a report page.
- If no: It stays as it is, or say whether it should become an issue.
- Brief (start; full text on the thread page): Run on main 5e900c2, contiguous US states, tile layout: plot_tiling(projection="EPSG:3857") moves only the symbol layer; the two tile layers keep the coordinates of the layout, millions of meters away. No issue exists.

### T-9: Review and merge PR 396: plot_tiling for tile layouts on the sphere
- Thread: [Tile layout on the sphere](https://bright-fakl.github.io/carto-flow-dev/threads/sphere-tiles/) [#396](https://github.com/bright-fakl/carto-flow/pull/396)
- Expected: Review, then press merge.
- Brief (start; full text on the thread page): PR: #396, plot_tiling on the sphere, open (feat/sphere-plot-tiling into main). Part of #311, which stays open. What it does: plot_tiling draws every grid tile with the symbols, in the coordinates plot uses (Equal Earth by default, or the projection argument). Fixes the globe views and point input how-tos, which listed supported...

## Threads

- [Code audit before 3.0.0](https://bright-fakl.github.io/carto-flow-dev/threads/code-audit/): Open
- [Documentation audit before 3.0.0](https://bright-fakl.github.io/carto-flow-dev/threads/docs-audit/): Open
- [Flow cartogram on the sphere: tiny and collapsed regions](https://bright-fakl.github.io/carto-flow-dev/threads/flow-sphere-defects/): Open
- [Rectangles in the centroid and packing layouts](https://bright-fakl.github.io/carto-flow-dev/threads/rectangles/): Done
- [Rectangles: ellipses and the sphere](https://bright-fakl.github.io/carto-flow-dev/threads/rectangles-followups/): Open
- [Release 3.0.0: remaining steps](https://bright-fakl.github.io/carto-flow-dev/threads/release-3-0-0/): Open
- [Tile layout on the sphere](https://bright-fakl.github.io/carto-flow-dev/threads/sphere-tiles/): Waiting for you; open #396 (ready, CI running); waiting: D-14, T-9, D-15
- [Test audit before 3.0.0](https://bright-fakl.github.io/carto-flow-dev/threads/test-audit/): Open
- [Thread system and workflow](https://bright-fakl.github.io/carto-flow-dev/threads/thread-system/): Done
- [Voronoi cartogram on the sphere](https://bright-fakl.github.io/carto-flow-dev/threads/voronoi-sphere/): Done
