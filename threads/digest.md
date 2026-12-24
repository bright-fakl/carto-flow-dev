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

### T-22 (approved, merge under 1 h ago): Review and merge PR 416: close folded rings along the right pole on the sphere
- Thread: [Flow cartogram on the sphere: tiny and collapsed regions](https://bright-fakl.github.io/carto-flow-dev/threads/flow-sphere-defects/) [#416](https://github.com/bright-fakl/carto-flow/pull/416)
- Action to take (recorded when approved): Review and merge PR 416: close folded rings along the right pole on the sphere
- Missing: PR 416 not merged

## Waiting for you (1)

Ordered by component (priority if set, then components with unblocked work, then those that unblock most items, then oldest); within a component decisions before tasks, blocked last, oldest first.

**flow** (1 open)

### D-34: 406: when a degraded ring still cannot be closed, end the run with the best iterate and a warning instead of raising?
- Thread: [Flow cartogram on the sphere: tiny and collapsed regions](https://bright-fakl.github.io/carto-flow-dev/threads/flow-sphere-defects/) [#406](https://github.com/bright-fakl/carto-flow/issues/406)
- Recommendation: Yes: the run is not lost.
- If unanswered: Do nothing until the reviewer answers.
- If yes: An agent implements it after PR 416 is merged.
- If no: Keep raising, or change the dynamics (not measured).
- Brief (start; full text on the thread page): After PR 416, long runs on coarse grids (32 to 128) can still raise: regions fold long before and rings wrap a pole partially. A prototype returned the best iterate in all five runs tried, with mean errors of 18 to 117...

## Reports that may need closing (1)

- sphere-grid-study: issues #418 closed; close with `python3 scripts/build_visual_checks_index.py --root . --set-status sphere-grid-study led-to`

## Threads

- [Code audit before 3.0.0](https://bright-fakl.github.io/carto-flow-dev/threads/code-audit/): Open
- [Documentation audit before 3.0.0](https://bright-fakl.github.io/carto-flow-dev/threads/docs-audit/): Open
- [Flow cartogram on the sphere: tiny and collapsed regions](https://bright-fakl.github.io/carto-flow-dev/threads/flow-sphere-defects/): Waiting for you; open #416 (ready, CI passing); waiting: D-34
- [Map model: one representation for plane and sphere](https://bright-fakl.github.io/carto-flow-dev/threads/map-model/): Open
- [Rectangles in the centroid and packing layouts](https://bright-fakl.github.io/carto-flow-dev/threads/rectangles/): Done
- [Rectangles: ellipses and the sphere](https://bright-fakl.github.io/carto-flow-dev/threads/rectangles-followups/): Open
- [Release 3.0.0: remaining steps](https://bright-fakl.github.io/carto-flow-dev/threads/release-3-0-0/): Open
- [Tile layout on the sphere](https://bright-fakl.github.io/carto-flow-dev/threads/sphere-tiles/): Open
- [Test audit before 3.0.0](https://bright-fakl.github.io/carto-flow-dev/threads/test-audit/): Open
- [Thread system and workflow](https://bright-fakl.github.io/carto-flow-dev/threads/thread-system/): Done
- [Voronoi cartogram on the sphere](https://bright-fakl.github.io/carto-flow-dev/threads/voronoi-sphere/): Done
