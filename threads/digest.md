# Threads digest

Generated 2026-12-22 from the thread files and GitHub. Source of truth: the thread pages (https://bright-fakl.github.io/carto-flow-dev/threads/) and the working rules.

## How to answer

Reply with ids in any chat or session, several per message: `D-3 yes`, `D-4 no, <comment>`, `T-2 merge`.
Record an answer in the repository with `python3 scripts/answer.py D-3 yes "comment"` (carto-flow-dev), then push.
Working rules: https://github.com/bright-fakl/carto-flow-dev/blob/main/threads/WORKING-RULES.md

## Needs attention (2)

- issue #328 has an open PR (#330) but is in no thread. Fix: `python3 scripts/issues.py --track 328 --thread <slug>`
- issue #90 has been in no thread for 76 days. Fix: `python3 scripts/issues.py --track 90 --thread <slug> (or --defer 90, or --close 90 --reason "not planned" --yes)`

## Waiting for you (3)

Ordered by component (priority if set, then components with unblocked work, then those that unblock most items, then oldest); within a component decisions before tasks, blocked last, oldest first.

**release** (3 open)

### D-8: 235: close the compaction run time issue as accepted for 3.0.0?
- Thread: [Release 3.0.0: remaining steps](https://bright-fakl.github.io/carto-flow-dev/threads/release-3-0-0/) [#235](https://github.com/bright-fakl/carto-flow/issues/235)
- Recommendation: Yes: default runs are faster; only strength 1 is slower.
- If unanswered: Do nothing until the reviewer answers.
- If yes: Close issue 235 with a comment giving the measured times.
- If no: The issue stays open; say whether it is for 3.0.0 or later.
- Brief (start; full text on the thread page): Issue: carto-flow #235, "compact_coverage: run time at strength 1 on large maps is above the previous algorithm". Measured 2026-12-22, seconds, before PR 233 to current main (best of 3, warm):

### T-6: Review and merge PR 393: remove the packing distance gate
- Thread: [Release 3.0.0: remaining steps](https://bright-fakl.github.io/carto-flow-dev/threads/release-3-0-0/) [#393](https://github.com/bright-fakl/carto-flow/pull/393)
- Expected: Review, then press merge.
- Brief (start; full text on the thread page): PR: #393, "feat!: remove the distance gate of the packing topology force", open (fix/packing-remove-gate into main). What it does: removes the gate and PackingAdvancedOptions.topology_gate_distance (breaking; CHANGELOG and migration guide), adds tests/test_packing_topology.py. Closes #358. Carries out D-7.

### T-7: Review and merge PR 394: outline for sparse point input
- Thread: [Release 3.0.0: remaining steps](https://bright-fakl.github.io/carto-flow-dev/threads/release-3-0-0/) [#394](https://github.com/bright-fakl/carto-flow/pull/394)
- Expected: Review, then press merge.
- Brief (start; full text on the thread page): PR: #394, "docs: outline for sparse points over several landmasses", open (docs/point-input-outline into main). What it does: documentation only. New how-to section and the boundary docstrings of create_symbol_cartogram and create_layout. Refs #380, which stays open for the warning.

## Threads

- [Code audit before 3.0.0](https://bright-fakl.github.io/carto-flow-dev/threads/code-audit/): Open
- [Documentation audit before 3.0.0](https://bright-fakl.github.io/carto-flow-dev/threads/docs-audit/): Open
- [Flow cartogram on the sphere: tiny and collapsed regions](https://bright-fakl.github.io/carto-flow-dev/threads/flow-sphere-defects/): Open
- [Rectangles in the centroid and packing layouts](https://bright-fakl.github.io/carto-flow-dev/threads/rectangles/): Done
- [Rectangles: ellipses and the sphere](https://bright-fakl.github.io/carto-flow-dev/threads/rectangles-followups/): Open
- [Release 3.0.0: remaining steps](https://bright-fakl.github.io/carto-flow-dev/threads/release-3-0-0/): Waiting for you; open #393 (ready, CI running), #394 (ready, CI running); waiting: D-8, T-6, T-7
- [Tile layout on the sphere](https://bright-fakl.github.io/carto-flow-dev/threads/sphere-tiles/): Open
- [Test audit before 3.0.0](https://bright-fakl.github.io/carto-flow-dev/threads/test-audit/): Open
- [Thread system and workflow](https://bright-fakl.github.io/carto-flow-dev/threads/thread-system/): Done
- [Voronoi cartogram on the sphere](https://bright-fakl.github.io/carto-flow-dev/threads/voronoi-sphere/): Done
