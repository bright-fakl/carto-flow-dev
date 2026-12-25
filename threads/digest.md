# Threads digest

Generated 2026-12-24 from the thread files and GitHub. Source of truth: the thread pages (https://bright-fakl.github.io/carto-flow-dev/threads/) and the working rules.

## How to answer

Reply with ids in any chat or session, several per message: `D-3 yes`, `D-4 no, <comment>`, `T-2 merge`.
Record an answer in the repository with `python3 scripts/answer.py D-3 yes "comment"` (carto-flow-dev), then push.
Working rules: https://github.com/bright-fakl/carto-flow-dev/blob/main/threads/WORKING-RULES.md

## Needs attention (2)

- issue #328 has an open PR (#330) but is in no thread. Fix: `python3 scripts/issues.py --track 328 --thread <slug>`
- issue #90 has been in no thread for 78 days. Fix: `python3 scripts/issues.py --track 90 --thread <slug> (or --defer 90, or --close 90 --reason "not planned" --yes)`

## Approved, waiting for action (3)

The reviewer answered these; the action is not done yet. Act on the recorded text below (not on the current thread text), verify it, then record `python3 scripts/answer.py --acted ID "what was done"`. Claim first with `--start ID "who"`; on a failure record `--note ID "why"`. Stale after 4 hours. Never mark done without the fact.

### T-42 (approved, merge under 1 h ago): Review and merge PR 457: map model step 8, Voronoi accepts results with crossing outlines
- Thread: [Map model: one representation for plane and sphere](https://bright-fakl.github.io/carto-flow-dev/threads/map-model/) [#457](https://github.com/bright-fakl/carto-flow/pull/457)
- Action to take (recorded when approved): Review and merge PR 457: map model step 8, Voronoi accepts results with crossing outlines
- Missing: PR 457 not merged

### T-43 (approved, merge under 1 h ago): Review and merge PR 458: map model step 8, docs and migration guide
- Thread: [Map model: one representation for plane and sphere](https://bright-fakl.github.io/carto-flow-dev/threads/map-model/) [#458](https://github.com/bright-fakl/carto-flow/pull/458)
- Action to take (recorded when approved): Review and merge PR 458: map model step 8, docs and migration guide
- Missing: PR 458 not merged
- Reviewer comment: PR 458 can be merged, said in chat (after 457)

### T-41 (approved, merge under 1 h ago): Review and merge PR 456: map model step 8, sphere flow input read once
- Thread: [Map model: one representation for plane and sphere](https://bright-fakl.github.io/carto-flow-dev/threads/map-model/) [#456](https://github.com/bright-fakl/carto-flow/pull/456)
- Action to take (recorded when approved): Review and merge PR 456: map model step 8, sphere flow input read once
- Missing: PR 456 not merged
- Reviewer comment: PR 456 can be merged, said in chat

## Waiting for you (3)

Ordered by component (priority if set, then components with unblocked work, then those that unblock most items, then oldest); within a component decisions before tasks, blocked last, oldest first.

**flow** (1 open)

### T-45: Review and merge PR 461: results give their map to the next function
- Thread: [Map model: one representation for plane and sphere](https://bright-fakl.github.io/carto-flow-dev/threads/map-model/) [#461](https://github.com/bright-fakl/carto-flow/pull/461)
- Expected: Review, then press merge.
- Brief (start; full text on the thread page): PR: #461, open. What it does: Symbol and tile layouts and the Voronoi pre-morph take the map of a sphere result.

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
- [Map model: one representation for plane and sphere](https://bright-fakl.github.io/carto-flow-dev/threads/map-model/): Waiting for you; open #461 (ready, CI running), #456 (ready, CI running), #457 (ready, CI running), #458 (ready, CI passing); waiting: T-45
- [Rectangles in the centroid and packing layouts](https://bright-fakl.github.io/carto-flow-dev/threads/rectangles/): Done
- [Rectangles: ellipses and the sphere](https://bright-fakl.github.io/carto-flow-dev/threads/rectangles-followups/): Open
- [Release 3.0.0: remaining steps](https://bright-fakl.github.io/carto-flow-dev/threads/release-3-0-0/): Waiting for you; open #462 (ready, CI running), #459 (ready, CI running); waiting: T-44, T-46
- [Tile layout on the sphere](https://bright-fakl.github.io/carto-flow-dev/threads/sphere-tiles/): Open
- [Test audit before 3.0.0](https://bright-fakl.github.io/carto-flow-dev/threads/test-audit/): Open
- [Thread system and workflow](https://bright-fakl.github.io/carto-flow-dev/threads/thread-system/): Done
- [Voronoi cartogram on the sphere](https://bright-fakl.github.io/carto-flow-dev/threads/voronoi-sphere/): Done
