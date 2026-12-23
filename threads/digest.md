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

**symbol-tiles** (2 open)

### D-11: 311: add a sphere lattice type to the tilegram format, in 3.0.0, leaving the projection to the reader?
- Thread: [Tile layout on the sphere](https://bright-fakl.github.io/carto-flow-dev/threads/sphere-tiles/) [#311](https://github.com/bright-fakl/carto-flow/issues/311)
- Recommendation: Yes: the file holds globe geometry and neighbors; the editor chooses the view.
- If unanswered: Do nothing until the reviewer answers.
- If yes: The format change and reading a sphere tilegram back are written up for review first, then implemented with plot_tiling. Work starts with Start in the pane.
- If no: Say what differs: a flat view stored in the file as well, or after 3.0.0.
- Brief (start; full text on the thread page): Reviewer, 2026-12-22: sphere tilegrams should be supported in the editor, probably editing in the plane with a view of the globe; the editor may shift (rotate) the editing plane, decides the projection and could offer o... Today to_tilegram raises on the sphere. The format has a periodic and an explicit lattice; the explicit one requires planar polygons, so it would force a projection into the file. A sphere type needs every reader to pro...

### D-12: 311: turn on automatic sphere selection for tiles once tilegram export and plot_tiling work, as decided 2026-12-21?
- Thread: [Tile layout on the sphere](https://bright-fakl.github.io/carto-flow-dev/threads/sphere-tiles/) [#311](https://github.com/bright-fakl/carto-flow/issues/311)
- Recommendation: Yes: keep the earlier decision; its condition will be met.
- If unanswered: Do nothing until the reviewer answers.
- If yes: sphere_on_auto is turned on in the last step of 311, with a migration note; default results change for whole-earth data. Work starts with Start in the pane.
- If no: The sphere stays an explicit choice for tiles.
- Brief (start; full text on the thread page): projection="auto" keeps tiles in the plane today. The decision on issue 311 was to flip that when to_tilegram and plot_tiling work on the sphere. Depends on D-11.

## Threads

- [Code audit before 3.0.0](https://bright-fakl.github.io/carto-flow-dev/threads/code-audit/): Open
- [Documentation audit before 3.0.0](https://bright-fakl.github.io/carto-flow-dev/threads/docs-audit/): Open
- [Flow cartogram on the sphere: tiny and collapsed regions](https://bright-fakl.github.io/carto-flow-dev/threads/flow-sphere-defects/): Open
- [Rectangles in the centroid and packing layouts](https://bright-fakl.github.io/carto-flow-dev/threads/rectangles/): Done
- [Rectangles: ellipses and the sphere](https://bright-fakl.github.io/carto-flow-dev/threads/rectangles-followups/): Open
- [Release 3.0.0: remaining steps](https://bright-fakl.github.io/carto-flow-dev/threads/release-3-0-0/): Open
- [Tile layout on the sphere](https://bright-fakl.github.io/carto-flow-dev/threads/sphere-tiles/): Waiting for you; waiting: D-11, D-12
- [Test audit before 3.0.0](https://bright-fakl.github.io/carto-flow-dev/threads/test-audit/): Open
- [Thread system and workflow](https://bright-fakl.github.io/carto-flow-dev/threads/thread-system/): Done
- [Voronoi cartogram on the sphere](https://bright-fakl.github.io/carto-flow-dev/threads/voronoi-sphere/): Done
