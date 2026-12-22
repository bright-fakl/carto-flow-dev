# Threads digest

Generated 2026-12-22 from the thread files and GitHub. Source of truth: the thread pages (https://bright-fakl.github.io/carto-flow-dev/threads/) and the working rules.

## How to answer

Reply with ids in any chat or session, several per message: `D-3 yes`, `D-4 no, <comment>`, `T-2 merge`.
Record an answer in the repository with `python3 scripts/answer.py D-3 yes "comment"` (carto-flow-dev), then push.
Working rules: https://github.com/bright-fakl/carto-flow-dev/blob/main/threads/WORKING-RULES.md

## Waiting for you (8)

Ordered by component (priority if set, then components with unblocked work, then those that unblock most items, then oldest); within a component decisions before tasks, blocked last, oldest first.

**voronoi** (6 open)

### D-1: 385: build PR 2 (numba kernel with the numba driver) and skip PR 1 (cleanups in _cells)?
- Thread: [Voronoi cartogram on the sphere](https://bright-fakl.github.io/carto-flow-dev/threads/voronoi-sphere/) [#385](https://github.com/bright-fakl/carto-flow/issues/385)
- Can be answered now; work starts after: T-1
- Recommendation: Yes. PR 2 takes the 177 countries from 35 s to about 12 s; PR 1 is worth about 3 %.
- If unanswered: Do nothing until the reviewer answers.
- If yes: Build PR 2 (numba kernel with the numba driver) for issue 385; PR 1 is skipped.
- If no: Build PR 1 (cleanups in _cells); whether PR 2 follows or is delayed is given in the reviewer's comment.
- Brief (start; full text on the thread page): Issue: carto-flow #385, numba spherical polygon area kernel for the sphere Voronoi solve (open). Related: #376 and PR 382 (branch fix/voronoi-sphere-tiny-regions, open; its merge is task T-1). Until PR 382 is merged, ne... Evidence: study page https://bright-fakl.github.io/carto-flow-dev/sphere-area-kernel-study/ (summary.md; the follow-up sections A to E supersede the earlier sections 4, 5 and 7) and the report of PR 382 https://bright-f...

### D-2: 385: report the kernel's exact area as the area error, and build the delivered cells at 0.1 degrees?
- Thread: [Voronoi cartogram on the sphere](https://bright-fakl.github.io/carto-flow-dev/threads/voronoi-sphere/) [#385](https://github.com/bright-fakl/carto-flow/issues/385)
- Can be answered now; work starts after: T-1
- Recommendation: Yes. The kernel is exact; 0.1 degrees costs no extra time.
- If unanswered: Do nothing until the reviewer answers.
- If yes: The kernel's exact area is reported as the area error and the cells are built at 0.1 degrees.
- If no: Keep shapely's measure of the delivered polygons (study option: a polish pass, which takes back about a third of the gain) and the cells at 0.5 degrees.
- Brief (start; full text on the thread page): Issue: carto-flow #385, numba spherical polygon area kernel for the sphere Voronoi solve (open). Related: #376 and PR 382 (branch fix/voronoi-sphere-tiny-regions, open; its merge is task T-1). Until PR 382 is merged, ne... Evidence: study page https://bright-fakl.github.io/carto-flow-dev/sphere-area-kernel-study/ (summary.md; the follow-up sections A to E supersede the earlier sections 4, 5 and 7) and the report of PR 382 https://bright-f...

### D-3: 385: prune the owner search of the relaxation (_owners) in a third PR after PR 2?
- Thread: [Voronoi cartogram on the sphere](https://bright-fakl.github.io/carto-flow-dev/threads/voronoi-sphere/) [#385](https://github.com/bright-fakl/carto-flow/issues/385)
- Can be answered now; work starts after: T-1
- Recommendation: Yes, after PR 2: about 50 lines, 3 to 10 times on a 30 to 50 % step.
- If unanswered: Do nothing until the reviewer answers.
- If yes: A third PR prunes the owner search after PR 2.
- If no: No third PR; _owners stays as it is.
- Brief (start; full text on the thread page): Issue: carto-flow #385, numba spherical polygon area kernel for the sphere Voronoi solve (open). Related: #376 and PR 382 (branch fix/voronoi-sphere-tiny-regions, open; its merge is task T-1). Until PR 382 is merged, ne... Evidence: study page https://bright-fakl.github.io/carto-flow-dev/sphere-area-kernel-study/ (summary.md; the follow-up sections A to E supersede the earlier sections 4, 5 and 7) and the report of PR 382 https://bright-f...

### D-4: 385: must PR 2 leave the Falkland-cell stall no worse than the current code on the test ladder?
- Thread: [Voronoi cartogram on the sphere](https://bright-fakl.github.io/carto-flow-dev/threads/voronoi-sphere/) [#385](https://github.com/bright-fakl/carto-flow/issues/385)
- Can be answered now; work starts after: T-1
- Recommendation: Yes: 1.41 % against 0.08 % now is the case to beat.
- If unanswered: Do nothing until the reviewer answers.
- If yes: PR 2 must leave the Falkland-cell stall no worse than the current code on the test ladder.
- If no: PR 2 may leave the stall as it is.
- Brief (start; full text on the thread page): Issue: carto-flow #385, numba spherical polygon area kernel for the sphere Voronoi solve (open). Related: #376 and PR 382 (branch fix/voronoi-sphere-tiny-regions, open; its merge is task T-1). Until PR 382 is merged, ne... Evidence: study page https://bright-fakl.github.io/carto-flow-dev/sphere-area-kernel-study/ (summary.md; the follow-up sections A to E supersede the earlier sections 4, 5 and 7) and the report of PR 382 https://bright-f...

### D-5 (recommended, not yet decided): Leave prescale_components as it is in PR 375 (not removed, not deprecated) and keep the tighter internal tolerance.
- Thread: [Voronoi cartogram on the sphere](https://bright-fakl.github.io/carto-flow-dev/threads/voronoi-sphere/)

### T-1: Review PR 382 (dual solve on the sphere, #376) and merge it.
- Thread: [Voronoi cartogram on the sphere](https://bright-fakl.github.io/carto-flow-dev/threads/voronoi-sphere/) [#382](https://github.com/bright-fakl/carto-flow/pull/382)
- Unblocks: D-1 (385: build PR 2 (numba kernel with the numba driver) and sk...), D-2 (385: report the kernel's exact area as the area error, and...), D-3 (385: prune the owner search of the relaxation (_owners) in...), D-4 (385: must PR 2 leave the Falkland-cell stall no worse than...)
- Expected: Review, then say 'T-1 merge'.
- Brief (start; full text on the thread page): PR: carto-flow #382, "fix: Voronoi cells of tiny regions on the sphere reach their areas (#376)", branch fix/voronoi-sphere-tiny-regions into main; it says "Fixes #376". Report: https://bright-fakl.github.io/carto-flow-... What it does (PR body): solves the sphere cell areas as an ascent on the concave dual (Levenberg-Marquardt steps, one-cell fits for cells off their target, offsets bounded by 8) and shares the ascent code and acceptance...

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
- [Voronoi cartogram on the sphere](https://bright-fakl.github.io/carto-flow-dev/threads/voronoi-sphere/): Waiting for you; open #382 (ready, CI passing); waiting: D-1, D-2, D-3, D-4, T-1
