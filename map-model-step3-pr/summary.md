---
title: "Map model, step 3: the flow cartogram on the globe runs on the map"
description: Shared points and shortest paths on the sphere, repair-crossings on the globe, sphere_rings removed; errors before and after
kind: pr
pr: 435
url: https://github.com/bright-fakl/carto-flow/pull/435
topic: flow
project: carto-flow
branch: feat/map-model-flow-globe
base: main
date: 2026-12-24
related: map-model-plan, map-model-step1-pr, map-model-step2-pr
before: the sphere loop moves rings in a cylindrical plane, with straight edges there; a border is moved twice
after: points on the sphere, edges as shortest paths, the grid filled from the borders; repair-crossings works
inputs: bundled US states and world countries, a turned world, a triangle around the pole
---

## Short answer

- The sphere flow now runs on shared points with shortest-path edges. `sphere_rings.py` is removed.
- Default runs on states and world give almost the same errors, run time and peak memory as `main`.
- `validity="repair-crossings"` works on the globe and leaves no crossings in the cases tried.
- The run of #406 that ended with status `failed` on `main` now completes. No run can end that way any more.
- Component scaling ends at a different step than `main` in some cases, so its errors differ in both directions.
- The PR is larger than the plan estimated (about 2,000 lines added and 1,450 removed).

```python
create_flow_cartogram(world, "pop_est", projection="sphere")
create_flow_cartogram(world, "pop_est", projection="sphere", options=MorphOptions(validity="repair-crossings"))
```

## World, input and before and after

![](world.png)

## Turned world

The world turned by 60 degrees, so that Europe and Asia cross the pole. The straight strokes that `main` draws across the
top are gone.

![](turned.png)

## Triangle around the pole

Corners at 60 degrees north. `main` reads the edges as straight lines in its plane, which here is the whole cap north of
the parallel; the branch reads shortest paths (about 15.8 million square kilometers).

![](triangle.png)

## States

![](states.png)

## Crossings

States on a coarse grid (64), at the two places where the plain run crosses itself (red dots). The left panel shows the
same window of the input, before the regions moved into it. The plain run has 6 crossing segments, the repair 0.

![](crossings.png)

| Case | Crossing segments, check | repair-crossings | Vertices added |
|---|---|---|---|
| states, grid 64 | 6 | 0 | 12 |
| world population, grid 128 | 37 | 0 | 73 |
| world population, grid 256 | 67 | 0 | 139 |
| world GDP, grid 128 | 84 | 0 | 238 |

## Errors and run time

Mean and largest area error in percent, steps, and the fastest of three runs (`scripts/runs.py`).

| Case | before: status, steps | before: mean / max | after: status, steps | after: mean / max | seconds before / after |
|---|---|---|---|---|---|
| states | converged 126 | 1.08 / 4.2 | converged 126 | 1.08 / 4.2 | 1.01 / 1.04 |
| states, grid 1024 | converged 101 | 0.58 / 6.4 | converged 101 | 0.58 / 6.4 | 1.18 / 1.27 |
| states, flow | converged 123 | 1.12 / 9.2 | converged 121 | 2.31 / 6.4 | 3.59 / 2.62 |
| world population | completed 500 | 7.60 / 17668 | completed 500 | 7.60 / 17664 | 0.98 / 0.95 |
| world population, grid 512 | completed 500 | 5.79 / 5698 | completed 500 | 5.90 / 5706 | 1.25 / 1.29 |
| world population, flow | stalled 490 | 0.90 / 300 | stalled 460 | 1.39 / 300 | 7.16 / 5.29 |
| world population, prescale | converged 270 | 1.97 / 9.3 | converged 270 | 1.98 / 9.7 | 2.71 / 2.75 |
| world GDP | completed 500 | 9.45 / 1634 | completed 500 | 9.49 / 1633 | 0.96 / 1.05 |
| turned world | completed 500 | 7.96 / 31708 | completed 500 | 7.96 / 31710 | 2.54 / 2.67 |
| turned world, flow | converged 296 | 1.38 / 9.2 | converged 307 | 0.19 / 8.3 | 6.96 / 6.80 |
| triangle | converged 80 | 4.74 / 7.8 | converged 94 | 3.79 / 6.5 | 0.03 / 0.04 |

Peak memory: states 344 MB before and 349 MB after, world on grid 512 346 MB before and 356 MB after.

## Long runs without the stall rule

World GDP, 3,000 steps (`scripts/guard_runs.py`). No run raises or returns an invalid polygon.

| Grid, scaling | before: status, mean / max | after: status, mean / max |
|---|---|---|
| 64 | completed, 59.0 / 3494 | completed, 60.7 / 940 |
| 64, flow | **failed** at step 2358, 45.0 / 1358 | completed, 46.1 / 1378 |
| 128 | completed, 18.0 / 395 | completed, 21.3 / 620 |
| 128, flow | completed, 13.2 / 668 | completed, 13.8 / 579 |
| 256 | completed, 1.20 / 47 | completed, 2.62 / 40 |
| 256, flow | completed, 3.41 / 300 | completed, 2.29 / 132 |

The errors of such runs differ in both directions. At grid 256 without scaling the best mean error is worse than before
(2.62 against 1.20); this run is far past the stall rule, and the cause was not looked for.

Also run: four blocks near the pole of which one grows 100,000 times, and 24 random worlds. All end without an error and
no output polygon has a negative area.

## Checks of the plan

| Check | Result |
|---|---|
| Component scaling on the globe | same errors on states at grids 192, 320 and 384; on other grids and the world it stops at another step, with errors in both directions |
| Landmark polygons and lines across 180 and at both poles | same shape as `main` (difference in area below 1 %); states of a run vary in vertex count as on `main`; a landmark across 180 no longer has five spurious holes |
| Folded outlines keep their area | yes; the tests of #416 keep their cases, with areas for shortest-path edges |

## What changed

| Part | Before | After |
|---|---|---|
| State of the loop | ring coordinates in the cylindrical plane | unit vectors of shared points |
| Edges | straight in the plane | shortest paths; longitude and latitude edges over 1 degree get points |
| Cuts at 180 and the pole | cleaned per ring | polygons joined while computing, cut again in the output |
| Density grid | polygons closed in the plane | filled from the borders |
| Area of a region | whole spheres followed per ring | the same, followed on the sphere |
| Component scaling coasts | found by rounding coordinates | edges that one polygon has |
| Repair of crossings | not on the sphere | `repair-crossings` |
| Status `failed` | a ring that could not be represented | not reachable: nothing in the loop raises for a degraded ring. The enum value stays for saved results |

## For review

- **Every sphere method reads edges as shortest paths now**, not only the flow (decided for `to_plane`). Input with long
  edges that are meant to follow a parallel changes and needs points along it.
- **Repaired sphere runs and `lift_geometries`**: a state whose polygons are closed along a pole with another number of
  vertices than the result raises `ValueError` (seen for two of eight snapshots of a world run). Step 4 stores the map in
  the results, which removes this.
- **`repair-quadtree`** is still not supported on the sphere.
- **Vertex counts of separate runs** (#432) are not changed by this step: `to_geodataframe` still adds points by the
  length of each edge (world population 47,480 vertices, world GDP 44,231).
- **Size**: one PR, because the loop, the landmarks, pre-scaling and component scaling all use the removed class.
