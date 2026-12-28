# Threads digest

Generated 2026-12-28 from the thread files and GitHub. Source of truth: the thread pages (https://bright-fakl.github.io/carto-flow-dev/threads/) and the working rules.

## How to answer

Reply with ids in any chat or session, several per message: `D-3 yes`, `D-4 no, <comment>`, `T-2 merge`.
Record an answer in the repository with `python3 scripts/answer.py D-3 yes "comment"` (carto-flow-dev), then push.
Working rules: https://github.com/bright-fakl/carto-flow-dev/blob/main/threads/WORKING-RULES.md

## Waiting for you (2)

Ordered by component (priority if set, then components with unblocked work, then those that unblock most items, then oldest); within a component decisions before tasks, blocked last, oldest first.

**release** (2 open)

### D-76: Issue 528: build the one-method Voronoi design with the eight recommended choices?
- Thread: [Release 3.0.0: remaining steps](https://bright-fakl.github.io/carto-flow-dev/threads/release-3-0-0/) [#528](https://github.com/bright-fakl/carto-flow/issues/528)
- Recommendation: yes
- If unanswered: not recorded
- If yes: Start an agent to implement issue 528 as proposed: one PR, with before and after figures; merging stays a separate review.
- If no: Keep the design open and revise it with the reviewer's comment.
- Brief (start; full text on the thread page): On hold (2026-12-28): do not answer yet. A quick prototype tests keeping cells connected over land by a rule on normal cells; if it works, the distance setting changes. Choosing a backend goes away. New settings: weights (as today), area_control=False for plain cells, distance="land" for land-only distance, elasticity for an outline that changes shape, projection="sphere" for the globe.

### T-82: Review PR 523: compaction uses much less memory on detailed coastlines
- Thread: [Release 3.0.0: remaining steps](https://bright-fakl.github.io/carto-flow-dev/threads/release-3-0-0/) [#523](https://github.com/bright-fakl/carto-flow/pull/523)
- Expected: Review, then press merge.
- Brief (start; full text on the thread page): PR: #523, fixes #520, head 65f89a9, against main What it does: only crossing pieces of an outline are split; pairs are searched in chunks. Also fixes two outlines touching at a point swapping arcs.

## Threads

- [Code audit before 3.0.0](https://bright-fakl.github.io/carto-flow-dev/threads/code-audit/): Open
- [Documentation audit before 3.0.0](https://bright-fakl.github.io/carto-flow-dev/threads/docs-audit/): Open
- [Flow cartogram on the sphere: tiny and collapsed regions](https://bright-fakl.github.io/carto-flow-dev/threads/flow-sphere-defects/): Done
- [After 3.0.0](https://bright-fakl.github.io/carto-flow-dev/threads/later/): Open
- [Map model: one representation for plane and sphere](https://bright-fakl.github.io/carto-flow-dev/threads/map-model/): Done
- [Rectangles in the centroid and packing layouts](https://bright-fakl.github.io/carto-flow-dev/threads/rectangles/): Done
- [Rectangles: ellipses and the sphere](https://bright-fakl.github.io/carto-flow-dev/threads/rectangles-followups/): Open
- [Release 3.0.0: remaining steps](https://bright-fakl.github.io/carto-flow-dev/threads/release-3-0-0/): Waiting for you; open #523 (ready, CI passing); waiting: T-82, D-76
- [Tile layout on the sphere](https://bright-fakl.github.io/carto-flow-dev/threads/sphere-tiles/): Done
- [Test audit before 3.0.0](https://bright-fakl.github.io/carto-flow-dev/threads/test-audit/): Open
- [Thread system and workflow](https://bright-fakl.github.io/carto-flow-dev/threads/thread-system/): Done
- [Voronoi cartogram on the sphere](https://bright-fakl.github.io/carto-flow-dev/threads/voronoi-sphere/): Done
