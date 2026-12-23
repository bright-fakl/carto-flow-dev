# Threads digest

Generated 2026-12-23 from the thread files and GitHub. Source of truth: the thread pages (https://bright-fakl.github.io/carto-flow-dev/threads/) and the working rules.

## How to answer

Reply with ids in any chat or session, several per message: `D-3 yes`, `D-4 no, <comment>`, `T-2 merge`.
Record an answer in the repository with `python3 scripts/answer.py D-3 yes "comment"` (carto-flow-dev), then push.
Working rules: https://github.com/bright-fakl/carto-flow-dev/blob/main/threads/WORKING-RULES.md

## Needs attention (2)

- issue #328 has an open PR (#330) but is in no thread. Fix: `python3 scripts/issues.py --track 328 --thread <slug>`
- issue #90 has been in no thread for 76 days. Fix: `python3 scripts/issues.py --track 90 --thread <slug> (or --defer 90, or --close 90 --reason "not planned" --yes)`

## Approved, waiting for action (1)

The reviewer answered these; the action is not done yet. Act on the recorded text below (not on the current thread text), verify it, then record `python3 scripts/answer.py --acted ID "what was done"`. Claim first with `--start ID "who"`; on a failure record `--note ID "why"`. Stale after 4 hours. Never mark done without the fact.

### D-29 (in-progress, yes under 1 h ago): 405: add the numba pair kernel, the per-side angle fix and a 1.006 solver margin before merging?
- Thread: [Rectangles: ellipses and the sphere](https://bright-fakl.github.io/carto-flow-dev/threads/rectangles-followups/)
- Action to take (recorded when approved): An agent adds the three changes to PR 405 and regenerates the report figures and numbers.
- Missing: in progress, not yet recorded as done
- In progress by: coordinator session (subagent)

## Waiting for you (3)

Ordered by component (priority if set, then components with unblocked work, then those that unblock most items, then oldest); within a component decisions before tasks, blocked last, oldest first.

**flow** (2 open)

### D-30: File an issue: a Voronoi cartogram on the sphere with premorph moves a tiny input by about 31 km?
- Thread: [Flow cartogram on the sphere: tiny and collapsed regions](https://bright-fakl.github.io/carto-flow-dev/threads/flow-sphere-defects/)
- Recommendation: Yes: a wrong position, reproduced on main.
- If unanswered: Do nothing until the reviewer answers.
- If yes: The draft is shown before the issue is created.
- If no: Nothing is filed.
- Brief (start; full text on the thread page): Two 10 m boxes in EPSG:3857 spanning (0, 0) to (20, 10), projection="sphere": without premorph the result keeps these bounds, with premorph=True it is at about (-31094, -31231). Reproduced on main. Cause not known; not...

### T-18: Review and merge PR 411: Voronoi landmark on a collapsed region
- Thread: [Flow cartogram on the sphere: tiny and collapsed regions](https://bright-fakl.github.io/carto-flow-dev/threads/flow-sphere-defects/) [#411](https://github.com/bright-fakl/carto-flow/pull/411)
- Expected: Review, then press merge.
- Brief (start; full text on the thread page): PR: #411, open (fix/voronoi-collapsed-landmark into main). Closes #403. What it does: a landmark on a region of zero area goes to its cell's representative point instead of raising; a polygon landmark keeps its size and is clipped to the cell.

**symbol-centroid** (1 open)

### T-15: Review and merge PR 405: square and rectangle symbols on the sphere
- Thread: [Rectangles: ellipses and the sphere](https://bright-fakl.github.io/carto-flow-dev/threads/rectangles-followups/) [#405](https://github.com/bright-fakl/carto-flow/pull/405)
- Expected: Review, then press merge.
- Brief (start; full text on the thread page): PR: #405, boxes on the sphere, open (feat/sphere-boxes into main). Carries out D-24. Closes #365. What to check: the figures in report sphere-boxes-pr. World, default spacing: 1-2 overlapping pairs of at most 1 %; spacing=0: 12-17 pairs up to 7 %. Run time 13-16 s centroid, 29-49 s packing, about 6 s for circles. A...

## Threads

- [Code audit before 3.0.0](https://bright-fakl.github.io/carto-flow-dev/threads/code-audit/): Open
- [Documentation audit before 3.0.0](https://bright-fakl.github.io/carto-flow-dev/threads/docs-audit/): Open
- [Flow cartogram on the sphere: tiny and collapsed regions](https://bright-fakl.github.io/carto-flow-dev/threads/flow-sphere-defects/): Waiting for you; open #411 (ready, CI running); waiting: D-30, T-18
- [Rectangles in the centroid and packing layouts](https://bright-fakl.github.io/carto-flow-dev/threads/rectangles/): Done
- [Rectangles: ellipses and the sphere](https://bright-fakl.github.io/carto-flow-dev/threads/rectangles-followups/): Waiting for you; open #405 (ready, CI passing); waiting: T-15
- [Release 3.0.0: remaining steps](https://bright-fakl.github.io/carto-flow-dev/threads/release-3-0-0/): Open
- [Tile layout on the sphere](https://bright-fakl.github.io/carto-flow-dev/threads/sphere-tiles/): Open
- [Test audit before 3.0.0](https://bright-fakl.github.io/carto-flow-dev/threads/test-audit/): Open
- [Thread system and workflow](https://bright-fakl.github.io/carto-flow-dev/threads/thread-system/): Done
- [Voronoi cartogram on the sphere](https://bright-fakl.github.io/carto-flow-dev/threads/voronoi-sphere/): Done
