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

### D-38 (approved, yes under 1 h ago): Map model stage 1 before 3.0.0: keep the sphere state in results, animation and save?
- Thread: [Flow cartogram on the sphere: tiny and collapsed regions](https://bright-fakl.github.io/carto-flow-dev/threads/flow-sphere-defects/)
- Action to take (recorded when approved): An issue draft is shown for confirmation; then an agent implements it.
- Missing: no action recorded
- Reviewer comment: Reviewer direction: full implementation of the map model with today's grid before 3.0.0, with shortest-path edges and compaction support.

## Waiting for you (8)

Ordered by component (priority if set, then components with unblocked work, then those that unblock most items, then oldest); within a component decisions before tasks, blocked last, oldest first.

**flow** (8 open)

### D-33: 410: open a PR for the ring-start fix, then close pole rings in every animation frame; leave exported vertex counts as they are?
- Thread: [Flow cartogram on the sphere: tiny and collapsed regions](https://bright-fakl.github.io/carto-flow-dev/threads/flow-sphere-defects/) [#410](https://github.com/bright-fakl/carto-flow/issues/410)
- Recommendation: Yes: fixes both animation defects without changing results.
- If unanswered: Do nothing until the reviewer answers.
- If yes: The local fix is pushed as its own PR; a second PR closes rings per frame and closes 410; a correction is posted on the issue.
- If no: Say what differs, for example also give exported results equal vertex counts (option B).
- Brief (start; full text on the thread page): The crash: in the computed plane only Antarctica changes its vertex count (it stops going around the South Pole), a case the docs already describe; the issue wrongly says it is neither. A silent defect: a morph that reads an earlier result starts some rings at another vertex (131 rings after 300 iterations), so animations draw distorted frames without an error. Fixed locally (not pushed); geometries un...

### D-34: 406: when a degraded ring still cannot be closed, end the run with the best iterate and a warning instead of raising?
- Thread: [Flow cartogram on the sphere: tiny and collapsed regions](https://bright-fakl.github.io/carto-flow-dev/threads/flow-sphere-defects/) [#406](https://github.com/bright-fakl/carto-flow/issues/406)
- Recommendation: Yes: the run is not lost.
- If unanswered: Do nothing until the reviewer answers.
- If yes: An agent implements it after PR 416 is merged.
- If no: Keep raising, or change the dynamics (not measured).
- Brief (start; full text on the thread page): After PR 416, long runs on coarse grids (32 to 128) can still raise: regions fold long before and rings wrap a pole partially. A prototype returned the best iterate in all five runs tried, with mean errors of 18 to 117...

### D-35: 410: stop adding vertices to sphere results when converting them to longitude and latitude?
- Thread: [Flow cartogram on the sphere: tiny and collapsed regions](https://bright-fakl.github.io/carto-flow-dev/threads/flow-sphere-defects/) [#410](https://github.com/bright-fakl/carto-flow/issues/410)
- Recommendation: Yes: sphere results get fewer added vertices.
- If unanswered: Do nothing until the reviewer answers.
- If yes: An agent removes the densification of returned geometries, reports the differences with figures and opens a PR.
- If no: Returned geometries keep the added vertices; their counts differ between results.
- Brief (start; full text on the thread page): from_plane adds a vertex every 25 km to every returned sphere geometry, so that edges read as straight in longitude and latitude match the straight edges of the computation. World population, 300 iterations, without the... Correction: only input that is already projected keeps its vertex count. Longitude and latitude input computed in a projection also gets vertices added along long edges, on reading (Africa: 2756 to 8411), and results ke...

### D-37: 417: keep the stored ring form as the internal form instead of converting to unit vectors now?
- Thread: [Flow cartogram on the sphere: tiny and collapsed regions](https://bright-fakl.github.io/carto-flow-dev/threads/flow-sphere-defects/) [#417](https://github.com/bright-fakl/carto-flow/issues/417)
- Recommendation: Yes: the defects come from leaving that form.
- If unanswered: Do nothing until the reviewer answers.
- If yes: Drafts of the follow-up issues for the stages are shown for confirmation; issue 417 is closed.
- If no: Say which representation to pursue.
- Brief (start; full text on the thread page): The stored state holds no closure edges and vertices already move as unit vectors. Writing morphed rings as polygons and reading them back turns 289 rings into 290. Unit vectors with straight edges on the grid are not p...

### D-39: Map model stage 2 before 3.0.0: repair-crossings on the sphere?
- Thread: [Flow cartogram on the sphere: tiny and collapsed regions](https://bright-fakl.github.io/carto-flow-dev/threads/flow-sphere-defects/)
- Recommendation: Yes if the release can wait for it.
- If unanswered: Do nothing until the reviewer answers.
- If yes: An issue draft is shown for confirmation.
- If no: Later, after 3.0.0.
- Brief (start; full text on the thread page): The sphere has no crossing repair today. Estimated 300 to 500 lines. In the prototype repair removed crossings in 24 of 25 runs, adding vertices.

### D-40: Map model stages 3 and 4: fill the grid from borders and share one state for plane and sphere, before 3.0.0?
- Thread: [Flow cartogram on the sphere: tiny and collapsed regions](https://bright-fakl.github.io/carto-flow-dev/threads/flow-sphere-defects/)
- Recommendation: Yes: part of the full implementation.
- If unanswered: Do nothing until the reviewer answers.
- If yes: Part of the map model work in 3.0.0; issue drafts are shown for confirmation.
- If no: Not planned.
- Brief (start; full text on the thread page): Estimated 1,150 to 1,650 lines. Stage 3 alone inside today's code gave the same results, ran slower and one run stopped, so it should not be done alone. No accuracy gain.

### D-41: Map model stage 5: should sphere edges be shortest paths, decided before 3.0.0?
- Thread: [Flow cartogram on the sphere: tiny and collapsed regions](https://bright-fakl.github.io/carto-flow-dev/threads/flow-sphere-defects/)
- Recommendation: Yes: straight lon/lat edges reopen a pole defect.
- If unanswered: Do nothing until the reviewer answers.
- If yes: An issue draft is shown for confirmation.
- If no: Edges stay as today.
- Brief (start; full text on the thread page): Changes sphere results for long edges, so best in a major release. Estimated 200 to 300 lines. A triangle around the pole at 60 N gets 118 % too much area with straight longitude/latitude edges. On ordinary data it does...

### T-22: Review and merge PR 416: close folded rings along the right pole on the sphere
- Thread: [Flow cartogram on the sphere: tiny and collapsed regions](https://bright-fakl.github.io/carto-flow-dev/threads/flow-sphere-defects/) [#416](https://github.com/bright-fakl/carto-flow/pull/416)
- Expected: Review, then press merge.
- Brief (start; full text on the thread page): PR: #416, open (fix/sphere-hole-poles into main). Refs #406, does not close it (see D-34). What it does: a ring that folds over a pole is closed along the other pole, so it no longer raises "enclose both poles". Only states that raised before take the new path.

## Reports that may need closing (1)

- sphere-grid-study: issues #418 closed; close with `python3 scripts/build_visual_checks_index.py --root . --set-status sphere-grid-study led-to`

## Threads

- [Code audit before 3.0.0](https://bright-fakl.github.io/carto-flow-dev/threads/code-audit/): Open
- [Documentation audit before 3.0.0](https://bright-fakl.github.io/carto-flow-dev/threads/docs-audit/): Open
- [Flow cartogram on the sphere: tiny and collapsed regions](https://bright-fakl.github.io/carto-flow-dev/threads/flow-sphere-defects/): Waiting for you; open #416 (ready, CI passing); waiting: D-33, D-34, T-22, D-35, D-37, D-39, D-40, D-41
- [Rectangles in the centroid and packing layouts](https://bright-fakl.github.io/carto-flow-dev/threads/rectangles/): Done
- [Rectangles: ellipses and the sphere](https://bright-fakl.github.io/carto-flow-dev/threads/rectangles-followups/): Open
- [Release 3.0.0: remaining steps](https://bright-fakl.github.io/carto-flow-dev/threads/release-3-0-0/): Open
- [Tile layout on the sphere](https://bright-fakl.github.io/carto-flow-dev/threads/sphere-tiles/): Open
- [Test audit before 3.0.0](https://bright-fakl.github.io/carto-flow-dev/threads/test-audit/): Open
- [Thread system and workflow](https://bright-fakl.github.io/carto-flow-dev/threads/thread-system/): Done
- [Voronoi cartogram on the sphere](https://bright-fakl.github.io/carto-flow-dev/threads/voronoi-sphere/): Done
