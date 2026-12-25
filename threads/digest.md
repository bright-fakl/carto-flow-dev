# Threads digest

Generated 2026-12-25 from the thread files and GitHub. Source of truth: the thread pages (https://bright-fakl.github.io/carto-flow-dev/threads/) and the working rules.

## How to answer

Reply with ids in any chat or session, several per message: `D-3 yes`, `D-4 no, <comment>`, `T-2 merge`.
Record an answer in the repository with `python3 scripts/answer.py D-3 yes "comment"` (carto-flow-dev), then push.
Working rules: https://github.com/bright-fakl/carto-flow-dev/blob/main/threads/WORKING-RULES.md

## Needs attention (2)

- issue #328 has an open PR (#330) but is in no thread. Fix: `python3 scripts/issues.py --track 328 --thread <slug>`
- issue #90 has been in no thread for 78 days. Fix: `python3 scripts/issues.py --track 90 --thread <slug> (or --defer 90, or --close 90 --reason "not planned" --yes)`

## Approved, waiting for action (1)

The reviewer answered these; the action is not done yet. Act on the recorded text below (not on the current thread text), verify it, then record `python3 scripts/answer.py --acted ID "what was done"`. Claim first with `--start ID "who"`; on a failure record `--note ID "why"`. Stale after 4 hours. Never mark done without the fact.

### D-62 (approved, yes under 1 h ago): Step 8: how should Voronoi treat a result whose outlines cross?
- Thread: [Map model: one representation for plane and sphere](https://bright-fakl.github.io/carto-flow-dev/threads/map-model/)
- Action to take (recorded when approved): Kept as built in PR 457.
- Missing: no action recorded
- Reviewer comment: take the area inside the outline, with a warning

## Waiting for you (5)

Ordered by component (priority if set, then components with unblocked work, then those that unblock most items, then oldest); within a component decisions before tasks, blocked last, oldest first.

**flow** (4 open)

### T-40: Review and merge PR 455: map model step 8, removals, results unchanged
- Thread: [Map model: one representation for plane and sphere](https://bright-fakl.github.io/carto-flow-dev/threads/map-model/) [#455](https://github.com/bright-fakl/carto-flow/pull/455)
- Expected: Review, then press merge.
- Brief (start; full text on the thread page): PR: #455, open. What it does: Removes uncalled private functions and merges the two result-input modules.

### T-41: Review and merge PR 456: map model step 8, sphere flow input read once
- Thread: [Map model: one representation for plane and sphere](https://bright-fakl.github.io/carto-flow-dev/threads/map-model/) [#456](https://github.com/bright-fakl/carto-flow/pull/456)
- Expected: Review, then press merge.
- Brief (start; full text on the thread page): PR: #456, open. What it does: Results change only by rounding; fixes added points being doubled for near-identical corners.

### T-42: Review and merge PR 457: map model step 8, Voronoi accepts results with crossing outlines
- Thread: [Map model: one representation for plane and sphere](https://bright-fakl.github.io/carto-flow-dev/threads/map-model/) [#457](https://github.com/bright-fakl/carto-flow/pull/457)
- Expected: Review, then press merge.
- Brief (start; full text on the thread page): PR: #457, open. What it does: A crossed region is taken as the area inside its outline, with a warning.

### T-43: Review and merge PR 458: map model step 8, docs and migration guide
- Thread: [Map model: one representation for plane and sphere](https://bright-fakl.github.io/carto-flow-dev/threads/map-model/) [#458](https://github.com/bright-fakl/carto-flow/pull/458)
- Expected: Review, then press merge.
- Brief (start; full text on the thread page): PR: #458, open. What it does: Documents the map model.

**release** (1 open)

### T-39: Review and merge PR 454: compaction no longer empties Tennessee
- Thread: [Release 3.0.0: remaining steps](https://bright-fakl.github.io/carto-flow-dev/threads/release-3-0-0/) [#454](https://github.com/bright-fakl/carto-flow/pull/454)
- Expected: Review, then press merge.
- Brief (start; full text on the thread page): PR: #454, open. Closes #453. What it does: keeps polygons nested in a repaired region and warns when a region comes back empty. Only the Tennessee row differs from main.

## Reports that may need closing (2)

- sphere-grid-study: issues #418 closed; close with `python3 scripts/build_visual_checks_index.py --root . --set-status sphere-grid-study led-to`
- sphere-outline-representation: issues #417 closed; close with `python3 scripts/build_visual_checks_index.py --root . --set-status sphere-outline-representation led-to`

## Threads

- [Code audit before 3.0.0](https://bright-fakl.github.io/carto-flow-dev/threads/code-audit/): Open
- [Documentation audit before 3.0.0](https://bright-fakl.github.io/carto-flow-dev/threads/docs-audit/): Open
- [Flow cartogram on the sphere: tiny and collapsed regions](https://bright-fakl.github.io/carto-flow-dev/threads/flow-sphere-defects/): Done
- [Map model: one representation for plane and sphere](https://bright-fakl.github.io/carto-flow-dev/threads/map-model/): Waiting for you; open #455 (ready, CI passing), #456 (ready, CI passing), #457 (ready, CI passing), #458 (ready, CI passing); waiting: T-40, T-41, T-42, T-43
- [Rectangles in the centroid and packing layouts](https://bright-fakl.github.io/carto-flow-dev/threads/rectangles/): Done
- [Rectangles: ellipses and the sphere](https://bright-fakl.github.io/carto-flow-dev/threads/rectangles-followups/): Open
- [Release 3.0.0: remaining steps](https://bright-fakl.github.io/carto-flow-dev/threads/release-3-0-0/): Waiting for you; open #454 (ready, CI passing); waiting: T-39
- [Tile layout on the sphere](https://bright-fakl.github.io/carto-flow-dev/threads/sphere-tiles/): Open
- [Test audit before 3.0.0](https://bright-fakl.github.io/carto-flow-dev/threads/test-audit/): Open
- [Thread system and workflow](https://bright-fakl.github.io/carto-flow-dev/threads/thread-system/): Done
- [Voronoi cartogram on the sphere](https://bright-fakl.github.io/carto-flow-dev/threads/voronoi-sphere/): Done
