# Threads digest

Generated 2026-12-26 from the thread files and GitHub. Source of truth: the thread pages (https://bright-fakl.github.io/carto-flow-dev/threads/) and the working rules.

## How to answer

Reply with ids in any chat or session, several per message: `D-3 yes`, `D-4 no, <comment>`, `T-2 merge`.
Record an answer in the repository with `python3 scripts/answer.py D-3 yes "comment"` (carto-flow-dev), then push.
Working rules: https://github.com/bright-fakl/carto-flow-dev/blob/main/threads/WORKING-RULES.md

## Needs attention (2)

- issue #328 has an open PR (#330) but is in no thread. Fix: `python3 scripts/issues.py --track 328 --thread <slug>`
- issue #90 has been in no thread for 79 days. Fix: `python3 scripts/issues.py --track 90 --thread <slug> (or --defer 90, or --close 90 --reason "not planned" --yes)`

## Approved, waiting for action (1)

The reviewer answered these; the action is not done yet. Act on the recorded text below (not on the current thread text), verify it, then record `python3 scripts/answer.py --acted ID "what was done"`. Claim first with `--start ID "who"`; on a failure record `--note ID "why"`. Stale after 4 hours. Never mark done without the fact.

### D-69 (in-progress, yes 3 h ago): Should issue 475 (connected borders can cross in the compaction) be fixed in 3.0.0?
- Thread: [Map model: one representation for plane and sphere](https://bright-fakl.github.io/carto-flow-dev/threads/map-model/)
- Action to take (recorded when approved): Add issue 475 to 3.0.0 in the master plan and fix it: make the descent cope with borders that almost touch, then add the check.
- Missing: in progress, not yet recorded as done
- In progress by: agent

## Waiting for you (9)

Ordered by component (priority if set, then components with unblocked work, then those that unblock most items, then oldest); within a component decisions before tasks, blocked last, oldest first.

**flow** (5 open)

### D-71: Accept PR 477, which closes rounding gaps when cells are read, not where they are made?
- Thread: [Map model: one representation for plane and sphere](https://bright-fakl.github.io/carto-flow-dev/threads/map-model/)
- Recommendation: not recorded
- If unanswered: not recorded
- If yes: PR 477 goes ahead; add a note to the code audit (issue 389) that the cells of a result do not form an exact coverage.
- If no: Hold PR 477; an agent makes neighboring cells share their border points where they are computed.
- Brief (start; full text on the thread page): PR 477 takes the union of the regions at 1e-9 degrees, the precision already used for the pieces of a cell. It covers any rounding gap, but a result's cells still do not share exact points and still warn about edges that do not match.

### D-74: File the failure of a second Voronoi cartogram from the cell table of a premorphed world run?
- Thread: [Map model: one representation for plane and sphere](https://bright-fakl.github.io/carto-flow-dev/threads/map-model/)
- Recommendation: not recorded
- If unanswered: not recorded
- If yes: Reproduce it and file an issue for 3.0.0.
- If no: It stays a stated limit of PR 477.
- Brief (start; full text on the thread page): The cell table of a world cartogram computed with premorph=True raises ValueError (invalid geometry) when used as input: a cell is valid in longitude and latitude and invalid once the input check projects it. Found while testing

### T-55: Review and merge PR 476: tiny island regions reach their areas (474)
- Thread: [Map model: one representation for plane and sphere](https://bright-fakl.github.io/carto-flow-dev/threads/map-model/) [#476](https://github.com/bright-fakl/carto-flow/pull/476)
- Expected: Review, then press merge.
- Brief (start; full text on the thread page): PR: #476, open. Report page slug: sphere-voronoi-island-borders. What to check: other sphere results change: single small cells by up to 26 %; the US equal-weights run ends at 0.10 % mean error instead of 0.004 %.

### T-56: Review and merge PR 477: second Voronoi of a cell table (469)
- Thread: [Map model: one representation for plane and sphere](https://bright-fakl.github.io/carto-flow-dev/threads/map-model/) [#477](https://github.com/bright-fakl/carto-flow/pull/477)
- Expected: Review, then press merge.
- Brief (start; full text on the thread page): PR: #477, open. Report page slug: sphere-voronoi-cell-table. What to check: with premorph, single cells differ by up to 0.9 %; the cell table still warns about edges that do not match.

### T-59: Review and merge PR 480: compaction borders no longer cross or stall (475)
- Thread: [Map model: one representation for plane and sphere](https://bright-fakl.github.io/carto-flow-dev/threads/map-model/) [#480](https://github.com/bright-fakl/carto-flow/pull/480)
- Expected: Review, then press merge.
- Brief (start; full text on the thread page): PR: TODO (number, title, branch, draft or ready) (TODO: branch and base) What it does: TODO (from the PR body)

**release** (2 open)

### D-72: Change the default strength of ElasticBoundary from 0.3 to 1.0 (PR 479)?
- Thread: [Release 3.0.0: remaining steps](https://bright-fakl.github.io/carto-flow-dev/threads/release-3-0-0/)
- Recommendation: not recorded
- If unanswered: not recorded
- If yes: Keep 1.0 as the default strength in PR 479.
- If no: Change PR 479 to the default strength you give (0.3 if none) and update its report.
- Brief (start; full text on the thread page): Under option B, strength p removes 0.85 p of the area mismatch. Share of the US map that changes sides, unweighted / weighted: main at 0.3: 28 / 33 %; new at 0.3: 12 / 12 %; new at 1.0: 33 / 31 %. So 1.0 is close to today's default.

### T-58: Review and merge PR 479: elastic boundary, strength as share of mismatch removed (438)
- Thread: [Release 3.0.0: remaining steps](https://bright-fakl.github.io/carto-flow-dev/threads/release-3-0-0/) [#479](https://github.com/bright-fakl/carto-flow/pull/479)
- Expected: Review, then press merge.
- Brief (start; full text on the thread page): PR: #479, open. Report page slug: voronoi-elastic-share. What to check: the default strength changes from 0.3 to 1.0 (D-72); rounded bumps where the outline moves far.

**symbol-tiles** (2 open)

### D-73: File the two tilegram follow-ups of PR 478 (memory failure for tiny spread regions, plot_displacement without outlines)?
- Thread: [Tile layout on the sphere](https://bright-fakl.github.io/carto-flow-dev/threads/sphere-tiles/)
- Recommendation: not recorded
- If unanswered: not recorded
- If yes: Reproduce both with a memory limit and file them as issues for 3.0.0.
- If no: Note both as limits; no issues.
- Brief (start; full text on the thread page): From the report of PR 478, not reproduced yet. 0.3 degree regions spread over the earth fall back to the flat layout, which tries to allocate 57 GiB and fails. plot_displacement raises for a tilegram without reference outlines.

### T-57: Review and merge PR 478: tilegram export on the sphere (311)
- Thread: [Tile layout on the sphere](https://bright-fakl.github.io/carto-flow-dev/threads/sphere-tiles/) [#478](https://github.com/bright-fakl/carto-flow/pull/478)
- Expected: Review, then press merge.
- Brief (start; full text on the thread page): PR: #478, open. Report page slug: sphere-tilegram-pr. What to check: default results change (TileLayout with projection="auto" computes whole-earth data on the sphere);

## Reports that may need closing (2)

- sphere-grid-study: issues #418 closed; close with `python3 scripts/build_visual_checks_index.py --root . --set-status sphere-grid-study led-to`
- sphere-outline-representation: issues #417 closed; close with `python3 scripts/build_visual_checks_index.py --root . --set-status sphere-outline-representation led-to`

## Threads

- [Code audit before 3.0.0](https://bright-fakl.github.io/carto-flow-dev/threads/code-audit/): Open
- [Documentation audit before 3.0.0](https://bright-fakl.github.io/carto-flow-dev/threads/docs-audit/): Open
- [Flow cartogram on the sphere: tiny and collapsed regions](https://bright-fakl.github.io/carto-flow-dev/threads/flow-sphere-defects/): Done
- [Map model: one representation for plane and sphere](https://bright-fakl.github.io/carto-flow-dev/threads/map-model/): Waiting for you; open #480 (ready, CI passing), #477 (ready, CI passing), #476 (ready, CI passing); waiting: D-71, D-74, T-55, T-56, T-59
- [Rectangles in the centroid and packing layouts](https://bright-fakl.github.io/carto-flow-dev/threads/rectangles/): Done
- [Rectangles: ellipses and the sphere](https://bright-fakl.github.io/carto-flow-dev/threads/rectangles-followups/): Open
- [Release 3.0.0: remaining steps](https://bright-fakl.github.io/carto-flow-dev/threads/release-3-0-0/): Waiting for you; open #479 (ready, CI passing); waiting: D-72, T-58
- [Tile layout on the sphere](https://bright-fakl.github.io/carto-flow-dev/threads/sphere-tiles/): Waiting for you; open #478 (ready, CI passing); waiting: D-73, T-57
- [Test audit before 3.0.0](https://bright-fakl.github.io/carto-flow-dev/threads/test-audit/): Open
- [Thread system and workflow](https://bright-fakl.github.io/carto-flow-dev/threads/thread-system/): Done
- [Voronoi cartogram on the sphere](https://bright-fakl.github.io/carto-flow-dev/threads/voronoi-sphere/): Done
