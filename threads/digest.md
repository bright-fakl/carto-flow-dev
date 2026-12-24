# Threads digest

Generated 2026-12-24 from the thread files and GitHub. Source of truth: the thread pages (https://bright-fakl.github.io/carto-flow-dev/threads/) and the working rules.

## How to answer

Reply with ids in any chat or session, several per message: `D-3 yes`, `D-4 no, <comment>`, `T-2 merge`.
Record an answer in the repository with `python3 scripts/answer.py D-3 yes "comment"` (carto-flow-dev), then push.
Working rules: https://github.com/bright-fakl/carto-flow-dev/blob/main/threads/WORKING-RULES.md

## Needs attention (3)

- PR 446 of map-model has no review task. Fix: `python3 scripts/answer.py --add-task pr:446   (or `ignore = true` on the item in threads/map-model/thread.toml)`
- issue #328 has an open PR (#330) but is in no thread. Fix: `python3 scripts/issues.py --track 328 --thread <slug>`
- issue #90 has been in no thread for 78 days. Fix: `python3 scripts/issues.py --track 90 --thread <slug> (or --defer 90, or --close 90 --reason "not planned" --yes)`

## Approved, waiting for action (1)

The reviewer answered these; the action is not done yet. Act on the recorded text below (not on the current thread text), verify it, then record `python3 scripts/answer.py --acted ID "what was done"`. Claim first with `--start ID "who"`; on a failure record `--note ID "why"`. Stale after 4 hours. Never mark done without the fact.

### D-52 (in-progress, yes 2 h ago): When a result is passed to a Voronoi, symbol or tile cartogram, should its coordinates and landmarks carry on?
- Thread: [Map model: one representation for plane and sphere](https://bright-fakl.github.io/carto-flow-dev/threads/map-model/)
- Action to take (recorded when approved): PR 440 is changed to do both; PR 441 is checked for landmarks.
- Missing: in progress, not yet recorded as done
- In progress by: coordinator (subagents)

## Waiting for you (8)

Ordered by component (priority if set, then components with unblocked work, then those that unblock most items, then oldest); within a component decisions before tasks, blocked last, oldest first.

**flow** (5 open)

### D-51: Map model: keep the flat equal-area view for the symbol layout calculations on the sphere?
- Thread: [Map model: one representation for plane and sphere](https://bright-fakl.github.io/carto-flow-dev/threads/map-model/)
- Recommendation: Yes: keep it as a calculation step.
- If unanswered: wait
- If yes: PR 440 stays as it is; step 8 keeps what these layouts need.
- If no: A separate PR moves areas, neighbors, land cover and outline samples to the sphere, with figures.
- Brief (start; full text on the thread page): The plan says step 6 removes conversion to and from the flat plane. PR 440 removed it in the tile pre-morph only. The symbol and tile layouts on the sphere still compute areas, neighbors, tile land cover and outline sam... Wait: the owner wants to see how results change if the view is removed (tidier code counts as a gain). A trial on a separate branch with figures is being made.

### D-53: Compaction on the sphere: how to prevent overlapping landmasses?
- Thread: [Map model: one representation for plane and sphere](https://bright-fakl.github.io/carto-flow-dev/threads/map-model/)
- Recommendation: Option C (obstacles), as a follow-up to PR 442.
- If unanswered: wait
- If yes: 442 can be reviewed as is; option C is built in a follow-up PR.
- If no: The comment says which instead: A (move afterwards), B (compact close landmasses together) or none.
- Brief (start; full text on the thread page): World at strength 0.3 / 0.8. A: moves the smaller landmass afterwards, same run time (35 / 69 s), moves up to 550 km, no spot found for one part. B: compacts landmasses within 100 km together, best areas, 30 s, changes... Wait: a speed-up of option C is being tried.

### T-29: Review and merge PR 440: map model step 6, symbol and tile cartograms
- Thread: [Map model: one representation for plane and sphere](https://bright-fakl.github.io/carto-flow-dev/threads/map-model/) [#440](https://github.com/bright-fakl/carto-flow/pull/440)
- Expected: Review, then press merge.
- Brief (start; full text on the thread page): PR: #440, open (feat/map-model-symbols-tiles into main). Refs #423. What it does: symbol and tile cartograms accept a result of another cartogram; the tile pre-morph on the sphere no longer converts to lon/lat and back (memory 459 MB instead of 691 MB).

### T-30: Review and merge PR 441: map model step 5, Voronoi (after D-52)
- Thread: [Map model: one representation for plane and sphere](https://bright-fakl.github.io/carto-flow-dev/threads/map-model/) [#441](https://github.com/bright-fakl/carto-flow/pull/441)
- Expected: Review, then press merge.
- Brief (start; full text on the thread page): PR: #441, open (feat/map-model-voronoi into main). Refs #423. What it does: Voronoi cartograms accept a cartogram result; the sphere pre-morph reads the state.

### T-31: Review and merge PR 442: map model step 7, compaction
- Thread: [Map model: one representation for plane and sphere](https://bright-fakl.github.io/carto-flow-dev/threads/map-model/) [#442](https://github.com/bright-fakl/carto-flow/pull/442)
- Expected: Review, then press merge.
- Brief (start; full text on the thread page): PR: #442, open (feat/map-model-step7-compaction into main). Issue #424. What it does: compaction takes borders from the map and accepts results. Flat results are bit-identical to main.

**release** (3 open)

### T-32: Review and merge PR 445: map reader across longitude 180
- Thread: [Release 3.0.0: remaining steps](https://bright-fakl.github.io/carto-flow-dev/threads/release-3-0-0/) [#445](https://github.com/bright-fakl/carto-flow/pull/445)
- Expected: Review, then press merge.
- Brief (start; full text on the thread page): PR: #445, open. Closes #444. What it does: projected input read onto the sphere takes added points from each ring's own input coordinates. Internal reader only; no library result changes.

### T-33: Review and merge PR 448: landmarks and outline style in animations
- Thread: [Release 3.0.0: remaining steps](https://bright-fakl.github.io/carto-flow-dev/threads/release-3-0-0/) [#448](https://github.com/bright-fakl/carto-flow/pull/448)
- Expected: Review, then press merge.
- Brief (start; full text on the thread page): PR: #448, open. Closes #431 and #434. What it does: animations draw landmarks (on by default) and coordinates (on request) and follow the style's outline.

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
- [Map model: one representation for plane and sphere](https://bright-fakl.github.io/carto-flow-dev/threads/map-model/): Waiting for you; open #446 (draft, CI running), #442 (ready, CI passing), #441 (ready, CI passing), #440 (ready, CI running); waiting: D-51, T-29, T-30, T-31, D-53
- [Rectangles in the centroid and packing layouts](https://bright-fakl.github.io/carto-flow-dev/threads/rectangles/): Done
- [Rectangles: ellipses and the sphere](https://bright-fakl.github.io/carto-flow-dev/threads/rectangles-followups/): Open
- [Release 3.0.0: remaining steps](https://bright-fakl.github.io/carto-flow-dev/threads/release-3-0-0/): Waiting for you; open #447 (ready, CI passing), #448 (ready, CI running), #445 (ready, CI passing); waiting: T-32, T-33, T-34
- [Tile layout on the sphere](https://bright-fakl.github.io/carto-flow-dev/threads/sphere-tiles/): Open
- [Test audit before 3.0.0](https://bright-fakl.github.io/carto-flow-dev/threads/test-audit/): Open
- [Thread system and workflow](https://bright-fakl.github.io/carto-flow-dev/threads/thread-system/): Done
- [Voronoi cartogram on the sphere](https://bright-fakl.github.io/carto-flow-dev/threads/voronoi-sphere/): Done
