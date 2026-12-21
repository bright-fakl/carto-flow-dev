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
date: 2026-12-20
before: origin/main
after: refactor/pair-geometry
inputs: US states, Europe, world countries, cities with a boundary, cities with coincident points, world with group_by, US states with tile_count, world on the sphere
---

# Shared pair geometry for the centroid and packing layouts

## What changed

The two layouts had their own copies of the distance and direction helpers for circles and squares, and squares were a boolean switch. The new module `layouts/_pairs.py` replaces both. A pair has a reach: the center distance at which the two touch, shape `(m,)` for circles and `(m, 2)` for axis-aligned boxes. Squares are boxes with equal extents. Nothing changes for users; there is no result figure because the results are identical.

## Interface

```python
extents = symbol_extents(radii, shape)             # (n,) circles; (n, 2) boxes, squares repeat the half-side
reach = pair_reach(extents, i_idx, j_idx)          # (m,) or (m, 2)

diff = positions[j_idx] - positions[i_idx]
dist, touch = measure(diff, reach, spacing, sphere=sphere)
overlap = (touch + spacing) - dist                 # the caller adds the spacing
units = directions(diff[idx], dist[idx], reach[idx], spacing, sphere=sphere)
```

`measure` returns the Euclidean distance (the arc on the sphere) and the reach for circles, and the offset and reach along the axis of the pair for boxes. `directions` takes the full reach. The axis of a box pair is chosen in one function, `pair_axis` (largest offset relative to reach plus spacing), so rectangles and other separation rules change that function and the way `symbol_extents` builds the extents, not the callers.

## Evidence of bit-identity

Both layouts (`PackingLayout`, `CentroidLayout`), both shapes (circle only on the sphere), `NUMBA_NUM_THREADS=1`, positions of all transforms, scales and the WKB of all result symbols compared with `==`.

| Input | Runs | Equal |
| --- | --- | --- |
| US states (equal-area), Europe, world countries | 12 | 12 |
| 60 cities with the land as boundary | 4 | 4 |
| the same cities with 9 duplicated points (coincident centers) | 4 | 4 |
| world with `group_by` | 4 | 4 |
| US states with `tile_count` | 4 | 4 |
| world, `projection="sphere"`, circles | 2 | 2 |

30 of 30 on one run per side, and again 30 of 30 on a second run per side. Main alone gave the same result twice (30 of 30), so the single-thread runs are deterministic. An early version of the branch that passed the along-axis reach to `directions` instead of the full reach changed all square results; the check caught it.

## Tests

Rewritten: the two tests in `tests/test_packing_square.py` that called `_gap_distance` and `_unit_directions`. New: `tests/test_symbol_pairs.py` (13 tests). Symbol, centroid, packing, sphere and square tests: 1340 passed. mypy and pre-commit pass.

## Not covered

Rectangles, ellipses and the other separation rules; coincident-pair random directions stay as they were in each layout.
