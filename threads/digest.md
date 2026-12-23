# Threads digest

Generated 2026-12-23 from the thread files and GitHub. Source of truth: the thread pages (https://bright-fakl.github.io/carto-flow-dev/threads/) and the working rules.

## How to answer

Reply with ids in any chat or session, several per message: `D-3 yes`, `D-4 no, <comment>`, `T-2 merge`.
Record an answer in the repository with `python3 scripts/answer.py D-3 yes "comment"` (carto-flow-dev), then push.
Working rules: https://github.com/bright-fakl/carto-flow-dev/blob/main/threads/WORKING-RULES.md

## Needs attention (2)

- issue #328 has an open PR (#330) but is in no thread. Fix: `python3 scripts/issues.py --track 328 --thread <slug>`
- issue #90 has been in no thread for 76 days. Fix: `python3 scripts/issues.py --track 90 --thread <slug> (or --defer 90, or --close 90 --reason "not planned" --yes)`

## Waiting for you (2)

Ordered by component (priority if set, then components with unblocked work, then those that unblock most items, then oldest); within a component decisions before tasks, blocked last, oldest first.

**flow** (1 open)

### D-13: 359: make the sphere treat a region collapsed to a point as the flat projection does?
- Thread: [Flow cartogram on the sphere: tiny and collapsed regions](https://bright-fakl.github.io/carto-flow-dev/threads/flow-sphere-defects/) [#359](https://github.com/bright-fakl/carto-flow/issues/359)
- Recommendation: Yes: accept it at weight 0 instead of failing.
- If unanswered: Do nothing until the reviewer answers.
- If yes: A PR makes both work for the reproducing case and matches the flat results. Work starts with Start in the pane.
- If no: Say what the sphere should do instead, for example raise a clear ValueError.
- Brief (start; full text on the thread page): Issue: carto-flow #359. Checked 2026-12-22 on main 5e900c2, three regions, the third collapsed to a point: - sphere, weight 0: flow raises ValueError (ring without area), Voronoi raises GEOSException

**symbol-tiles** (1 open)

### D-14: 311: approve the sphere tilegram design with its recommendations?
- Thread: [Tile layout on the sphere](https://bright-fakl.github.io/carto-flow-dev/threads/sphere-tiles/) [#311](https://github.com/bright-fakl/carto-flow/issues/311)
- Recommendation: Yes: sphere lattice in format 1.0; auto falls back to Equal Earth when the grid is too large.
- If unanswered: Do nothing until the reviewer answers.
- If yes: The design is implemented as written, after plot_tiling; then sphere_on_auto is turned on. Work starts with Start in the pane.
- If no: Say which choice differs.
- Brief (start; full text on the thread page): Design: https://bright-fakl.github.io/carto-flow-dev/sphere-tilegram-design/ Lattice type "sphere": tiles with center and corners, edges, optional corner_edges; a tile reference is its index. About 2 MB for the largest grid (6012 tiles).

## Threads

- [Code audit before 3.0.0](https://bright-fakl.github.io/carto-flow-dev/threads/code-audit/): Open
- [Documentation audit before 3.0.0](https://bright-fakl.github.io/carto-flow-dev/threads/docs-audit/): Open
- [Flow cartogram on the sphere: tiny and collapsed regions](https://bright-fakl.github.io/carto-flow-dev/threads/flow-sphere-defects/): Waiting for you; waiting: D-13
- [Rectangles in the centroid and packing layouts](https://bright-fakl.github.io/carto-flow-dev/threads/rectangles/): Done
- [Rectangles: ellipses and the sphere](https://bright-fakl.github.io/carto-flow-dev/threads/rectangles-followups/): Open
- [Release 3.0.0: remaining steps](https://bright-fakl.github.io/carto-flow-dev/threads/release-3-0-0/): Open
- [Tile layout on the sphere](https://bright-fakl.github.io/carto-flow-dev/threads/sphere-tiles/): Waiting for you; waiting: D-14
- [Test audit before 3.0.0](https://bright-fakl.github.io/carto-flow-dev/threads/test-audit/): Open
- [Thread system and workflow](https://bright-fakl.github.io/carto-flow-dev/threads/thread-system/): Done
- [Voronoi cartogram on the sphere](https://bright-fakl.github.io/carto-flow-dev/threads/voronoi-sphere/): Done
