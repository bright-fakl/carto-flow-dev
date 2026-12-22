# Threads digest

Generated 2026-12-22 from the thread files and GitHub. Source of truth: the thread pages (https://bright-fakl.github.io/carto-flow-dev/threads/) and the working rules.

## How to answer

Reply with ids in any chat or session, several per message: `D-3 yes`, `D-4 no, <comment>`, `T-2 merge`.
Record an answer in the repository with `python3 scripts/answer.py D-3 yes "comment"` (carto-flow-dev), then push.
Working rules: https://github.com/bright-fakl/carto-flow-dev/blob/main/threads/WORKING-RULES.md

## Needs attention (3)

- issue #328 has an open PR (#330) but is in no thread. Fix: `add `issue = 328` to an [[items]] entry of a thread file under threads/ (or start a thread with scripts/issues.py new --thread new:<slug>)`
- issue #79 has been in no thread for 78 days. Fix: `add `issue = 79` to an [[items]] entry of a thread file under threads/ (or start a thread with scripts/issues.py new --thread new:<slug>)`
- issue #90 has been in no thread for 75 days. Fix: `add `issue = 90` to an [[items]] entry of a thread file under threads/ (or start a thread with scripts/issues.py new --thread new:<slug>)`

## Approved, waiting for action (2)

The reviewer answered these; the action is not done yet. Act on the recorded text below (not on the current thread text), verify it, then record `python3 scripts/answer.py --acted ID "what was done"`. Claim first with `--start ID "who"`; on a failure record `--note ID "why"`. Stale after 4 hours. Never mark done without the fact.

### D-3 (approved, yes 1 h ago): 385: prune the owner search of the relaxation (_owners) in a third PR after PR 2?
- Thread: [Voronoi cartogram on the sphere](https://bright-fakl.github.io/carto-flow-dev/threads/voronoi-sphere/)
- Action to take (recorded when approved): A third PR prunes the owner search after PR 2.
- Missing: no action recorded
- Note: waits for PR 2 of issue 385 (kernel, in progress) to be merged; the third PR (owner search pruning) starts after that

### T-4 (approved, merge under 1 h ago): Review PR 387 (numba spherical area kernel for the sphere Voronoi solve, #385) and merge it.
- Thread: [Voronoi cartogram on the sphere](https://bright-fakl.github.io/carto-flow-dev/threads/voronoi-sphere/) [#387](https://github.com/bright-fakl/carto-flow/pull/387)
- Action to take (recorded when approved): Review PR 387 (numba spherical area kernel for the sphere Voronoi solve, #385) and merge it.
- Missing: PR 387 not merged
- Note: PR 387: tests-and-type-check on Python 3.10 failed (mypy, one reassignment in _sphere_kernels.py); fixed and pushed; CI rerunning; merge after all 9 jobs pass

## Waiting for you (0)

Ordered by component (priority if set, then components with unblocked work, then those that unblock most items, then oldest); within a component decisions before tasks, blocked last, oldest first.

## Threads

- [Code audit before 3.0.0](https://bright-fakl.github.io/carto-flow-dev/threads/code-audit/): Open
- [Documentation audit before 3.0.0](https://bright-fakl.github.io/carto-flow-dev/threads/docs-audit/): Open
- [Flow cartogram on the sphere: tiny and collapsed regions](https://bright-fakl.github.io/carto-flow-dev/threads/flow-sphere-defects/): Open
- [Rectangles in the centroid and packing layouts](https://bright-fakl.github.io/carto-flow-dev/threads/rectangles/): Done
- [Rectangles: ellipses and the sphere](https://bright-fakl.github.io/carto-flow-dev/threads/rectangles-followups/): Open
- [Release 3.0.0: remaining steps](https://bright-fakl.github.io/carto-flow-dev/threads/release-3-0-0/): Open
- [Tile layout on the sphere](https://bright-fakl.github.io/carto-flow-dev/threads/sphere-tiles/): Open
- [Test audit before 3.0.0](https://bright-fakl.github.io/carto-flow-dev/threads/test-audit/): Open
- [Thread system and workflow](https://bright-fakl.github.io/carto-flow-dev/threads/thread-system/): Done
- [Voronoi cartogram on the sphere](https://bright-fakl.github.io/carto-flow-dev/threads/voronoi-sphere/): In review; open #387 (ready, CI running)
