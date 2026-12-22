# Threads digest

Generated 2026-12-22 from the thread files and GitHub. Source of truth: the thread pages (https://bright-fakl.github.io/carto-flow-dev/threads/) and the working rules.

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

### D-11: 311: leave tilegram export of sphere layouts out of this issue?
- Thread: [Tile layout on the sphere](https://bright-fakl.github.io/carto-flow-dev/threads/sphere-tiles/) [#311](https://github.com/bright-fakl/carto-flow/issues/311)
- Recommendation: Yes: the format holds a flat lattice; a sphere grid is a format change.
- If unanswered: Do nothing until the reviewer answers.
- If yes: The last step of 311 is plot_tiling on the sphere and the how-to fix; an issue for sphere tilegrams is drafted for the reviewer. Work starts with Start in the pane.
- If no: The last step includes a sphere grid in the tilegram format, to be designed first.
- Brief (start; full text on the thread page): to_tilegram raises on the sphere: a tilegram holds a lattice in a plane. Support needs a new lattice type in the format (icosahedral grid, rotation, tile centers) and readers that handle it. Also found: docs/how-to/globe-views.md still says that tile_count, group_by, compactness, components and pre_morph raise on the sphere; only offset and tilings other than the hexagon do (_on_sphere.unsupported_options).

### D-12: 311: keep the tile layout on the plane with projection='auto', and close the issue after plot_tiling?
- Thread: [Tile layout on the sphere](https://bright-fakl.github.io/carto-flow-dev/threads/sphere-tiles/) [#311](https://github.com/bright-fakl/carto-flow/issues/311)
- Recommendation: Yes: the sphere stays an explicit choice while tilegram export needs a plane.
- If unanswered: Do nothing until the reviewer answers.
- If yes: sphere_on_auto stays False; 311 closes with the last step. This replaces the plan to turn on automatic selection. Work starts with Start in the pane.
- If no: Automatic sphere selection is part of the last step; say whether it waits for tilegram support.
- Brief (start; full text on the thread page): Decided 2026-12-21 (issue 311): projection="auto" keeps tiles in the plane until tilegram export and plot_tiling work on the sphere; then sphere_on_auto is flipped. Flipping it changes default results for whole-earth da...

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
