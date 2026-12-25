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

**flow** (6 open)

### D-64: Should PR 466 wait until the second Voronoi of the world reaches its areas again?
- Thread: [Map model: one representation for plane and sphere](https://bright-fakl.github.io/carto-flow-dev/threads/map-model/)
- Recommendation: not recorded
- If unanswered: not recorded
- Brief (start; full text on the thread page): With PR 466, a second Voronoi cartogram of the world by population has a mean area error of 2410 % instead of 0.002 %, with a warning that it did not converge. The base code gives the same when the cells are passed as a table with points

### D-65: Adopt the prototype border joining in place of PR 463, with PR 464 rebased onto it?
- Thread: [Map model: one representation for plane and sphere](https://bright-fakl.github.io/carto-flow-dev/threads/map-model/)
- Recommendation: not recorded
- If unanswered: not recorded
- Brief (start; full text on the thread page): Report: https://bright-fakl.github.io/carto-flow-dev/prototype-border-joining/ One joining step for plane and sphere: points grouped by distance, inserted once per open edge, spurs removed. It loses

### T-47: Review and merge PR 463: a junction near a border end no longer turns it into coast
- Thread: [Map model: one representation for plane and sphere](https://bright-fakl.github.io/carto-flow-dev/threads/map-model/) [#463](https://github.com/bright-fakl/carto-flow/pull/463)
- Expected: On hold, waiting for the prototype.
- Brief (start; full text on the thread page): ON HOLD (2026-12-25): do not merge; a principled replacement of the border tidy-up is being prototyped first. PR: #463, open.

### T-48: Review and merge PR 464: coast share measured on the joined borders
- Thread: [Map model: one representation for plane and sphere](https://bright-fakl.github.io/carto-flow-dev/threads/map-model/) [#464](https://github.com/bright-fakl/carto-flow/pull/464)
- Expected: On hold, waiting for the prototype.
- Brief (start; full text on the thread page): ON HOLD (2026-12-25): do not merge; a principled replacement of the border tidy-up is being prototyped first. PR: #464, open.

### T-50: Review and merge PR 466: a Voronoi result on the globe keeps a map of its cells
- Thread: [Map model: one representation for plane and sphere](https://bright-fakl.github.io/carto-flow-dev/threads/map-model/) [#466](https://github.com/bright-fakl/carto-flow/pull/466)
- Expected: Review, then press merge.
- Brief (start; full text on the thread page): PR: #466, open. What it does: HOLD until D-64 is answered. Voronoi results on the sphere keep a map (D-63).

### T-51: Review and merge PR 467: no invalid-outline warning for a compaction result passed on (#468)
- Thread: [Map model: one representation for plane and sphere](https://bright-fakl.github.io/carto-flow-dev/threads/map-model/) [#467](https://github.com/bright-fakl/carto-flow/pull/467)
- Expected: Review, then press merge.
- Brief (start; full text on the thread page): PR: #467, open. What it does: Removes area covered by the moved coast from the stored map too. The compaction table is unchanged.

**release** (1 open)

### D-66: Accept the changed behavior of ElasticBoundary that fixes issue 438, and open the PR?
- Thread: [Release 3.0.0: remaining steps](https://bright-fakl.github.io/carto-flow-dev/threads/release-3-0-0/)
- Recommendation: not recorded
- If unanswered: not recorded
- Brief (start; full text on the thread page): Report: https://bright-fakl.github.io/carto-flow-dev/voronoi-elastic-fix/ The boundary moved at full speed in every iteration, never gained vertices and was extrapolated off the grid. With the

## Reports that may need closing (2)

- sphere-grid-study: issues #418 closed; close with `python3 scripts/build_visual_checks_index.py --root . --set-status sphere-grid-study led-to`
- sphere-outline-representation: issues #417 closed; close with `python3 scripts/build_visual_checks_index.py --root . --set-status sphere-outline-representation led-to`

## Threads

- [Code audit before 3.0.0](https://bright-fakl.github.io/carto-flow-dev/threads/code-audit/): Open
- [Documentation audit before 3.0.0](https://bright-fakl.github.io/carto-flow-dev/threads/docs-audit/): Open
- [Flow cartogram on the sphere: tiny and collapsed regions](https://bright-fakl.github.io/carto-flow-dev/threads/flow-sphere-defects/): Done
- [Map model: one representation for plane and sphere](https://bright-fakl.github.io/carto-flow-dev/threads/map-model/): Waiting for you; open #467 (ready, CI passing), #466 (ready, CI passing), #464 (ready, CI passing), #463 (ready, CI passing); waiting: D-64, D-65, T-47, T-48, T-50, T-51
- [Rectangles in the centroid and packing layouts](https://bright-fakl.github.io/carto-flow-dev/threads/rectangles/): Done
- [Rectangles: ellipses and the sphere](https://bright-fakl.github.io/carto-flow-dev/threads/rectangles-followups/): Open
- [Release 3.0.0: remaining steps](https://bright-fakl.github.io/carto-flow-dev/threads/release-3-0-0/): Waiting for you; waiting: D-66
- [Tile layout on the sphere](https://bright-fakl.github.io/carto-flow-dev/threads/sphere-tiles/): Open
- [Test audit before 3.0.0](https://bright-fakl.github.io/carto-flow-dev/threads/test-audit/): Open
- [Thread system and workflow](https://bright-fakl.github.io/carto-flow-dev/threads/thread-system/): Done
- [Voronoi cartogram on the sphere](https://bright-fakl.github.io/carto-flow-dev/threads/voronoi-sphere/): Done
