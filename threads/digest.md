# Threads digest

Generated 2026-12-22 from the thread files and GitHub. Source of truth: the thread pages (https://bright-fakl.github.io/carto-flow-dev/threads/) and the working rules.

## How to answer

Reply with ids in any chat or session, several per message: `D-3 yes`, `D-4 no, <comment>`, `T-2 merge`.
Record an answer in the repository with `python3 scripts/answer.py D-3 yes "comment"` (carto-flow-dev), then push.
Working rules: https://github.com/bright-fakl/carto-flow-dev/blob/main/threads/WORKING-RULES.md

## Approved, waiting for action (3)

The reviewer answered these; the action is not done yet. Act on the recorded text below (not on the current thread text), verify it, then record `python3 scripts/answer.py --acted ID "what was done"`. Claim first with `--start ID "who"`; on a failure record `--note ID "why"`. Stale after 4 hours. Never mark done without the fact.

### D-1 (in-progress, yes under 1 h ago): 385: build PR 2 (numba kernel with the numba driver) and skip PR 1 (cleanups in _cells)?
- Thread: [Voronoi cartogram on the sphere](https://bright-fakl.github.io/carto-flow-dev/threads/voronoi-sphere/)
- Action to take (recorded when approved): Build PR 2 (numba kernel with the numba driver) for issue 385; PR 1 is skipped.
- Missing: in progress, not yet recorded as done
- In progress by: coordinator session; kernel PR agent started

### D-2 (in-progress, yes under 1 h ago): 385: report the kernel's exact area as the area error, and build the delivered cells at 0.1 degrees?
- Thread: [Voronoi cartogram on the sphere](https://bright-fakl.github.io/carto-flow-dev/threads/voronoi-sphere/)
- Action to take (recorded when approved): The kernel's exact area is reported as the area error and the cells are built at 0.1 degrees.
- Missing: in progress, not yet recorded as done
- In progress by: coordinator session; part of the kernel PR agent's scope
- Note: covered by the kernel PR agent (issue 385 PR 2), running; done when the PR report shows the exact area error and 0.1 degree cells

### D-3 (approved, yes under 1 h ago): 385: prune the owner search of the relaxation (_owners) in a third PR after PR 2?
- Thread: [Voronoi cartogram on the sphere](https://bright-fakl.github.io/carto-flow-dev/threads/voronoi-sphere/)
- Action to take (recorded when approved): A third PR prunes the owner search after PR 2.
- Missing: no action recorded
- Note: waits for PR 2 of issue 385 (kernel, in progress) to be merged; the third PR (owner search pruning) starts after that

## Waiting for you (4)

Ordered by component (priority if set, then components with unblocked work, then those that unblock most items, then oldest); within a component decisions before tasks, blocked last, oldest first.

**symbol-tiles** (2 open)

### T-2: Review PR 384 (components, coast term, orientation) and merge it.
- Thread: [Tile layout on the sphere](https://bright-fakl.github.io/carto-flow-dev/threads/sphere-tiles/) [#384](https://github.com/bright-fakl/carto-flow/pull/384)
- Unblocks: T-3 (Review PR 386 (pre_morph) and merge it after PR 384.)
- Expected: Review, then say 'T-2 merge'.
- Brief (start; full text on the thread page): PR: carto-flow #384, "feat: components, the coast term and a documented orientation for the tile layout on the sphere", draft, branch feat/sphere-tiles-pr4 into main; part of issue 311 (sphere mode for the tile layouts)... What it does (PR body): components="connected" and "spaced" on the sphere through the planar allocation (allocate_tiles with a rank callback and a sphere flag); a coast term for the annealing (_SphereProblem._coasts, La...

### T-3: Review PR 386 (pre_morph) and merge it after PR 384.
- Thread: [Tile layout on the sphere](https://bright-fakl.github.io/carto-flow-dev/threads/sphere-tiles/) [#386](https://github.com/bright-fakl/carto-flow/pull/386)
- Expected: Review; once T-2 is done, say 'T-3 merge'.
- After: T-2
- Brief (start; full text on the thread page): PR: carto-flow #386, "feat: pre_morph for the tile layout on the sphere", draft, branch feat/sphere-tiles-premorph into main; part of issue 311. Follows PR 384 (task T-2, which must be merged first: decision D-6). Repor... What it does (PR body): morph_pieces (layouts/tiles/_on_sphere.py and tiles/_premorph.py) runs create_flow_cartogram(..., projection="sphere") with the tile counts as values and gives the layout its targets, outlines an...

**voronoi** (2 open)

### D-4: 385: must PR 2 leave the Falkland-cell stall no worse than the current code on the test ladder?
- Thread: [Voronoi cartogram on the sphere](https://bright-fakl.github.io/carto-flow-dev/threads/voronoi-sphere/) [#385](https://github.com/bright-fakl/carto-flow/issues/385)
- Recommendation: Yes: 1.41 % against 0.08 % now is the case to beat.
- If unanswered: Do nothing until the reviewer answers.
- If yes: PR 2 must leave the Falkland-cell stall no worse than the current code on the test ladder.
- If no: PR 2 may leave the stall as it is.
- Brief (start; full text on the thread page): Issue: carto-flow #385, numba spherical polygon area kernel for the sphere Voronoi solve (open). Related: #376 and PR 382 (branch fix/voronoi-sphere-tiny-regions, open; its merge is task T-1). Until PR 382 is merged, ne... Evidence: study page https://bright-fakl.github.io/carto-flow-dev/sphere-area-kernel-study/ (summary.md; the follow-up sections A to E supersede the earlier sections 4, 5 and 7) and the report of PR 382 https://bright-f...

### D-5 (recommended, not yet decided): Leave prescale_components as it is in PR 375 (not removed, not deprecated) and keep the tighter internal tolerance.
- Thread: [Voronoi cartogram on the sphere](https://bright-fakl.github.io/carto-flow-dev/threads/voronoi-sphere/)

## Threads

- [Code audit before 3.0.0](https://bright-fakl.github.io/carto-flow-dev/threads/code-audit/): Open
- [Documentation audit before 3.0.0](https://bright-fakl.github.io/carto-flow-dev/threads/docs-audit/): Open
- [Flow cartogram on the sphere: tiny and collapsed regions](https://bright-fakl.github.io/carto-flow-dev/threads/flow-sphere-defects/): Open
- [Rectangles in the centroid and packing layouts](https://bright-fakl.github.io/carto-flow-dev/threads/rectangles/): Done
- [Rectangles: ellipses and the sphere](https://bright-fakl.github.io/carto-flow-dev/threads/rectangles-followups/): Open
- [Release 3.0.0: remaining steps](https://bright-fakl.github.io/carto-flow-dev/threads/release-3-0-0/): Open
- [Tile layout on the sphere](https://bright-fakl.github.io/carto-flow-dev/threads/sphere-tiles/): Waiting for you; open #384 (draft, CI passing), #386 (draft, CI passing); waiting: T-2, T-3
- [Test audit before 3.0.0](https://bright-fakl.github.io/carto-flow-dev/threads/test-audit/): Open
- [Thread system and workflow](https://bright-fakl.github.io/carto-flow-dev/threads/thread-system/): Done
- [Voronoi cartogram on the sphere](https://bright-fakl.github.io/carto-flow-dev/threads/voronoi-sphere/): Waiting for you; waiting: D-4
