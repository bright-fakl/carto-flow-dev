---
title: "repair_contiguity: path pruning and satellite fix on Voronoi inputs"
description: The two repair_contiguity changes of the archived PR 205 (path pruning, satellite fix) measured on Voronoi cartograms, replayed pipeline calls and synthetic labelings. In the Voronoi pipeline repair is already fast on main (0.02 to 0.8 s) and the patch changes results in a few cases both ways; it pays off on hex-like graphs with many satellites.
kind: exploration
topic: voronoi
project: carto-flow
status: no-action
outcome: The patch is not ported. In the Voronoi pipeline repair already takes 0.02 to 0.8 s and the patch changes results in a few runs both ways; carto-flow#191 and #205 were closed as not planned (2026-12-08) and the patch stays as the tag archive/repair-contiguity-search. repair_contiguity stays exported from geo_utils.
related: remove-grid-mosaic-proposal, repair-contiguity-search-pr
date: 2026-12-08 00:10
before: main at 858c92a
after: scratch patch on main (prune_satellite.patch, 27 lines in geo_utils/contiguity.py)
inputs: US states, US congressional districts (432), Illinois, Massachusetts counties, Europe, Africa, Asia, South America, North America; groupings by Census Division, by state, and k-means groups (seeds 0 to 3); square, hex and Delaunay synthetic graphs. Single runs.
closed: 2026-12-08 00:24
---

## Question

Should the Voronoi-relevant part of the archived PR 205 be ported to `main` as a small PR: (a) path pruning in the chain search, (b) the satellite fix (forbid all other satellites, not only the third and later)? `retries`, the guard on other split groups and the mosaic edits are left out.

## Patch

`prune_satellite.patch` (27 lines in `geo_utils/contiguity.py` only). (a) replaces the reachability pre-check in `_enumerate_paths` by a backward breadth-first distance pruning; (b) forbids `comps[1:]` minus the current satellite instead of `comps[2:]`. The existing `tests/test_geo_utils_contiguity_precheck.py` tests the pre-check that (a) removes and would have to be replaced (14 failures on the patch). 17 of 17 search tests of the archived PR, adapted to the in-place function, pass on the patch; one of them fails on `main` (defect b). The Voronoi test files pass on the patch (147 passed).

## Where Voronoi uses it

Only through `_compose_topology_permutation` stage 1 (`VoronoiOptions(fix_topology=...)` online, `result.repair_topology(group_by)`) and `analyze_topology`; no `adjacency` argument, `max_candidate_paths` 20. `fix_topology` defaults to None, so repair is off by default. `us_counties` with its state grouping crashes on both versions before repair is reached (`GEOSException`), unrelated to the patch.

## Result

**Voronoi runs, main against patch** (99 pairs; full table in `data/voronoi_table.md`):

| subset | pairs | cells identical | patch leaves fewer satellites | patch leaves more |
|---|---|---|---|---|
| all | 99 | 65 | 8 | 0 |
| without pre-morph | 71 | 60 | 8 | 0 |
| pre-morph | 28 | 0 | 0 | 0 |

Pre-morph runs are never identical (flow-morph run-to-run noise); satellite counts are equal in every pair.

| input | grouping | satellites before | left main / patch | repair s main / patch |
|---|---|---|---|---|
| US states | post-hoc, Census Division | 5 | 0 / 0 | 0.75 / 0.15 |
| US states | post-hoc, 12 groups, seed 0 | 6 | 1 / 0 | 0.62 / 0.14 |
| US districts | post-hoc, by state | 22 | 1 / 1 | 0.17 / 0.16 |
| US districts | online, by state or 30 groups | - | 0 / 0 | 0.55 to 0.62 / 0.53 to 0.57 |
| Europe | post-hoc, 6 groups | 9 to 14 | 5 / 3, 5 / 5, 6 / 3 | about 0.04 / 0.04 |
| North America | post-hoc, 3 groups | 4 | 2 / 1 | 0.02 / 0.03 |

Repair succeeds in the same runs on both versions except US states with 12 groups (seed 0), which only the patch repairs. The continents in lon/lat have remote islands that are always satellites; those rows do not discriminate.

**Replay of 89 captured pipeline calls** (same input to both versions): 53 have satellites. Identical result 37, patch leaves fewer 13, patch leaves more 2, equal count but a different result 1. Satellites left in those 53 calls: 114 on main, 95 with the patch. Largest time per call 0.052 s on main, 0.013 s with the patch; total over all calls 0.21 s against 0.13 s. The two calls where the patch leaves more are Europe online with remote islands. Where main reaches 0 satellites, two results differ because a different chain is chosen first (both end at 0), so identical output on main-succeeds inputs is not guaranteed.

**Synthetic labelings** (random compact groups with swapped labels):

| graph | instances | main repaired | patch repaired | patch fixes | patch worse | time main / patch (s) |
|---|---|---|---|---|---|---|
| square 10x10 | 72 | 30 | 33 | 5 | 6 | 2.4 / 0.4 |
| square 20x25 | 72 | 0 | 0 | 0 | 0 | 12.3 / 9.6 |
| hex 10x10 | 86 | 64 | 65 | 7 | 8 | 46 / 0.35 |
| hex 15x20 | 18 | 2 | 2 | 0 | 0 | 69 / 0.23 |
| Delaunay 150 | 36 | 19 | 25 | 7 | 1 | 18.6 / 0.25 |
| Delaunay 300 | 12 | 7 | 8 | 4 | 3 | 57 / 0.44 |

On hex and Delaunay graphs (mean degree about 6, like Voronoi cells) main needs 3 to 10 s for single calls and sometimes times out; the patch needs at most 0.08 s per call. On large square lattices the patch can be up to 8 times slower on a few instances neither version repairs. "Worse" means more satellite components or extra pieces after repair, which happens when the patch picks another chain.

![US states, 12 groups, seed 0, post-hoc repair: main (left) leaves one satellite cell outlined in red; the patch (right) leaves none](fig_us_states_before_after.png)

figure: US states in 12 k-means groups, post-hoc repair. Main leaves one satellite; the patch leaves none and several groups change shape.

## What this shows

- In the Voronoi pipeline repair already takes 0.02 to 0.8 s on main, small against the 0.3 to 18 s of the Lloyd iterations. The patch gains no useful time there.
- The patch repairs one more case in the Voronoi matrix and none fewer; in the replay it leaves one extra satellite in 2 of 53 calls, both from remote islands.
- The speed benefit appears on hex-like graphs with many satellites, which no measured Voronoi run reached.
- The patch is small, but it changes the chain order, so results are not identical where main already succeeds.

Recommendation of the measurement: do not port as a Voronoi improvement. If the shared utility should not stall on hex-like inputs with many satellites, port (a) and (b) alone and replace the pre-check test.

## Decision

Decided 2026-12-08: do not port. carto-flow#191 (the mosaic case on hexagon lattices) and #205 are closed as not planned; the patch is kept as the tag `archive/repair-contiguity-search`. `repair_contiguity` stays a public function of `geo_utils`; the Voronoi pipeline still uses it.

## Limits

Measurement scripts and data are in `data/`. The isolated synthetic runs were stopped early on the largest hex and Delaunay sizes because main was too slow. Four jobs ran in parallel, so total run times are noisy; per-call repair times and replay times are reliable.
