# Threads digest

Generated 2026-12-26 from the thread files and GitHub. Source of truth: the thread pages (https://bright-fakl.github.io/carto-flow-dev/threads/) and the working rules.

## How to answer

Reply with ids in any chat or session, several per message: `D-3 yes`, `D-4 no, <comment>`, `T-2 merge`.
Record an answer in the repository with `python3 scripts/answer.py D-3 yes "comment"` (carto-flow-dev), then push.
Working rules: https://github.com/bright-fakl/carto-flow-dev/blob/main/threads/WORKING-RULES.md

## Needs attention (2)

- issue #328 has an open PR (#330) but is in no thread. Fix: `python3 scripts/issues.py --track 328 --thread <slug>`
- issue #90 has been in no thread for 79 days. Fix: `python3 scripts/issues.py --track 90 --thread <slug> (or --defer 90, or --close 90 --reason "not planned" --yes)`

## Approved, waiting for action (1)

The reviewer answered these; the action is not done yet. Act on the recorded text below (not on the current thread text), verify it, then record `python3 scripts/answer.py --acted ID "what was done"`. Claim first with `--start ID "who"`; on a failure record `--note ID "why"`. Stale after 4 hours. Never mark done without the fact.

### T-61 (approved, merge under 1 h ago): Review and merge PR 487: document long edges on the sphere
- Thread: [Release 3.0.0: remaining steps](https://bright-fakl.github.io/carto-flow-dev/threads/release-3-0-0/) [#487](https://github.com/bright-fakl/carto-flow/pull/487)
- Action to take (recorded when approved): Review and merge PR 487: document long edges on the sphere
- Missing: PR 487 not merged

## Waiting for you (2)

Ordered by component (priority if set, then components with unblocked work, then those that unblock most items, then oldest); within a component decisions before tasks, blocked last, oldest first.

**flow** (1 open)

### T-60: Review and merge PR 483: thin polygons near a pole are valid input (486)
- Thread: [Map model: one representation for plane and sphere](https://bright-fakl.github.io/carto-flow-dev/threads/map-model/) [#483](https://github.com/bright-fakl/carto-flow/pull/483)
- Expected: Review, then press merge.
- Brief (start; full text on the thread page): Sent back 2026-12-26: replace the repair with points along shortest paths where edges would cross. Do not review yet. PR: #483, open, branch fix/sphere-read-keeps-valid to main. Report page slug: sphere-thin-polygon-validity.

**symbol-tiles** (1 open)

### T-62: Review and merge PR 488: tile layout memory and plots without outlines (481, 482)
- Thread: [Tile layout on the sphere](https://bright-fakl.github.io/carto-flow-dev/threads/sphere-tiles/) [#488](https://github.com/bright-fakl/carto-flow/pull/488)
- Expected: Review, then press merge.
- Brief (start; full text on the thread page): PR: #488, open, branch fix/tile-memory-and-displacement-outlines to main. Report page slug: tile-lattice-memory. What it does: looks up tile neighbors instead of a table of all pairs; more than 200,000 lattice tiles raises ValueError; plots without reference outlines raise a clear error.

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
- [Release 3.0.0: remaining steps](https://bright-fakl.github.io/carto-flow-dev/threads/release-3-0-0/): In review; open #487 (ready, CI passing)
- [Tile layout on the sphere](https://bright-fakl.github.io/carto-flow-dev/threads/sphere-tiles/): Waiting for you; open #488 (ready, CI passing); waiting: T-62
- [Test audit before 3.0.0](https://bright-fakl.github.io/carto-flow-dev/threads/test-audit/): Open
- [Thread system and workflow](https://bright-fakl.github.io/carto-flow-dev/threads/thread-system/): Done
- [Voronoi cartogram on the sphere](https://bright-fakl.github.io/carto-flow-dev/threads/voronoi-sphere/): Done
