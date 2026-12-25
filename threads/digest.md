# Threads digest

Generated 2026-12-25 from the thread files and GitHub. Source of truth: the thread pages (https://bright-fakl.github.io/carto-flow-dev/threads/) and the working rules.

## How to answer

Reply with ids in any chat or session, several per message: `D-3 yes`, `D-4 no, <comment>`, `T-2 merge`.
Record an answer in the repository with `python3 scripts/answer.py D-3 yes "comment"` (carto-flow-dev), then push.
Working rules: https://github.com/bright-fakl/carto-flow-dev/blob/main/threads/WORKING-RULES.md

## Needs attention (3)

- PR 467 of map-model has no review task. Fix: `python3 scripts/answer.py --add-task pr:467   (or `ignore = true` on the item in threads/map-model/thread.toml)`
- issue #328 has an open PR (#330) but is in no thread. Fix: `python3 scripts/issues.py --track 328 --thread <slug>`
- issue #90 has been in no thread for 79 days. Fix: `python3 scripts/issues.py --track 90 --thread <slug> (or --defer 90, or --close 90 --reason "not planned" --yes)`

## Waiting for you (6)

Ordered by component (priority if set, then components with unblocked work, then those that unblock most items, then oldest); within a component decisions before tasks, blocked last, oldest first.

**flow** (5 open)

### D-67: Accept PR 471 with crossings between connected borders left for a separate issue?
- Thread: [Map model: one representation for plane and sphere](https://bright-fakl.github.io/carto-flow-dev/threads/map-model/)
- Recommendation: not recorded
- If unanswered: not recorded
- If yes: Open an issue for crossings between connected borders; PR 471 goes ahead as it is.
- If no: Make the descent cope with borders that almost touch, then add the crossing check, before PR 471 is merged.
- Brief (start; full text on the thread page): Report: https://bright-fakl.github.io/carto-flow-dev/compaction-crossing-prevention/ PR 471 stops the compaction jumping over islands. Borders that are connected can still cross when divided again after

### T-48: Review and merge PR 464: coast share measured on the joined borders
- Thread: [Map model: one representation for plane and sphere](https://bright-fakl.github.io/carto-flow-dev/threads/map-model/) [#464](https://github.com/bright-fakl/carto-flow/pull/464)
- Expected: Merge after PR 470.
- Brief (start; full text on the thread page): Merge after #470; its base is that PR's branch. PR: #464, open.

### T-50: Review and merge PR 466: a Voronoi result on the globe keeps a map of its cells
- Thread: [Map model: one representation for plane and sphere](https://bright-fakl.github.io/carto-flow-dev/threads/map-model/) [#466](https://github.com/bright-fakl/carto-flow/pull/466)
- Expected: Merge after PR 470.
- Brief (start; full text on the thread page): Merge after #470; its base is that PR's branch. The world case of D-64 is fixed. #469 is not resolved. PR: #466, open.

### T-52: Review and merge PR 470: one border joining step (replaces 463)
- Thread: [Map model: one representation for plane and sphere](https://bright-fakl.github.io/carto-flow-dev/threads/map-model/) [#470](https://github.com/bright-fakl/carto-flow/pull/470)
- Expected: Review, then press merge.
- Brief (start; full text on the thread page): PR: #470, open. What it does: points grouped by distance, inserted once per open edge, spurs removed; replaces the grid-cell merging, the separate insertion and the sphere's own joining.

### T-53: Review and merge PR 471: compaction no longer covers islands (replaces 467)
- Thread: [Map model: one representation for plane and sphere](https://bright-fakl.github.io/carto-flow-dev/threads/map-model/) [#471](https://github.com/bright-fakl/carto-flow/pull/471)
- Expected: Review, then press merge.
- Brief (start; full text on the thread page): PR: #471, open. What it does: every replacement of a border must leave unconnected outlines on the side they were on.

**release** (1 open)

### D-66: Use option B, so that an elastic boundary without weights deforms toward equal-area regions?
- Thread: [Release 3.0.0: remaining steps](https://bright-fakl.github.io/carto-flow-dev/threads/release-3-0-0/)
- Recommendation: not recorded
- If unanswered: not recorded
- If yes: Build option B (strength is the share of the density mismatch removed) and open the PR.
- If no: Keep the committed fix for unweighted runs, use option A2 for weighted runs, fix the slow weighted runs, and open the PR.
- Brief (start; full text on the thread page): Report: https://bright-fakl.github.io/carto-flow-dev/voronoi-elastic-strength/ B makes strength linear: the removed share of the density mismatch follows it, up to a noise floor of 88-98 %.

## Reports that may need closing (2)

- sphere-grid-study: issues #418 closed; close with `python3 scripts/build_visual_checks_index.py --root . --set-status sphere-grid-study led-to`
- sphere-outline-representation: issues #417 closed; close with `python3 scripts/build_visual_checks_index.py --root . --set-status sphere-outline-representation led-to`

## Threads

- [Code audit before 3.0.0](https://bright-fakl.github.io/carto-flow-dev/threads/code-audit/): Open
- [Documentation audit before 3.0.0](https://bright-fakl.github.io/carto-flow-dev/threads/docs-audit/): Open
- [Flow cartogram on the sphere: tiny and collapsed regions](https://bright-fakl.github.io/carto-flow-dev/threads/flow-sphere-defects/): Done
- [Map model: one representation for plane and sphere](https://bright-fakl.github.io/carto-flow-dev/threads/map-model/): Waiting for you; open #471 (ready, CI passing), #470 (ready, CI passing), #467 (ready, CI passing), #466 (ready, CI passing), #464 (ready, CI passing); waiting: D-67, T-48, T-50, T-52, T-53
- [Rectangles in the centroid and packing layouts](https://bright-fakl.github.io/carto-flow-dev/threads/rectangles/): Done
- [Rectangles: ellipses and the sphere](https://bright-fakl.github.io/carto-flow-dev/threads/rectangles-followups/): Open
- [Release 3.0.0: remaining steps](https://bright-fakl.github.io/carto-flow-dev/threads/release-3-0-0/): Waiting for you; waiting: D-66
- [Tile layout on the sphere](https://bright-fakl.github.io/carto-flow-dev/threads/sphere-tiles/): Open
- [Test audit before 3.0.0](https://bright-fakl.github.io/carto-flow-dev/threads/test-audit/): Open
- [Thread system and workflow](https://bright-fakl.github.io/carto-flow-dev/threads/thread-system/): Done
- [Voronoi cartogram on the sphere](https://bright-fakl.github.io/carto-flow-dev/threads/voronoi-sphere/): Done
