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

### D-20 (in-progress, yes under 1 h ago): Follow up on PR 400: fix laea/aeqd and rotated views in animations, and leave interrupted, transverse and oblique projections?
- Thread: [Tile layout on the sphere](https://bright-fakl.github.io/carto-flow-dev/threads/sphere-tiles/)
- Action to take (recorded when approved): A PR after 399 fixes the laea and aeqd fill and cuts animation frames after interpolation, just before drawing.
- Missing: in progress, not yet recorded as done
- In progress by: coordinator session (subagent)

### D-24 (in-progress, yes under 1 h ago): 365: implement oriented boxes on the sphere in one PR, for 3.0.0?
- Thread: [Rectangles: ellipses and the sphere](https://bright-fakl.github.io/carto-flow-dev/threads/rectangles-followups/)
- Action to take (recorded when approved): An agent implements it in one PR, after the open sphere PRs, and corrects the error message.
- Missing: in progress, not yet recorded as done
- In progress by: coordinator session (subagent)

## Waiting for you (2)

Ordered by component (priority if set, then components with unblocked work, then those that unblock most items, then oldest); within a component decisions before tasks, blocked last, oldest first.

**flow** (2 open)

### D-25: 361: fix it by lowering the area floor for regions with a positive value, in 3.0.0?
- Thread: [Flow cartogram on the sphere: tiny and collapsed regions](https://bright-fakl.github.io/carto-flow-dev/threads/flow-sphere-defects/) [#361](https://github.com/bright-fakl/carto-flow/issues/361)
- Recommendation: Yes: a few lines that fix the reported case.
- If unanswered: Do nothing until the reviewer answers.
- If yes: An agent opens a PR with this fix, docs of error_floor, before/after figures and tests; after PR 402, which touches the same data.
- If no: Say whether to leave it, only report it, or wait until after 3.0.0.
- Brief (start; full text on the thread page): Cause: MorphOptions.error_floor (default 1e-3) raises small target areas, in the error and stopping test and in the target of component_scaling="flow". Antarctica stops at the floor, 9.7 times its target, and reads as o... Fix measured: Antarctica 1.08x, Falklands 1.02x, 288 instead of 420 iterations.

### D-27: Flow findings: file only the sphere crash as a bug, warn for targets below a grid cell, and raise on prescale overlap?
- Thread: [Flow cartogram on the sphere: tiny and collapsed regions](https://bright-fakl.github.io/carto-flow-dev/threads/flow-sphere-defects/)
- Recommendation: Yes: resolution is a limit to report; an overlap can never be morphed away.
- If unanswered: Do nothing until the reviewer answers.
- If yes: Drafts are shown for three issues before creation: the poles crash (bug), a warning for targets below about a grid cell (enhancement), and raising on prescale overlap (enhancement, 3.0.0).
- If no: Say which differ.
- Brief (start; full text on the thread page): Below-cell region (synthetic, error_floor=0): 12.7 times its target at grid 256, 4.7 at 512, 1.9 at 1024: a resolution limit. A single-grid run gives no warning about it. Prescale overlap: the morph is a continuous map, so overlapping regions stay overlapping in the result. Proposed: raise above the existing 1 % threshold and name component_scaling="flow". Voronoi prescale_components use...

## Threads

- [Code audit before 3.0.0](https://bright-fakl.github.io/carto-flow-dev/threads/code-audit/): Open
- [Documentation audit before 3.0.0](https://bright-fakl.github.io/carto-flow-dev/threads/docs-audit/): Open
- [Flow cartogram on the sphere: tiny and collapsed regions](https://bright-fakl.github.io/carto-flow-dev/threads/flow-sphere-defects/): Waiting for you; waiting: D-25, D-27
- [Rectangles in the centroid and packing layouts](https://bright-fakl.github.io/carto-flow-dev/threads/rectangles/): Done
- [Rectangles: ellipses and the sphere](https://bright-fakl.github.io/carto-flow-dev/threads/rectangles-followups/): Open
- [Release 3.0.0: remaining steps](https://bright-fakl.github.io/carto-flow-dev/threads/release-3-0-0/): Open
- [Tile layout on the sphere](https://bright-fakl.github.io/carto-flow-dev/threads/sphere-tiles/): Open
- [Test audit before 3.0.0](https://bright-fakl.github.io/carto-flow-dev/threads/test-audit/): Open
- [Thread system and workflow](https://bright-fakl.github.io/carto-flow-dev/threads/thread-system/): Done
- [Voronoi cartogram on the sphere](https://bright-fakl.github.io/carto-flow-dev/threads/voronoi-sphere/): Done
