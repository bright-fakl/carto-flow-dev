# Threads digest

Generated 2026-12-23 from the thread files and GitHub. Source of truth: the thread pages (https://bright-fakl.github.io/carto-flow-dev/threads/) and the working rules.

## How to answer

Reply with ids in any chat or session, several per message: `D-3 yes`, `D-4 no, <comment>`, `T-2 merge`.
Record an answer in the repository with `python3 scripts/answer.py D-3 yes "comment"` (carto-flow-dev), then push.
Working rules: https://github.com/bright-fakl/carto-flow-dev/blob/main/threads/WORKING-RULES.md

## Needs attention (2)

- issue #328 has an open PR (#330) but is in no thread. Fix: `python3 scripts/issues.py --track 328 --thread <slug>`
- issue #90 has been in no thread for 76 days. Fix: `python3 scripts/issues.py --track 90 --thread <slug> (or --defer 90, or --close 90 --reason "not planned" --yes)`

## Approved, waiting for action (2)

The reviewer answered these; the action is not done yet. Act on the recorded text below (not on the current thread text), verify it, then record `python3 scripts/answer.py --acted ID "what was done"`. Claim first with `--start ID "who"`; on a failure record `--note ID "why"`. Stale after 4 hours. Never mark done without the fact.

### D-32 (in-progress, yes under 1 h ago): PR 413: let "prescale" on the sphere also grow landmasses up to contact, as in the plane?
- Thread: [Flow cartogram on the sphere: tiny and collapsed regions](https://bright-fakl.github.io/carto-flow-dev/threads/flow-sphere-defects/)
- Action to take (recorded when approved): The PR is changed; if the sphere results get worse, that is reported and the change is not pushed.
- Missing: in progress, not yet recorded as done
- In progress by: coordinator session (subagent)

### T-19 (approved, merge under 1 h ago): Review and merge PR 412: warn when a flow cartogram target is too small for the grid
- Thread: [Flow cartogram on the sphere: tiny and collapsed regions](https://bright-fakl.github.io/carto-flow-dev/threads/flow-sphere-defects/) [#412](https://github.com/bright-fakl/carto-flow/pull/412)
- Action to take (recorded when approved): Review and merge PR 412: warn when a flow cartogram target is too small for the grid
- Missing: PR 412 not merged

## Waiting for you (2)

Ordered by component (priority if set, then components with unblocked work, then those that unblock most items, then oldest); within a component decisions before tasks, blocked last, oldest first.

**flow** (1 open)

### T-20: Review and merge PR 413: prescale stops before landmasses overlap, prescale-exact raises
- Thread: [Flow cartogram on the sphere: tiny and collapsed regions](https://bright-fakl.github.io/carto-flow-dev/threads/flow-sphere-defects/) [#413](https://github.com/bright-fakl/carto-flow/pull/413)
- Expected: Review, then press merge.
- Brief (start; full text on the thread page): PR: #413, open (feat/prescale-no-overlap into main). Closes #408. World, EPSG:8857: mean error 38 % and 15 overlapping pairs today; partial prescale 1.5 % and none; flow 1.4 %. The morph achieves 89 % of the size change left by pre-scaling.

**symbol-centroid** (1 open)

### T-15: Review and merge PR 405: square and rectangle symbols on the sphere
- Thread: [Rectangles: ellipses and the sphere](https://bright-fakl.github.io/carto-flow-dev/threads/rectangles-followups/) [#405](https://github.com/bright-fakl/carto-flow/pull/405)
- Expected: Review, then press merge.
- Brief (start; full text on the thread page): PR: #405, boxes on the sphere, open (feat/sphere-boxes into main, head e7830e8). Carries out D-24 and D-29. Closes #365. What to check: the figures in report sphere-boxes-pr. World: no overlap above 0.5 % at default spacing; spacing=0 leaves 1-2 pairs of at most 0.9 % in packing. Run time 7-11 s, about 6 s for circles.

## Threads

- [Code audit before 3.0.0](https://bright-fakl.github.io/carto-flow-dev/threads/code-audit/): Open
- [Documentation audit before 3.0.0](https://bright-fakl.github.io/carto-flow-dev/threads/docs-audit/): Open
- [Flow cartogram on the sphere: tiny and collapsed regions](https://bright-fakl.github.io/carto-flow-dev/threads/flow-sphere-defects/): Waiting for you; open #413 (ready, CI running), #412 (ready, CI running); waiting: T-20
- [Rectangles in the centroid and packing layouts](https://bright-fakl.github.io/carto-flow-dev/threads/rectangles/): Done
- [Rectangles: ellipses and the sphere](https://bright-fakl.github.io/carto-flow-dev/threads/rectangles-followups/): Waiting for you; open #405 (ready, CI running); waiting: T-15
- [Release 3.0.0: remaining steps](https://bright-fakl.github.io/carto-flow-dev/threads/release-3-0-0/): Open
- [Tile layout on the sphere](https://bright-fakl.github.io/carto-flow-dev/threads/sphere-tiles/): Open
- [Test audit before 3.0.0](https://bright-fakl.github.io/carto-flow-dev/threads/test-audit/): Open
- [Thread system and workflow](https://bright-fakl.github.io/carto-flow-dev/threads/thread-system/): Done
- [Voronoi cartogram on the sphere](https://bright-fakl.github.io/carto-flow-dev/threads/voronoi-sphere/): Done
