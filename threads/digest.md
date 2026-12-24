# Threads digest

Generated 2026-12-24 from the thread files and GitHub. Source of truth: the thread pages (https://bright-fakl.github.io/carto-flow-dev/threads/) and the working rules.

## How to answer

Reply with ids in any chat or session, several per message: `D-3 yes`, `D-4 no, <comment>`, `T-2 merge`.
Record an answer in the repository with `python3 scripts/answer.py D-3 yes "comment"` (carto-flow-dev), then push.
Working rules: https://github.com/bright-fakl/carto-flow-dev/blob/main/threads/WORKING-RULES.md

## Needs attention (3)

- D-52: in progress by coordinator (subagents) for 4 h without a result. Fix: `python3 scripts/answer.py --release D-52`
- issue #328 has an open PR (#330) but is in no thread. Fix: `python3 scripts/issues.py --track 328 --thread <slug>`
- issue #90 has been in no thread for 78 days. Fix: `python3 scripts/issues.py --track 90 --thread <slug> (or --defer 90, or --close 90 --reason "not planned" --yes)`

## Approved, waiting for action (2)

The reviewer answered these; the action is not done yet. Act on the recorded text below (not on the current thread text), verify it, then record `python3 scripts/answer.py --acted ID "what was done"`. Claim first with `--start ID "who"`; on a failure record `--note ID "why"`. Stale after 4 hours. Never mark done without the fact.

### D-52 (in-progress, STALE, yes 4 h ago): When a result is passed to a Voronoi, symbol or tile cartogram, should its coordinates and landmarks carry on?
- Thread: [Map model: one representation for plane and sphere](https://bright-fakl.github.io/carto-flow-dev/threads/map-model/)
- Action to take (recorded when approved): PR 440 is changed to do both; PR 441 is checked for landmarks.
- Missing: in progress, not yet recorded as done
- In progress by: coordinator (subagents)

### D-51 (approved, yes under 1 h ago): Map model: keep the flat equal-area view for the symbol layout calculations on the sphere?
- Thread: [Map model: one representation for plane and sphere](https://bright-fakl.github.io/carto-flow-dev/threads/map-model/)
- Action to take (recorded when approved): PR 440 stays as it is; step 8 keeps what these layouts need.
- Missing: no action recorded
- Reviewer comment: remove the flat view and merge PR 446, said in chat

## Waiting for you (2)

Ordered by component (priority if set, then components with unblocked work, then those that unblock most items, then oldest); within a component decisions before tasks, blocked last, oldest first.

**flow** (1 open)

### T-36: Merge PR 446: sphere symbol layouts without the flat view
- Thread: [Map model: one representation for plane and sphere](https://bright-fakl.github.io/carto-flow-dev/threads/map-model/) [#446](https://github.com/bright-fakl/carto-flow/pull/446)
- Expected: Review, then press merge.
- Brief (start; full text on the thread page): PR: #446, "refactor: sphere symbol and tile layouts without the flat equal-area view (D-51)", open (TODO: branch and base) What it does: TODO (from the PR body)

**release** (1 open)

### T-34: Review and merge PR 447: size_max_value gives a common size scale
- Thread: [Release 3.0.0: remaining steps](https://bright-fakl.github.io/carto-flow-dev/threads/release-3-0-0/) [#447](https://github.com/bright-fakl/carto-flow/pull/447)
- Expected: Review, then press merge.
- Brief (start; full text on the thread page): PR: #447, open. Closes #433. What it does: a symbol of size_max_value gets the area of the mean region, for total and max normalization. Without size_max_value nothing changes.

## Reports that may need closing (2)

- sphere-grid-study: issues #418 closed; close with `python3 scripts/build_visual_checks_index.py --root . --set-status sphere-grid-study led-to`
- sphere-outline-representation: issues #417 closed; close with `python3 scripts/build_visual_checks_index.py --root . --set-status sphere-outline-representation led-to`

## Threads

- [Code audit before 3.0.0](https://bright-fakl.github.io/carto-flow-dev/threads/code-audit/): Open
- [Documentation audit before 3.0.0](https://bright-fakl.github.io/carto-flow-dev/threads/docs-audit/): Open
- [Flow cartogram on the sphere: tiny and collapsed regions](https://bright-fakl.github.io/carto-flow-dev/threads/flow-sphere-defects/): Done
- [Map model: one representation for plane and sphere](https://bright-fakl.github.io/carto-flow-dev/threads/map-model/): Waiting for you; open #446 (ready, CI running); waiting: T-36
- [Rectangles in the centroid and packing layouts](https://bright-fakl.github.io/carto-flow-dev/threads/rectangles/): Done
- [Rectangles: ellipses and the sphere](https://bright-fakl.github.io/carto-flow-dev/threads/rectangles-followups/): Open
- [Release 3.0.0: remaining steps](https://bright-fakl.github.io/carto-flow-dev/threads/release-3-0-0/): Waiting for you; open #447 (ready, CI running); waiting: T-34
- [Tile layout on the sphere](https://bright-fakl.github.io/carto-flow-dev/threads/sphere-tiles/): Open
- [Test audit before 3.0.0](https://bright-fakl.github.io/carto-flow-dev/threads/test-audit/): Open
- [Thread system and workflow](https://bright-fakl.github.io/carto-flow-dev/threads/thread-system/): Done
- [Voronoi cartogram on the sphere](https://bright-fakl.github.io/carto-flow-dev/threads/voronoi-sphere/): Done
