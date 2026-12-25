# Threads digest

Generated 2026-12-25 from the thread files and GitHub. Source of truth: the thread pages (https://bright-fakl.github.io/carto-flow-dev/threads/) and the working rules.

## How to answer

Reply with ids in any chat or session, several per message: `D-3 yes`, `D-4 no, <comment>`, `T-2 merge`.
Record an answer in the repository with `python3 scripts/answer.py D-3 yes "comment"` (carto-flow-dev), then push.
Working rules: https://github.com/bright-fakl/carto-flow-dev/blob/main/threads/WORKING-RULES.md

## Needs attention (3)

- D-52: in progress by coordinator (subagents) for 4 h without a result. Fix: `python3 scripts/answer.py --release D-52`
- issue #328 has an open PR (#330) but is in no thread. Fix: `python3 scripts/issues.py --track 328 --thread <slug>`
- issue #90 has been in no thread for 78 days. Fix: `python3 scripts/issues.py --track 90 --thread <slug> (or --defer 90, or --close 90 --reason "not planned" --yes)`

## Approved, waiting for action (1)

The reviewer answered these; the action is not done yet. Act on the recorded text below (not on the current thread text), verify it, then record `python3 scripts/answer.py --acted ID "what was done"`. Claim first with `--start ID "who"`; on a failure record `--note ID "why"`. Stale after 4 hours. Never mark done without the fact.

### D-52 (in-progress, STALE, yes 4 h ago): When a result is passed to a Voronoi, symbol or tile cartogram, should its coordinates and landmarks carry on?
- Thread: [Map model: one representation for plane and sphere](https://bright-fakl.github.io/carto-flow-dev/threads/map-model/)
- Action to take (recorded when approved): PR 440 is changed to do both; PR 441 is checked for landmarks.
- Missing: in progress, not yet recorded as done
- In progress by: coordinator (subagents)

## Waiting for you (5)

Ordered by component (priority if set, then components with unblocked work, then those that unblock most items, then oldest); within a component decisions before tasks, blocked last, oldest first.

**release** (5 open)

### D-58: PR 330 (region_by for Voronoi): close it and narrow issue 328?
- Thread: [Release 3.0.0: remaining steps](https://bright-fakl.github.io/carto-flow-dev/threads/release-3-0-0/)
- Recommendation: Yes: close the PR, keep the branch.
- If unanswered: wait
- If yes: PR 330 is closed, the branch kept, and a comment on 328 records the narrower scope.
- If no: The comment says instead: rebase PR 330 (small), or keep it on hold.
- Brief (start; full text on the thread page): Two rows already work without region_by, and dissolving the result gives the regions back. The PR would add to_regions(), a check for group_by, and contiguity repair that counts pieces as connected. The problem that put... Owner, in chat: two rows would work in principle if the algorithm could deal with the pieces that shrink to slivers after the flow morph.

### D-61: PR 451: keep animate_globe as its own function, with the turn as built?
- Thread: [Release 3.0.0: remaining steps](https://bright-fakl.github.io/carto-flow-dev/threads/release-3-0-0/)
- Recommendation: Yes: keep.
- If unanswered: wait
- If yes: Kept as built.
- If no: The comment says what to change.
- Brief (start; full text on the thread page): animate_globe(data, view=...) instead of view= on each animation function. view is one place or (start, end). Without view it is fixed on the middle of the first frame. No easing or holds. Flow and Voronoi share one def...

### T-34: Review and merge PR 447: size_max_value gives a common size scale
- Thread: [Release 3.0.0: remaining steps](https://bright-fakl.github.io/carto-flow-dev/threads/release-3-0-0/) [#447](https://github.com/bright-fakl/carto-flow/pull/447)
- Expected: Review, then press merge.
- Brief (start; full text on the thread page): PR: #447, open. Closes #433. What it does: size_normalization and size_max_value are merged into size_reference ("max", "mean" or a number), the value whose symbol fills a cell; a number now gives a common scale.

### T-37: Review and merge PR 451: animations on a turning globe
- Thread: [Release 3.0.0: remaining steps](https://bright-fakl.github.io/carto-flow-dev/threads/release-3-0-0/) [#451](https://github.com/bright-fakl/carto-flow/pull/451)
- Expected: Review, then press merge.
- Brief (start; full text on the thread page): PR: #451, open. Closes #401. What it does: animate_globe(data, view=...) animates a flow history, a Voronoi history or keyframes on a globe, with a fixed or turning view.

### T-38: Review and merge PR 452: a tiny part no longer stops the compaction
- Thread: [Release 3.0.0: remaining steps](https://bright-fakl.github.io/carto-flow-dev/threads/release-3-0-0/) [#452](https://github.com/bright-fakl/carto-flow/pull/452)
- Expected: Review, then press merge.
- Brief (start; full text on the thread page): PR: #452, open. Closes #443. What it does: tiny rings no longer block the solver; compact_coverage warns when it cannot take a step. Real-data output identical to main.

## Reports that may need closing (2)

- sphere-grid-study: issues #418 closed; close with `python3 scripts/build_visual_checks_index.py --root . --set-status sphere-grid-study led-to`
- sphere-outline-representation: issues #417 closed; close with `python3 scripts/build_visual_checks_index.py --root . --set-status sphere-outline-representation led-to`

## Threads

- [Code audit before 3.0.0](https://bright-fakl.github.io/carto-flow-dev/threads/code-audit/): Open
- [Documentation audit before 3.0.0](https://bright-fakl.github.io/carto-flow-dev/threads/docs-audit/): Open
- [Flow cartogram on the sphere: tiny and collapsed regions](https://bright-fakl.github.io/carto-flow-dev/threads/flow-sphere-defects/): Done
- [Map model: one representation for plane and sphere](https://bright-fakl.github.io/carto-flow-dev/threads/map-model/): Open
- [Rectangles in the centroid and packing layouts](https://bright-fakl.github.io/carto-flow-dev/threads/rectangles/): Done
- [Rectangles: ellipses and the sphere](https://bright-fakl.github.io/carto-flow-dev/threads/rectangles-followups/): Open
- [Release 3.0.0: remaining steps](https://bright-fakl.github.io/carto-flow-dev/threads/release-3-0-0/): Waiting for you; open #452 (ready, CI running), #451 (ready, CI running), #447 (ready, CI no result); waiting: D-58, D-61, T-34, T-37, T-38
- [Tile layout on the sphere](https://bright-fakl.github.io/carto-flow-dev/threads/sphere-tiles/): Open
- [Test audit before 3.0.0](https://bright-fakl.github.io/carto-flow-dev/threads/test-audit/): Open
- [Thread system and workflow](https://bright-fakl.github.io/carto-flow-dev/threads/thread-system/): Done
- [Voronoi cartogram on the sphere](https://bright-fakl.github.io/carto-flow-dev/threads/voronoi-sphere/): Done
