# Threads digest

Generated 2026-12-27 from the thread files and GitHub. Source of truth: the thread pages (https://bright-fakl.github.io/carto-flow-dev/threads/) and the working rules.

## How to answer

Reply with ids in any chat or session, several per message: `D-3 yes`, `D-4 no, <comment>`, `T-2 merge`.
Record an answer in the repository with `python3 scripts/answer.py D-3 yes "comment"` (carto-flow-dev), then push.
Working rules: https://github.com/bright-fakl/carto-flow-dev/blob/main/threads/WORKING-RULES.md

## Waiting for you (5)

Ordered by component (priority if set, then components with unblocked work, then those that unblock most items, then oldest); within a component decisions before tasks, blocked last, oldest first.

**release** (5 open)

### T-76: Review PR 515: gallery pages without progress bars and warnings
- Thread: [Release 3.0.0: remaining steps](https://bright-fakl.github.io/carto-flow-dev/threads/release-3-0-0/) [#515](https://github.com/bright-fakl/carto-flow/pull/515)
- Expected: Review, then press merge.
- Brief (start; full text on the thread page): PR: #515, ready, against main What it does: the docs build shows only what gallery examples print.

### T-77: Review PR 517: sphere Voronoi results no longer change much with tiny input differences
- Thread: [Release 3.0.0: remaining steps](https://bright-fakl.github.io/carto-flow-dev/threads/release-3-0-0/) [#517](https://github.com/bright-fakl/carto-flow/pull/517)
- Expected: Review, then press merge.
- Brief (start; full text on the thread page): PR: #517, fixes #507, ready, against main, head 7e6e5ac What it does: sphere Voronoi solves cell areas exactly in each iteration (damped Newton).

### T-78: Review PR 516 (fixes #513), after PR 512
- Thread: [Release 3.0.0: remaining steps](https://bright-fakl.github.io/carto-flow-dev/threads/release-3-0-0/) [#516](https://github.com/bright-fakl/carto-flow/pull/516)
- Expected: Review, then press merge.
- Brief (start; full text on the thread page): PR: #516, fixes #513, head cf36597, based on the branch of #512 What it does: Results converted to a conic or azimuthal projection get points where straight segments stray. Check: tuned thresholds, silent make_valid repair below 1 % area change, antipode gives a warning only.

### T-79: Review PR 518 (fixes #514), after PR 512
- Thread: [Release 3.0.0: remaining steps](https://bright-fakl.github.io/carto-flow-dev/threads/release-3-0-0/) [#518](https://github.com/bright-fakl/carto-flow/pull/518)
- Expected: Review, then press merge.
- Brief (start; full text on the thread page): PR: #518, fixes #514, head f6c2f04, based on the branch of #512 What it does: North polar stereographic input: points on endless edges are spaced on the earth. Check: tuned thresholds.

### T-80: Review PR 519: reprojection without torn polygons
- Thread: [Release 3.0.0: remaining steps](https://bright-fakl.github.io/carto-flow-dev/threads/release-3-0-0/) [#519](https://github.com/bright-fakl/carto-flow/pull/519)
- Expected: Review, then press merge.
- Brief (start; full text on the thread page): PR: #519, fixes #509, head 344fb03, against main What it does: new geo_utils.reproject cuts polygons at the edge of the new map; results use the same code.

## Threads

- [Code audit before 3.0.0](https://bright-fakl.github.io/carto-flow-dev/threads/code-audit/): Open
- [Documentation audit before 3.0.0](https://bright-fakl.github.io/carto-flow-dev/threads/docs-audit/): Open
- [Flow cartogram on the sphere: tiny and collapsed regions](https://bright-fakl.github.io/carto-flow-dev/threads/flow-sphere-defects/): Done
- [After 3.0.0](https://bright-fakl.github.io/carto-flow-dev/threads/later/): Open
- [Map model: one representation for plane and sphere](https://bright-fakl.github.io/carto-flow-dev/threads/map-model/): Done
- [Rectangles in the centroid and packing layouts](https://bright-fakl.github.io/carto-flow-dev/threads/rectangles/): Done
- [Rectangles: ellipses and the sphere](https://bright-fakl.github.io/carto-flow-dev/threads/rectangles-followups/): Open
- [Release 3.0.0: remaining steps](https://bright-fakl.github.io/carto-flow-dev/threads/release-3-0-0/): Waiting for you; open #515 (ready, CI running), #517 (ready, CI passing), #516 (ready, CI running), #518 (ready, CI running), #519 (ready, CI passing); waiting: T-76, T-77, T-78, T-79, T-80
- [Tile layout on the sphere](https://bright-fakl.github.io/carto-flow-dev/threads/sphere-tiles/): Done
- [Test audit before 3.0.0](https://bright-fakl.github.io/carto-flow-dev/threads/test-audit/): Open
- [Thread system and workflow](https://bright-fakl.github.io/carto-flow-dev/threads/thread-system/): Done
- [Voronoi cartogram on the sphere](https://bright-fakl.github.io/carto-flow-dev/threads/voronoi-sphere/): Done
