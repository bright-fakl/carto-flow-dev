---
title: "Flow cartogram: grid resolution warning on the sphere"
description: The suggested grid is computed for the globe; the warnings before and after a run no longer disagree.
kind: pr
pr: 415
url: https://github.com/bright-fakl/carto-flow/pull/415
topic: flow
project: carto-flow
branch: fix/sphere-grid-warning
base: main
date: 2026-12-23
before: main
after: fix/sphere-grid-warning
inputs: "two adjacent squares of weights 1 and 2 in EPSG:3857 (sides 10 m to 1000 km); bundled world countries, US states and congressional districts; flat projection, sphere, grid ladder and Voronoi premorph."
---

## Cause

The suggested grid was sized on the extent of the input. The grid of the sphere covers the whole globe, so for a local input the suggestion (64) was coarser than the grid in use (256).

## Messages

Messages only: statuses, area errors and iteration counts are identical before and after.

### 10 m squares on the sphere (stalls)

Before:

> Grid resolution: the smallest target region covers 2.7e-09 cells at the grid (256); at least 2.5 cells are needed to resolve it (grid=64); 2 of 2 target regions (100 %) are smaller than one cell at the grid (256); they cannot be resolved and the morph is unlikely to converge.

> Small targets: 2 regions with targets below one grid cell did not reach the target area; the grid is too coarse to resolve such regions. The grid of the sphere covers the whole globe: use a finer grid, or for a local input a flat projection (projection="auto" or an equal-area CRS).

After:

> Grid resolution: the smallest target region covers 2.7e-09 cells at the grid (256); at least 2.5 cells are needed to resolve it (no grid up to 2048 does; for this local input a flat projection, projection="auto" or an equal-area CRS, puts the grid on the input); 2 of 2 target regions (100 %) are smaller than one cell at the grid (256) and may not reach their target areas.

> Small targets: 2 regions with targets below one grid cell did not reach the target area; the grid is too coarse to resolve such regions. See the Grid resolution warning of this run.

### 100 km squares on the sphere (converges)

Before:

> ... (grid=64); 2 of 2 target regions (100 %) are smaller than one cell at the grid (256); they cannot be resolved and the morph is unlikely to converge.

After:

> ... (grid=1024; for this local input a flat projection, projection="auto" or an equal-area CRS, puts the grid on the input); 2 of 2 target regions (100 %) are smaller than one cell at the grid (256) and may not reach their target areas.

### World countries on the sphere (not local)

Before:

> ... (no grid up to 2048 does); 22 of 177 target regions (12 %) are smaller than one cell at the grid (256); they cannot be resolved and the morph is unlikely to converge.

> Small targets: ... The grid of the sphere covers the whole globe: use a finer grid, or for a local input a flat projection (...).

After:

> ... (no grid up to 2048 does); 22 of 177 target regions (12 %) are smaller than one cell at the grid (256) and may not reach their target areas.

> Small targets: ... See the Grid resolution warning of this run.

## Cases

Grid in the warning before the run; "none" is `no grid up to 2048 does`.

| Input on the sphere | Smallest target in cells at 256 | Outcome at 256 | Before | After |
|---|---|---|---|---|
| Squares 10 m to 30 km | 3e-9 to 0.02 | stalled | 64 | none, flat projection |
| Squares 50 km | 0.07 | iteration limit | 64 | 2048, flat projection |
| Squares 70 km | 0.13 | converged | 64 | 2048, flat projection |
| Squares 100 km | 0.27 | converged | 64 | 1024, flat projection |
| Squares 200 km, 300 km | 1.1, 2.4 | converged | 64 | 512, flat projection |
| Squares 1000 km | >2.5 | converged | no warning | no warning |
| US congressional districts | 0.52 | stalled | 128 | 1024, flat projection |
| US states | 0.57 | converged | 128 | 1024, flat projection |
| World countries | 1e-4 | iteration limit | none | none |

At grid 1024 the districts converge on the sphere (maximum error 8.8 %), and the 100 km squares too. The squares of 30 km converge at grid 2048 with 1.6 cells, although the message says that no grid up to 2048 gives 2.5 cells.

## Other paths

- Flat projection: the squares converge without a warning. The only change is the wording "may not reach their target areas", and the reference in the after-run warning when no grid up to 2048 is enough.
- `grid="auto"` and ladders: not supported on the sphere; the flat ladder gives no warning for the squares.
- Voronoi premorph on the sphere: the same messages as the flow cartogram.
