---
title: "One neighbor test for the symbol pipeline and tiles"
description: find_adjacent_pairs is built on find_bordering_pairs, and the symbol pipeline uses the tiles neighbor test. Pair sets are unchanged for the Voronoi, contiguity and prescale callers at default settings; the pipeline loses corner-touch neighbors.
kind: pr
pr: 227
url: https://github.com/bright-fakl/carto-flow/pull/227
topic: symbol
project: carto-flow
branch: feat/one-neighbor-test
base: main
date: 2026-12-07 15:12
before: main at 8eedddc
after: feat/one-neighbor-test
inputs: US states, Europe, Africa, Asia, South America, North America, Illinois districts; US congressional districts (432) and counties (3108); Voronoi cartograms of states, Illinois districts, Europe, Massachusetts counties
---

## Change

- `find_bordering_pairs` takes `min_length` (coordinate units), mutually exclusive with `min_length_fraction`. The existing signature and defaults work unchanged (`min_length_fraction` defaults to None, meaning 0.05). Geometry collections and points are handled (a small `_boundary` helper).
- `find_adjacent_pairs` keeps its signature and calls `find_bordering_pairs` with buffer width `distance_tolerance` (default 0.1 % of the mean sqrt(area)) and minimum length `max(distance_tolerance, min_shared_length)`.
- `compute_adjacency` uses the tiles test: buffer 1 % and minimum 5 % of the tile size (the diameter of the circle with the mean geometry area). A given `distance_tolerance` is the buffer width and no longer also sets the minimum length. The private `symbol_cartogram/adjacency._find_adjacent_pairs` is removed.
- Plan branch taken: full replacement. Deviations from identical results are listed under Result; the fallback (restore the old function, change only `compute_adjacency`) is a small change.
- Docstrings of `compute_adjacency`, `create_symbol_cartogram`, `create_layout`, `data_prep` and the pipeline explanation page state the new behavior. One CHANGELOG bullet under Changed names the Four Corners pairs, since corner touches are no longer neighbors in the symbol pipeline. The mosaic layout still calls `find_adjacent_pairs`; its pair sets are unchanged on the maps.

## Tests

- 9 new tests in `tests/test_geo_utils_adjacency.py`: shared edge (length checked), corner touch (counted by the wrapper at the default tolerance, not by the `find_bordering_pairs` defaults, dropped when `min_shared_length` is set), gap below and above the tolerance, strait, tiny edge below and above the minimum, `min_length` absolute and as a fraction, exclusivity, wrapper equal to the explicit `find_bordering_pairs` call.
- One existing test changed: `test_packing_converges_with_zero_size_symbol[grid]` (a 3x3 grid of unit squares) allows 3000 iterations instead of 300. The four diagonal corner pairs are no longer neighbors, and the packing then needs more than 1000 iterations (not converged at 300, 500 and 1000; converged at 3000). This is a real effect of dropping corner touches on grid-like inputs.

## Result

**Old against new `find_adjacent_pairs`** (pair counts; lengths are new over old):

| map | default old / new | minimum 5 % old / new | length ratio at default |
|---|---|---|---|
| states | 109 / 109 | 106 / 106 | 1.000 to 2.000, median 1.001 |
| Europe | 71 / 71 | 71 / 71 | 1.000 to 1.017 |
| Africa | 110 / 110 | 108 / 108 | 1.000 to 1.034 |
| Asia | 77 / 77 | 76 / 76 | 1.000 to 2.001 |
| South America | 23 / 23 | 23 / 23 | 1.000 to 1.007 |
| North America | 12 / 12 | 12 / 12 | 1.000 to 1.006 |
| Illinois districts | 37 / 37 | 36 / 36 | 1.000 to 1.027 |

The pair sets are identical in all 14 comparisons. The factor 2 is a corner contact of near-minimum length. US districts: 1133 pairs each. Counties: 9078 old, 9084 new (+6 at the default tolerance, not examined).

**Voronoi cells** (30 iterations, equal weights), pair counts for `min_shared_length` of 0, 0.001, 0.01, 0.05, 0.1 and 0.3 of the mean cell sqrt(area):

| input | on the cells | on the input geometries |
|---|---|---|
| US states | equal for all 6 settings (116, 116, 116, 113, 112, 103) | equal except 0.001: old 107, new 109 (+2) |
| Illinois districts | equal except 0.1: old 37, new 38 (+1) | equal for all |
| Europe | equal for all | equal for all |
| Massachusetts counties | equal for all | equal for all |

The three differing pairs occur only with a minimum length set (the deprecated `adj_min_shared_length`): the new measure is the mean of both directions, so a pair whose border is about as long as the minimum can fall on the other side. No pair was lost. Shared lengths on cells differ by 0.956 to 1.099 (states), 0.996 to 1.013 (Illinois), 0.961 to 1.034 (Europe) and 1.001 to 1.031 (Massachusetts); the callers use only the pair sets.

**End to end**, old and new function swapped in: `analyze_topology` with no minimum and with a 5 % minimum on 4 inputs gives equal pair counts, violated adjacencies, misaligned orientations and mean orientation cosine (to 1e-16); `create_voronoi_cartogram(fix_topology=5)` gives identical cells (tolerance 1e-6) on all 4 inputs.

**Run time** of `find_adjacent_pairs`, old / new: 49 states 0.43 s / 0.10 s (first call); 432 districts 0.51 s / 0.22 s; 3108 counties 1.45 s / 0.45 s. On inputs of 13 to 47 geometries it is about 0.01 s old and 0.02 to 0.03 s new (thread pool).

**Effect of the new `compute_adjacency`** (binary pair counts):

| map | pairs old / new | lost pairs | `pre_scale` components old / new |
|---|---|---|---|
| states | 109 / 107 | 2 (Four Corners) | 1 / 1, same membership |
| Europe | 71 / 71 | 0 | 4 / 4, same |
| Africa | 110 / 109 | 1 | 2 / 2, same |
| Asia | 77 / 76 | 1 | 6 / 6, same |
| South America | 23 / 23 | 0 | 2 / 2, same |
| North America | 12 / 12 | 0 | 8 / 8, same |
| Illinois districts | 37 / 36 | 1 | 1 / 1, same |

No pair is gained, and no corner touch joined two components on these maps, so `pre_scale` is unchanged.

**Layouts** (fixed default seeds; the old run twice gave identical positions):

| layout | states | Europe | Illinois |
|---|---|---|---|
| packing | positions change (max shift 182619 m, mean 76503 m, ESRI:102003) | identical | not run |
| centroid | identical | identical | not run |
| flow_density | max shift 1.9e-9 | max shift 1.4e-8 | max shift 1.6e-9 |

The `flow_density` shifts are 1e-8 or less; flow_density was not run twice on the old code to confirm that this is numerical noise. Grid and mosaic are untouched.

![States, packing](states_packing_before_after.png)

figure: states_packing_before_after.png — packing on the US states, left `main`, right this branch. The arrangement is similar and the symbols shift slightly (the Four Corners pairs are no longer neighbors).

![States, centroid](states_centroid_before_after.png)

figure: states_centroid_before_after.png — centroid on the US states: identical placement.

![Europe, packing](europe_packing_before_after.png)

figure: europe_packing_before_after.png — packing on Europe: identical placement.

![Europe, centroid](europe_centroid_before_after.png)

figure: europe_centroid_before_after.png — centroid on Europe: identical placement.

## Checks

- ruff check and format --check on src and tests: clean. mypy on Python 3.10: no issues in 114 files.
- `pytest -k "adjacency or contiguity or voronoi or prescale or pre_scale or packing or centroid or flow_density or tiles or bordering or mosaic or symbol"`: 869 passed, 1 failed (the grid convergence test above, fixed).
- CI on the final commit: all 8 checks pass (quality, tests 3.10 to 3.13, pandas3, wheel smoke test, check-docs). A local docs build failed on an unrelated import in a shared checkout.
- Not checked: the whole suite locally, the 6 extra pairs on counties, Voronoi cartograms with weights or `group_by`, run time on more than 3108 geometries.
