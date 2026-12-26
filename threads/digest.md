# Threads digest

Generated 2026-12-26 from the thread files and GitHub. Source of truth: the thread pages (https://bright-fakl.github.io/carto-flow-dev/threads/) and the working rules.

## How to answer

Reply with ids in any chat or session, several per message: `D-3 yes`, `D-4 no, <comment>`, `T-2 merge`.
Record an answer in the repository with `python3 scripts/answer.py D-3 yes "comment"` (carto-flow-dev), then push.
Working rules: https://github.com/bright-fakl/carto-flow-dev/blob/main/threads/WORKING-RULES.md

## Needs attention (2)

- issue #328 has an open PR (#330) but is in no thread. Fix: `python3 scripts/issues.py --track 328 --thread <slug>`
- issue #90 has been in no thread for 80 days. Fix: `python3 scripts/issues.py --track 90 --thread <slug> (or --defer 90, or --close 90 --reason "not planned" --yes)`

## Waiting for you (3)

Ordered by component (priority if set, then components with unblocked work, then those that unblock most items, then oldest); within a component decisions before tasks, blocked last, oldest first.

**flow** (1 open)

### T-60: Review and merge PR 483: thin polygons near a pole are valid input (486)
- Thread: [Map model: one representation for plane and sphere](https://bright-fakl.github.io/carto-flow-dev/threads/map-model/) [#483](https://github.com/bright-fakl/carto-flow/pull/483)
- Expected: Review, then press merge.
- Brief (start; full text on the thread page): Sent back again 2026-12-26: one shared routine, keep the whole input's arrangement, mark added points. Do not review yet. PR: #483, open, branch fix/sphere-read-keeps-valid to main. Report page slug: sphere-thin-polygon-validity.

**symbol-tiles** (2 open)

### D-75: None
- Thread: [Tile layout on the sphere](https://bright-fakl.github.io/carto-flow-dev/threads/sphere-tiles/) [#495](https://github.com/bright-fakl/carto-flow/issues/495)
- Recommendation: not recorded
- If unanswered: not recorded
- If yes: Resume the styling agent: restyle keeps the tiles and only redraws; docs state the two cases.
- If no: Resume the styling agent: restyle rejects size settings for pre_scale and disk-point results, spacing allowed.
- Brief (start; full text on the thread page): With pre_scale on several landmasses, or point input with point_shapes="disk", creating again with other size settings can place tiles differently. Loading a tilegram is not affected.

### T-67: Review and merge PR 493: loaded tilegrams leave out tiles beyond the map outline
- Thread: [Tile layout on the sphere](https://bright-fakl.github.io/carto-flow-dev/threads/sphere-tiles/) [#493](https://github.com/bright-fakl/carto-flow/pull/493)
- Expected: Review, then press merge.
- Brief (start; full text on the thread page): PR: #493, open, against main. Report page slug: loaded-lattice-trim. What it does: a loaded lattice holds only the tiles inside the map outline, so plot_tiling works in longitude and latitude.

## Reports that may need closing (2)

- sphere-grid-study: issues #418 closed; close with `python3 scripts/build_visual_checks_index.py --root . --set-status sphere-grid-study led-to`
- sphere-outline-representation: issues #417 closed; close with `python3 scripts/build_visual_checks_index.py --root . --set-status sphere-outline-representation led-to`

## Threads

- [Code audit before 3.0.0](https://bright-fakl.github.io/carto-flow-dev/threads/code-audit/): Open
- [Documentation audit before 3.0.0](https://bright-fakl.github.io/carto-flow-dev/threads/docs-audit/): Open
- [Flow cartogram on the sphere: tiny and collapsed regions](https://bright-fakl.github.io/carto-flow-dev/threads/flow-sphere-defects/): Done
- [Map model: one representation for plane and sphere](https://bright-fakl.github.io/carto-flow-dev/threads/map-model/): Waiting for you; open #483 (ready, CI passing); waiting: T-60
- [Rectangles in the centroid and packing layouts](https://bright-fakl.github.io/carto-flow-dev/threads/rectangles/): Done
- [Rectangles: ellipses and the sphere](https://bright-fakl.github.io/carto-flow-dev/threads/rectangles-followups/): Open
- [Release 3.0.0: remaining steps](https://bright-fakl.github.io/carto-flow-dev/threads/release-3-0-0/): Open
- [Tile layout on the sphere](https://bright-fakl.github.io/carto-flow-dev/threads/sphere-tiles/): Waiting for you; open #493 (ready, CI passing); waiting: D-75, T-67
- [Test audit before 3.0.0](https://bright-fakl.github.io/carto-flow-dev/threads/test-audit/): Open
- [Thread system and workflow](https://bright-fakl.github.io/carto-flow-dev/threads/thread-system/): Done
- [Voronoi cartogram on the sphere](https://bright-fakl.github.io/carto-flow-dev/threads/voronoi-sphere/): Done
