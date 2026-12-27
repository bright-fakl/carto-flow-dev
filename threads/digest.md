# Threads digest

Generated 2026-12-27 from the thread files and GitHub. Source of truth: the thread pages (https://bright-fakl.github.io/carto-flow-dev/threads/) and the working rules.

## How to answer

Reply with ids in any chat or session, several per message: `D-3 yes`, `D-4 no, <comment>`, `T-2 merge`.
Record an answer in the repository with `python3 scripts/answer.py D-3 yes "comment"` (carto-flow-dev), then push.
Working rules: https://github.com/bright-fakl/carto-flow-dev/blob/main/threads/WORKING-RULES.md

## Waiting for you (5)

Ordered by component (priority if set, then components with unblocked work, then those that unblock most items, then oldest); within a component decisions before tasks, blocked last, oldest first.

**release** (5 open)

### T-77: Review PR 517: sphere Voronoi results no longer change much with tiny input differences
- Thread: [Release 3.0.0: remaining steps](https://bright-fakl.github.io/carto-flow-dev/threads/release-3-0-0/) [#517](https://github.com/bright-fakl/carto-flow/pull/517)
- Expected: Review, then press merge.
- Brief (start; full text on the thread page): Sent back (2026-12-27): speed up slow world cases; waiting for a free agent. Do not review yet. PR: #517, fixes #507, ready, against main, head 7e6e5ac

### T-80: Review PR 519: reprojection without torn polygons
- Thread: [Release 3.0.0: remaining steps](https://bright-fakl.github.io/carto-flow-dev/threads/release-3-0-0/) [#519](https://github.com/bright-fakl/carto-flow/pull/519)
- Expected: Review, then press merge.
- Brief (start; full text on the thread page): Sent back (2026-12-27): join split halves on the sphere, if predictable and correct; agent running. Do not review yet. PR: #519, fixes #509, head 344fb03, against main

### T-82: Review PR 523: compaction uses much less memory on detailed coastlines
- Thread: [Release 3.0.0: remaining steps](https://bright-fakl.github.io/carto-flow-dev/threads/release-3-0-0/) [#523](https://github.com/bright-fakl/carto-flow/pull/523)
- Expected: Review, then press merge.
- Brief (start; full text on the thread page): PR: #523, fixes #520, head 65f89a9, against main What it does: only crossing pieces of an outline are split; pairs are searched in chunks. Also fixes two outlines touching at a point swapping arcs.

### T-83: Review PR 524: flat-map Voronoi results no longer jump after tiny input changes
- Thread: [Release 3.0.0: remaining steps](https://bright-fakl.github.io/carto-flow-dev/threads/release-3-0-0/) [#524](https://github.com/bright-fakl/carto-flow/pull/524)
- Expected: Review, then press merge.
- Brief (start; full text on the thread page): PR: #524, fixes #521, head d39df0a, against main What it does: Euclidean cells are measured exactly instead of on a pixel grid; relaxation takes plain centroid steps.

### T-84: Review PR 525: better stall warning and a more accurate tile pre-morph
- Thread: [Release 3.0.0: remaining steps](https://bright-fakl.github.io/carto-flow-dev/threads/release-3-0-0/) [#525](https://github.com/bright-fakl/carto-flow/pull/525)
- Expected: Review, then press merge.
- Brief (start; full text on the thread page): PR: #525, head e89695e, against main What it does: the stall and small-target warnings name grid="auto" where it can help; the tile pre-morph runs up to 500 iterations instead of 100.

## Threads

- [Code audit before 3.0.0](https://bright-fakl.github.io/carto-flow-dev/threads/code-audit/): Open
- [Documentation audit before 3.0.0](https://bright-fakl.github.io/carto-flow-dev/threads/docs-audit/): Open
- [Flow cartogram on the sphere: tiny and collapsed regions](https://bright-fakl.github.io/carto-flow-dev/threads/flow-sphere-defects/): Done
- [After 3.0.0](https://bright-fakl.github.io/carto-flow-dev/threads/later/): Open
- [Map model: one representation for plane and sphere](https://bright-fakl.github.io/carto-flow-dev/threads/map-model/): Done
- [Rectangles in the centroid and packing layouts](https://bright-fakl.github.io/carto-flow-dev/threads/rectangles/): Done
- [Rectangles: ellipses and the sphere](https://bright-fakl.github.io/carto-flow-dev/threads/rectangles-followups/): Open
- [Release 3.0.0: remaining steps](https://bright-fakl.github.io/carto-flow-dev/threads/release-3-0-0/): Waiting for you; open #517 (ready, CI passing), #519 (ready, CI running), #523 (ready, CI passing), #524 (ready, CI passing), #525 (ready, CI passing); waiting: T-77, T-80, T-82, T-83, T-84
- [Tile layout on the sphere](https://bright-fakl.github.io/carto-flow-dev/threads/sphere-tiles/): Done
- [Test audit before 3.0.0](https://bright-fakl.github.io/carto-flow-dev/threads/test-audit/): Open
- [Thread system and workflow](https://bright-fakl.github.io/carto-flow-dev/threads/thread-system/): Done
- [Voronoi cartogram on the sphere](https://bright-fakl.github.io/carto-flow-dev/threads/voronoi-sphere/): Done
