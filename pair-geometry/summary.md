---
title: Shared pair geometry for the centroid and packing layouts
description: One module for the distance and reach of a pair of symbols, used by both layouts; results unchanged
kind: pr
pr: 367
url: https://github.com/bright-fakl/carto-flow/pull/367
topic: symbol
project: carto-flow
branch: refactor/pair-geometry
base: main
date: 2026-12-21
before: origin/main
after: refactor/pair-geometry
inputs: US states, Europe, world countries, cities with a boundary, cities with coincident points, world with group_by, US states with tile_count, world on the sphere
---

# Shared pair geometry for the centroid and packing layouts

## What changed

The two layouts had their own copies of the distance and direction helpers for circles and squares, and squares were a boolean switch. The new module `layouts/_pairs.py` replaces both. A pair has a reach: the center distance at which the two touch, shape `(m,)` for circles and `(m, 2)` for axis-aligned boxes. Squares are boxes with equal extents. Results are identical except for one case: in the centroid layout with squares, pairs with exactly coincident centers now separate along an axis drawn as in the packing layout (`random_directions` of the module, used by both layouts). There is no result figure because every other result is identical.

## Interface

```python
extents = symbol_extents(radii, shape)             # (n,) circles; (n, 2) boxes, squares repeat the half-side
reach = pair_reach(extents, i_idx, j_idx)          # (m,) or (m, 2)

diff = positions[j_idx] - positions[i_idx]
dist, touch = measure(diff, reach, spacing, sphere=sphere)
overlap = (touch + spacing) - dist                 # the caller adds the spacing
units = directions(diff[idx], dist[idx], reach[idx], spacing, sphere=sphere)
```

`measure` returns the Euclidean distance (the arc on the sphere) and the reach for circles, and the offset and reach along the axis of the pair for boxes. `directions` takes the full reach. `random_directions(reach, dim, spacing, rng)` draws the directions of coincident pairs for both layouts. The axis of a box pair is chosen in one function, `pair_axis` (largest offset relative to reach plus spacing), so rectangles and other separation rules change that function and the way `symbol_extents` builds the extents, not the callers.

## Evidence of bit-identity

Both layouts (`PackingLayout`, `CentroidLayout`), both shapes (circle only on the sphere), `NUMBA_NUM_THREADS=1`, positions of all transforms, scales and the WKB of all result symbols compared with `==`.

| Input | Runs | Equal |
| --- | --- | --- |
| US states (equal-area), Europe, world countries | 12 | 12 |
| 60 cities with the land as boundary | 4 | 4 |
| the same cities with 9 duplicated points (coincident centers) | 4 | 3 (centroid, squares differs) |
| world with `group_by` | 4 | 4 |
| US states with `tile_count` | 4 | 4 |
| world, `projection="sphere"`, circles | 2 | 2 |

After the unified random direction: 29 of 30 runs are identical; the 30th, the centroid layout with squares on the cities with duplicated points, differs, as intended. Before that change all 30 were identical on two runs per side, and main alone gave the same result twice, so the single-thread runs are deterministic. An early version that passed the along-axis reach to `directions` changed all square results; the check caught it.

## Tests

Rewritten: the two tests in `tests/test_packing_square.py` that called `_gap_distance` and `_unit_directions`. New: `tests/test_symbol_pairs.py` (14 tests, one checks that both layouts use the same direction for a coincident pair). CHANGELOG entry under Fixed. Symbol, centroid, packing, sphere and square tests: 782 passed. mypy and pre-commit pass.

## Not covered

Rectangles, ellipses and the other separation rules.
