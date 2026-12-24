# Threads digest

Generated 2026-12-24 from the thread files and GitHub. Source of truth: the thread pages (https://bright-fakl.github.io/carto-flow-dev/threads/) and the working rules.

## How to answer

Reply with ids in any chat or session, several per message: `D-3 yes`, `D-4 no, <comment>`, `T-2 merge`.
Record an answer in the repository with `python3 scripts/answer.py D-3 yes "comment"` (carto-flow-dev), then push.
Working rules: https://github.com/bright-fakl/carto-flow-dev/blob/main/threads/WORKING-RULES.md

## Needs attention (2)

- issue #328 has an open PR (#330) but is in no thread. Fix: `python3 scripts/issues.py --track 328 --thread <slug>`
- issue #90 has been in no thread for 77 days. Fix: `python3 scripts/issues.py --track 90 --thread <slug> (or --defer 90, or --close 90 --reason "not planned" --yes)`

## Approved, waiting for action (1)

The reviewer answered these; the action is not done yet. Act on the recorded text below (not on the current thread text), verify it, then record `python3 scripts/answer.py --acted ID "what was done"`. Claim first with `--start ID "who"`; on a failure record `--note ID "why"`. Stale after 4 hours. Never mark done without the fact.

### D-43 (in-progress, yes under 1 h ago): Compaction on the sphere: keep an equal-area view per landmass as a calculation step only?
- Thread: [Map model: one representation for plane and sphere](https://bright-fakl.github.io/carto-flow-dev/threads/map-model/)
- Action to take (recorded when approved): Step 7 follows this; issue 424 is corrected.
- Missing: in progress, not yet recorded as done
- In progress by: coordinator

## Waiting for you (6)

Ordered by component (priority if set, then components with unblocked work, then those that unblock most items, then oldest); within a component decisions before tasks, blocked last, oldest first.

**flow** (6 open)

### D-34: 406: when a degraded ring still cannot be closed, end the run with the best iterate and a warning instead of raising?
- Thread: [Flow cartogram on the sphere: tiny and collapsed regions](https://bright-fakl.github.io/carto-flow-dev/threads/flow-sphere-defects/) [#406](https://github.com/bright-fakl/carto-flow/issues/406)
- Recommendation: Yes: the run is not lost.
- If unanswered: Do nothing until the reviewer answers.
- If yes: An agent implements it after PR 416 is merged.
- If no: Keep raising, or change the dynamics (not measured).
- Brief (start; full text on the thread page): After PR 416, long runs on coarse grids (32 to 128) can still raise: regions fold long before and rings wrap a pole partially. A prototype returned the best iterate in all five runs tried, with mean errors of 18 to 117... The map model plan (map-model-plan) suggests answering this as replaced by the map model: its prototype completed the two runs that still raise. A warning and status for a diverged run are still needed; the reviewer ask...

### D-42: Map model plan: follow its eight PR steps instead of the issue order?
- Thread: [Map model: one representation for plane and sphere](https://bright-fakl.github.io/carto-flow-dev/threads/map-model/)
- Recommendation: Yes: the issue order would give a patchwork.
- If unanswered: Do nothing until the reviewer answers.
- If yes: The plan steps are followed; issues 419 to 424 stay as acceptance lists.
- If no: Say which order.
- Brief (start; full text on the thread page): Doing 419 first would build a state and file format that 420 replaces; 421 done separately would change sphere results twice. Steps 1 to 4 are sequential, 5 to 7 can run in parallel.

### D-44: Keep the map internal in 3.0.0, with results accepted directly by the next function?
- Thread: [Map model: one representation for plane and sphere](https://bright-fakl.github.io/carto-flow-dev/threads/map-model/)
- Recommendation: Yes: no new public API to freeze.
- If unanswered: Do nothing until the reviewer answers.
- If yes: The plan is followed.
- If no: The map becomes public API.

### D-45: Add marked points on reading: sphere edges over 1 degree, and every 25 km for lon/lat input computed in a projection?
- Thread: [Map model: one representation for plane and sphere](https://bright-fakl.github.io/carto-flow-dev/threads/map-model/)
- Recommendation: Yes: input points are never removed.
- If unanswered: Do nothing until the reviewer answers.
- If yes: The plan is followed.
- If no: No points are added on reading; long edges follow the shortest path.
- Brief (start; full text on the thread page): None are needed in the bundled world or US states data. Crossing repair also adds marked points, in every state. Longitude/latitude input computed in a projection: reading keeps adding a point every 25 km, as today (Africa 2756 to about 8400), now marked. Without them Africa by GDP has 7 crossings.

### D-46: Exports without extra drawing points, with an option to add them?
- Thread: [Map model: one representation for plane and sphere](https://bright-fakl.github.io/carto-flow-dev/threads/map-model/)
- Recommendation: Yes: exports keep the points of the map.
- If unanswered: Do nothing until the reviewer answers.
- If yes: The plan is followed.
- If no: Exports keep added drawing points by default.
- Brief (start; full text on the thread page): Measured with shortest-path edges: area difference of exports against the computed map, median 0.01 to 0.02 %, largest 2.3 % (world GDP) and 13 % (outlines simplified to 3 degrees); two tiny regions export as invalid po...

### D-47: Drop loading of saved workflows (pickle) from 2.x in 3.0.0?
- Thread: [Map model: one representation for plane and sphere](https://bright-fakl.github.io/carto-flow-dev/threads/map-model/)
- Recommendation: Yes: JSON results still load.
- If unanswered: Do nothing until the reviewer answers.
- If yes: Recorded in the plan and changelog.
- If no: A converter is planned.

## Reports that may need closing (1)

- sphere-grid-study: issues #418 closed; close with `python3 scripts/build_visual_checks_index.py --root . --set-status sphere-grid-study led-to`

## Threads

- [Code audit before 3.0.0](https://bright-fakl.github.io/carto-flow-dev/threads/code-audit/): Open
- [Documentation audit before 3.0.0](https://bright-fakl.github.io/carto-flow-dev/threads/docs-audit/): Open
- [Flow cartogram on the sphere: tiny and collapsed regions](https://bright-fakl.github.io/carto-flow-dev/threads/flow-sphere-defects/): Waiting for you; waiting: D-34
- [Map model: one representation for plane and sphere](https://bright-fakl.github.io/carto-flow-dev/threads/map-model/): Waiting for you; waiting: D-42, D-44, D-45, D-46, D-47
- [Rectangles in the centroid and packing layouts](https://bright-fakl.github.io/carto-flow-dev/threads/rectangles/): Done
- [Rectangles: ellipses and the sphere](https://bright-fakl.github.io/carto-flow-dev/threads/rectangles-followups/): Open
- [Release 3.0.0: remaining steps](https://bright-fakl.github.io/carto-flow-dev/threads/release-3-0-0/): Open
- [Tile layout on the sphere](https://bright-fakl.github.io/carto-flow-dev/threads/sphere-tiles/): Open
- [Test audit before 3.0.0](https://bright-fakl.github.io/carto-flow-dev/threads/test-audit/): Open
- [Thread system and workflow](https://bright-fakl.github.io/carto-flow-dev/threads/thread-system/): Done
- [Voronoi cartogram on the sphere](https://bright-fakl.github.io/carto-flow-dev/threads/voronoi-sphere/): Done
