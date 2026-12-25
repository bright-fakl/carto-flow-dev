# Threads digest

Generated 2026-12-25 from the thread files and GitHub. Source of truth: the thread pages (https://bright-fakl.github.io/carto-flow-dev/threads/) and the working rules.

## How to answer

Reply with ids in any chat or session, several per message: `D-3 yes`, `D-4 no, <comment>`, `T-2 merge`.
Record an answer in the repository with `python3 scripts/answer.py D-3 yes "comment"` (carto-flow-dev), then push.
Working rules: https://github.com/bright-fakl/carto-flow-dev/blob/main/threads/WORKING-RULES.md

## Needs attention (2)

- issue #328 has an open PR (#330) but is in no thread. Fix: `python3 scripts/issues.py --track 328 --thread <slug>`
- issue #90 has been in no thread for 78 days. Fix: `python3 scripts/issues.py --track 90 --thread <slug> (or --defer 90, or --close 90 --reason "not planned" --yes)`

## Waiting for you (7)

Ordered by component (priority if set, then components with unblocked work, then those that unblock most items, then oldest); within a component decisions before tasks, blocked last, oldest first.

**flow** (5 open)

### D-63: Should Voronoi results on the globe keep a map of their cells, as the map model plan says?
- Thread: [Map model: one representation for plane and sphere](https://bright-fakl.github.io/carto-flow-dev/threads/map-model/)
- Recommendation: not recorded
- If unanswered: not recorded
- Brief (start; full text on the thread page): The plan's table says a Voronoi cartogram returns a map. It does not: the result has cell polygons only. In the plane nothing is lost by reading them again. On the globe, passing a Voronoi result to a next step goes through polygons

### T-45: Review and merge PR 461: results give their map to the next function
- Thread: [Map model: one representation for plane and sphere](https://bright-fakl.github.io/carto-flow-dev/threads/map-model/) [#461](https://github.com/bright-fakl/carto-flow/pull/461)
- Expected: Review, then press merge.
- Brief (start; full text on the thread page): PR: #461, open. What it does: Symbol and tile layouts and the Voronoi pre-morph take the map of a sphere result.

### T-47: Review and merge PR 463: a junction near a border end no longer turns it into coast
- Thread: [Map model: one representation for plane and sphere](https://bright-fakl.github.io/carto-flow-dev/threads/map-model/) [#463](https://github.com/bright-fakl/carto-flow/pull/463)
- Expected: Review, then press merge.
- Brief (start; full text on the thread page): PR: #463, open. What it does: Fixes a shared border being counted as coast on both sides (Burundi/Rwanda, Belgium/Netherlands).

### T-48: Review and merge PR 464: coast share measured on the joined borders
- Thread: [Map model: one representation for plane and sphere](https://bright-fakl.github.io/carto-flow-dev/threads/map-model/) [#464](https://github.com/bright-fakl/carto-flow/pull/464)
- Expected: Review, then press merge.
- Brief (start; full text on the thread page): PR: #464, open. What it does: coast_floor measures the coast share on the joined borders.

### T-49: Review and merge PR 465: compaction takes and keeps the map
- Thread: [Map model: one representation for plane and sphere](https://bright-fakl.github.io/carto-flow-dev/threads/map-model/) [#465](https://github.com/bright-fakl/carto-flow/pull/465)
- Expected: Review, then press merge.
- Brief (start; full text on the thread page): PR: #465, open. What it does: Compaction reads results through the shared reader; plane results keep their map. Also fixes memory running out on crossing borders.

**release** (2 open)

### T-44: Review and merge PR 459: remove the two needles of the bundled US states
- Thread: [Release 3.0.0: remaining steps](https://bright-fakl.github.io/carto-flow-dev/threads/release-3-0-0/) [#459](https://github.com/bright-fakl/carto-flow/pull/459)
- Expected: Review, then press merge.
- Brief (start; full text on the thread page): PR: #459, open. What it does: Removes two needles (from Natural Earth 1:110m) from us_states.

### T-46: Review and merge PR 462: faster CI
- Thread: [Release 3.0.0: remaining steps](https://bright-fakl.github.io/carto-flow-dev/threads/release-3-0-0/) [#462](https://github.com/bright-fakl/carto-flow/pull/462)
- Expected: Review, then press merge.
- Brief (start; full text on the thread page): PR: #462, open. What it does: Tests in parallel; 3.10 and 3.13 on PRs, all versions on main; superseded runs cancelled.

## Reports that may need closing (2)

- sphere-grid-study: issues #418 closed; close with `python3 scripts/build_visual_checks_index.py --root . --set-status sphere-grid-study led-to`
- sphere-outline-representation: issues #417 closed; close with `python3 scripts/build_visual_checks_index.py --root . --set-status sphere-outline-representation led-to`

## Threads

- [Code audit before 3.0.0](https://bright-fakl.github.io/carto-flow-dev/threads/code-audit/): Open
- [Documentation audit before 3.0.0](https://bright-fakl.github.io/carto-flow-dev/threads/docs-audit/): Open
- [Flow cartogram on the sphere: tiny and collapsed regions](https://bright-fakl.github.io/carto-flow-dev/threads/flow-sphere-defects/): Done
- [Map model: one representation for plane and sphere](https://bright-fakl.github.io/carto-flow-dev/threads/map-model/): Waiting for you; open #465 (ready, CI running), #464 (ready, CI passing), #463 (ready, CI passing), #461 (ready, CI passing); waiting: D-63, T-45, T-47, T-48, T-49
- [Rectangles in the centroid and packing layouts](https://bright-fakl.github.io/carto-flow-dev/threads/rectangles/): Done
- [Rectangles: ellipses and the sphere](https://bright-fakl.github.io/carto-flow-dev/threads/rectangles-followups/): Open
- [Release 3.0.0: remaining steps](https://bright-fakl.github.io/carto-flow-dev/threads/release-3-0-0/): Waiting for you; open #462 (ready, CI passing), #459 (ready, CI passing); waiting: T-44, T-46
- [Tile layout on the sphere](https://bright-fakl.github.io/carto-flow-dev/threads/sphere-tiles/): Open
- [Test audit before 3.0.0](https://bright-fakl.github.io/carto-flow-dev/threads/test-audit/): Open
- [Thread system and workflow](https://bright-fakl.github.io/carto-flow-dev/threads/thread-system/): Done
- [Voronoi cartogram on the sphere](https://bright-fakl.github.io/carto-flow-dev/threads/voronoi-sphere/): Done
