# Threads digest

Generated 2026-12-23 from the thread files and GitHub. Source of truth: the thread pages (https://bright-fakl.github.io/carto-flow-dev/threads/) and the working rules.

## How to answer

Reply with ids in any chat or session, several per message: `D-3 yes`, `D-4 no, <comment>`, `T-2 merge`.
Record an answer in the repository with `python3 scripts/answer.py D-3 yes "comment"` (carto-flow-dev), then push.
Working rules: https://github.com/bright-fakl/carto-flow-dev/blob/main/threads/WORKING-RULES.md

## Needs attention (2)

- issue #328 has an open PR (#330) but is in no thread. Fix: `python3 scripts/issues.py --track 328 --thread <slug>`
- issue #90 has been in no thread for 76 days. Fix: `python3 scripts/issues.py --track 90 --thread <slug> (or --defer 90, or --close 90 --reason "not planned" --yes)`

## Waiting for you (5)

Ordered by component (priority if set, then components with unblocked work, then those that unblock most items, then oldest); within a component decisions before tasks, blocked last, oldest first.

**flow** (2 open)

### D-25: 361: fix it by lowering the area floor for regions with a positive value, in 3.0.0?
- Thread: [Flow cartogram on the sphere: tiny and collapsed regions](https://bright-fakl.github.io/carto-flow-dev/threads/flow-sphere-defects/) [#361](https://github.com/bright-fakl/carto-flow/issues/361)
- Recommendation: Yes: a few lines that fix the reported case.
- If unanswered: Do nothing until the reviewer answers.
- If yes: An agent opens a PR with this fix, docs of error_floor, before/after figures and tests; after PR 402, which touches the same data.
- If no: Say whether to leave it, only report it, or wait until after 3.0.0.
- Brief (start; full text on the thread page): Cause: MorphOptions.error_floor (default 1e-3) raises small target areas, in the error and stopping test and in the target of component_scaling="flow". Antarctica stops at the floor, 9.7 times its target, and reads as o... Fix measured: Antarctica 1.08x, Falklands 1.02x, 288 instead of 420 iterations.

### D-27: Partial "prescale" (largest non-overlapping scale per component) plus "prescale-exact" that raises; file the poles crash and the below-cell warning?
- Thread: [Flow cartogram on the sphere: tiny and collapsed regions](https://bright-fakl.github.io/carto-flow-dev/threads/flow-sphere-defects/)
- Recommendation: Yes: the reviewer's design, with one fraction per component.
- If unanswered: Do nothing until the reviewer answers.
- If yes: Drafts are shown before creation: the poles crash (bug), a warning for targets below about a grid cell (enhancement), and the two prescale modes (enhancement, 3.0.0).
- If no: Say what differs.
- Brief (start; full text on the thread page): Design (reviewer, 2026-12-23): component_scaling="prescale" uses the largest scaling without overlap; "prescale-exact" scales fully and raises on overlap. World population, EPSG:8857, without Antarctica, 23 landmasses: full scaling overlaps 11 pairs. One common fraction is limited to 0.13; a fraction per landmass carries out 0.58 of the needed change of area (crude search...

**symbol-centroid** (1 open)

### T-15: Review and merge PR 405: square and rectangle symbols on the sphere
- Thread: [Rectangles: ellipses and the sphere](https://bright-fakl.github.io/carto-flow-dev/threads/rectangles-followups/) [#405](https://github.com/bright-fakl/carto-flow/pull/405)
- Expected: Review, then press merge.
- Brief (start; full text on the thread page): PR: #405, boxes on the sphere, open (feat/sphere-boxes into main). Carries out D-24. Closes #365. What to check: the figures in report sphere-boxes-pr. World, default spacing: 1-2 overlapping pairs of at most 1 %; spacing=0: 12-17 pairs up to 7 %. Run time 13-16 s centroid, 29-49 s packing, about 6 s for circles. A...

**symbol-tiles** (2 open)

### D-28: File an issue: animate_workflow(interpolation="linear") raises ValueError on world sphere data?
- Thread: [Tile layout on the sphere](https://bright-fakl.github.io/carto-flow-dev/threads/sphere-tiles/)
- Recommendation: Yes: a defect on main, found during D-20.
- If unanswered: Do nothing until the reviewer answers.
- If yes: It is reproduced, then the draft is shown before the issue is created.
- If no: Nothing is filed.
- Brief (start; full text on the thread page): Vertex counts differ between original and morphed regions (Antarctica at least). Reported by the subagent of PR 404, not verified independently; PR 404 does not fix it.

### T-16: Review and merge PR 404: cut animation frames at the view edge; fix the laea and aeqd fill
- Thread: [Tile layout on the sphere](https://bright-fakl.github.io/carto-flow-dev/threads/sphere-tiles/) [#404](https://github.com/bright-fakl/carto-flow/pull/404)
- Expected: Review, then press merge.
- Brief (start; full text on the thread page): PR: #404, open (fix/view-animation-cut into main). Carries out D-20. Issue 401 builds on it. What it does: animations interpolate in the computed coordinates, then project and cut each frame; a region containing the point opposite a laea/aeqd center no longer fills the disk.

## Threads

- [Code audit before 3.0.0](https://bright-fakl.github.io/carto-flow-dev/threads/code-audit/): Open
- [Documentation audit before 3.0.0](https://bright-fakl.github.io/carto-flow-dev/threads/docs-audit/): Open
- [Flow cartogram on the sphere: tiny and collapsed regions](https://bright-fakl.github.io/carto-flow-dev/threads/flow-sphere-defects/): Waiting for you; waiting: D-25, D-27
- [Rectangles in the centroid and packing layouts](https://bright-fakl.github.io/carto-flow-dev/threads/rectangles/): Done
- [Rectangles: ellipses and the sphere](https://bright-fakl.github.io/carto-flow-dev/threads/rectangles-followups/): Waiting for you; open #405 (ready, CI running); waiting: T-15
- [Release 3.0.0: remaining steps](https://bright-fakl.github.io/carto-flow-dev/threads/release-3-0-0/): Open
- [Tile layout on the sphere](https://bright-fakl.github.io/carto-flow-dev/threads/sphere-tiles/): Waiting for you; open #404 (ready, CI running); waiting: D-28, T-16
- [Test audit before 3.0.0](https://bright-fakl.github.io/carto-flow-dev/threads/test-audit/): Open
- [Thread system and workflow](https://bright-fakl.github.io/carto-flow-dev/threads/thread-system/): Done
- [Voronoi cartogram on the sphere](https://bright-fakl.github.io/carto-flow-dev/threads/voronoi-sphere/): Done
