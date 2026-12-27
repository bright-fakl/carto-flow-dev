# Threads digest

Generated 2026-12-26 from the thread files and GitHub. Source of truth: the thread pages (https://bright-fakl.github.io/carto-flow-dev/threads/) and the working rules.

## How to answer

Reply with ids in any chat or session, several per message: `D-3 yes`, `D-4 no, <comment>`, `T-2 merge`.
Record an answer in the repository with `python3 scripts/answer.py D-3 yes "comment"` (carto-flow-dev), then push.
Working rules: https://github.com/bright-fakl/carto-flow-dev/blob/main/threads/WORKING-RULES.md

## Waiting for you (3)

Ordered by component (priority if set, then components with unblocked work, then those that unblock most items, then oldest); within a component decisions before tasks, blocked last, oldest first.

**release** (3 open)

### T-72: Review PR 506: results depend on shapes, not on vertex positions
- Thread: [Release 3.0.0: remaining steps](https://bright-fakl.github.io/carto-flow-dev/threads/release-3-0-0/) [#506](https://github.com/bright-fakl/carto-flow/pull/506)
- Expected: Review, then press merge.
- Brief (start; full text on the thread page): PR: #506, part of #502 (does not close it), ready, branch against main, head 6544f77 What it does: start points come from the area centroid (or a shape-based inside point) instead of point_on_surface; same for projection center, globe view, grouped fill, landmarks, color by position.

### T-73: Review PR 503: benchmarks measure peak memory
- Thread: [Release 3.0.0: remaining steps](https://bright-fakl.github.io/carto-flow-dev/threads/release-3-0-0/) [#503](https://github.com/bright-fakl/carto-flow/pull/503)
- Expected: Review, then press merge.
- Brief (start; full text on the thread page): PR: #503, refs #113 (close by hand after merge), ready, against main, head 440ceae What it does: benchmarks measure peak memory in a separate process per case; any subset can be run without losing other stored results; workflow ran successfully (164 cases).

### T-74: Review PR 508: projected input with vertices next to a pole
- Thread: [Release 3.0.0: remaining steps](https://bright-fakl.github.io/carto-flow-dev/threads/release-3-0-0/) [#508](https://github.com/bright-fakl/carto-flow/pull/508)
- Expected: Review, then press merge.
- Brief (start; full text on the thread page): PR: #508, fixes #505, ready, against main, head 55d5e51 What it does: vertices that a projection puts just beside a pole or longitude 180 are put on it, in the shared reader.

## Reports that may need closing (1)

- square-sphere-tiles-study: issues #485 closed; close with `python3 scripts/build_visual_checks_index.py --root . --set-status square-sphere-tiles-study led-to`

## Threads

- [Code audit before 3.0.0](https://bright-fakl.github.io/carto-flow-dev/threads/code-audit/): Open
- [Documentation audit before 3.0.0](https://bright-fakl.github.io/carto-flow-dev/threads/docs-audit/): Open
- [Flow cartogram on the sphere: tiny and collapsed regions](https://bright-fakl.github.io/carto-flow-dev/threads/flow-sphere-defects/): Done
- [After 3.0.0](https://bright-fakl.github.io/carto-flow-dev/threads/later/): Open
- [Map model: one representation for plane and sphere](https://bright-fakl.github.io/carto-flow-dev/threads/map-model/): Done
- [Rectangles in the centroid and packing layouts](https://bright-fakl.github.io/carto-flow-dev/threads/rectangles/): Done
- [Rectangles: ellipses and the sphere](https://bright-fakl.github.io/carto-flow-dev/threads/rectangles-followups/): Open
- [Release 3.0.0: remaining steps](https://bright-fakl.github.io/carto-flow-dev/threads/release-3-0-0/): Waiting for you; open #506 (ready, CI running), #503 (ready, CI passing), #508 (ready, CI passing); waiting: T-72, T-73, T-74
- [Tile layout on the sphere](https://bright-fakl.github.io/carto-flow-dev/threads/sphere-tiles/): Done
- [Test audit before 3.0.0](https://bright-fakl.github.io/carto-flow-dev/threads/test-audit/): Open
- [Thread system and workflow](https://bright-fakl.github.io/carto-flow-dev/threads/thread-system/): Done
- [Voronoi cartogram on the sphere](https://bright-fakl.github.io/carto-flow-dev/threads/voronoi-sphere/): Done
