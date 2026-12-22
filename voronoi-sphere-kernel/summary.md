---
title: Voronoi on the sphere - compiled cell areas
description: The area of a cell on the land and the derivative of the areas computed from great-circle arcs in one compiled loop; run time, evaluation counts and area errors against the current code, and the status of the Falkland-cell condition.
kind: pr
pr: 387
url: https://github.com/bright-fakl/carto-flow/pull/387
topic: voronoi
project: carto-flow
branch: perf/voronoi-sphere-kernel
base: main
date: 2026-12-22
before: cells_world_premorph.png
after: cells_world_premorph.png
inputs: Natural Earth countries with a population (177) with and without premorph, 100 and 50 random countries, Europe, Africa, the 12 largest, continents
---

Issue 385, PR 2 (decisions D-1 to D-3 of the voronoi-sphere thread; D-4 below). Study: `sphere-area-kernel-study`.

## What changed

- `_sphere_kernels.py`: `cell_areas` loops over the cells in compiled code and returns the area of every cell on the land (unit sphere, or the authalic sphere for the ellipsoid) and the derivative of the areas (the Hessian of the dual). The boundary of the cell on the land is the part of the land rings inside the cell plus the part of the cell edges on the land; the area is the sum of the spherical triangles from a point of the cell to these arcs. There are no connecting chords, so a land that wraps all longitudes, rings through a pole, longitude 180 and the whole earth need no special case. The crossings of the cell edges with the land rings give both the pieces to add and the flags of the boundary samples of the derivative.
- `sphere.py`: `_Land` holds the land as arrays, prepared once per run. `_solve_exact` evaluates through it (full evaluations and the single-cell fits), and takes `ellipsoid` instead of an area function. The shapely cells are built once, for the accepted offsets. `_ellipsoid_area` is removed.
- D-2: the reported error is the exact area of the exact cell; the delivered polygons have points 0.1 degrees apart along the arcs (0.5 before), 1.75 times the vertices (177 premorph: 31 040 to 54 534).
- Planar code is unchanged: a hash of the cells of three flat runs (Europe in EPSG:3035, default, `boundary="bbox"`, no premorph) is identical before and after.

## Evidence

Same machine, same session, each side in its own process with 2 threads. Rows in the first block are the best of 3 sequential runs; the rows in the second block are one run, five of them in parallel (both sides under the same load; the time of the current code is inflated by the load, the ratio is not). Errors are the maximum and mean of the absolute area errors in percent. `full` and `single` are the evaluations of all cells and of one cell.

| input | n | time before | time after | full / single before | full / single after | max / mean error before | max / mean error after |
|---|---|---|---|---|---|---|---|
| 12 largest, premorph | 12 | 1.5 s | 1.4 s | 8 / 3 | 8 / 0 | 0.23 / 0.115 | 0.19 / 0.103 |
| continents, premorph | 6 | 2.4 s | 2.0 s | 10 / 10 | 11 / 6 | 0.147 / 0.043 | 0.120 / 0.042 |
| Europe, premorph | 39 | 2.1 s | 1.7 s | 8 / 6 | 9 / 3 | 0.165 / 0.028 | 0.164 / 0.032 |
| Africa, premorph | 51 | 3.3 s | 2.8 s | 4 / 0 | 9 / 0 | 0.182 / 0.017 | 0.154 / 0.014 |
| 50 random, no premorph | 50 | 25.9 s | 4.8 s | 84 / 16 826 | 79 / 16 676 | 0.180 / 0.023 | 0.230 / 0.021 |
| 100 random, no premorph | 100 | 58.6 s | 12.6 s | 112 / 51 338 | 119 / 49 218 | 0.065 / 0.0029 | 0.078 / 0.0038 |
| 100 random, premorph | 100 | 91.0 s | 15.8 s | 437 / 44 753 | 229 / 28 420 | 38.8 / 1.02 (not converged) | 62.7 / 1.31 (not converged) |
| 177, no premorph | 177 | 43.3 s | 19.5 s | 65 / 20 473 | 66 / 20 519 | 0.213 / 0.0225 | 0.217 / 0.0232 |
| 177, premorph | 177 | 48.6 s | 20.8 s | 112 / 9 472 | 113 / 9 510 | 0.187 / 0.0055 | 0.130 / 0.0033 |

The evaluation counts are the same within 20 % except for the 100-country premorph input, which does not converge in either code (see below). The relaxation on the grid (`_owners`) and the premorph are not touched by this PR; the study puts `_owners` at about 5 s of the 177-country runs.

Cells of the delivered polygons, with the input outline, before and after. The cells are indistinguishable at this scale; the differences are the solver path:

![177 countries with premorph](cells_world_premorph.png)

![100 random countries without premorph](cells_sub100.png)

### The area of the delivered polygon against the reported area (D-2)

- On a saved start state of the 177 premorph run (cells at the first exact solve), the kernel's area of the exact cell against `geodesic_area` of the delivered polygon: max 2.2e-6 over the 145 cells above 1e-3 sr, p95 2.3e-6. Tiny polar cells stay 1 % apart (edges of the land in longitude and latitude against geodesics between its vertices near a pole).
- Tests in the PR use unprocessed Natural Earth borders and the end-to-end run: 2e-5 for cells above 1e-3 sr (the straight edges of the borders are the difference), and the polygons of the 177 premorph result measure the reported shares to 2e-5 for every region above 1e-4 of the total.

### D-4: the Falkland-cell stall

Area error of the Falkland Is. cell at the end of the run, in percent (the stop tolerance is 0.25 %, the study's prototype ended at 1.41 % on the 100-country input):

| input | before | after |
|---|---|---|
| 100 random, no premorph | 0.0155 | 0.0779 |
| 100 random, premorph (not converged) | 0.632 | 0.477 |
| 177, no premorph | 0.056 | 0.0002 |
| 177, premorph | 0.055 | 0.130 |
| 100 random, seed 1 / 3, no premorph | 0.0275 / 0.0035 | 0.0292 / 0.0 |

Falkland Is. is not in Europe, Africa, the 12 largest, the continents, the 50 random countries or seeds 2 and 4 of the 100 random subsets. The 1.41 % stall is not reproduced: every run that converges ends with every cell within the tolerance, and none ends by the stall rule with a cell above it. The runs differ in which cell ends at the largest error (the solve stops when the largest is below 0.25 %), so the Falkland value of a converged run is set by the path of the solve, in either code (before: 0.0035 to 0.056; after: 0.0 to 0.130 on the converged inputs above).

The condition as written (the maximum error of no cell worse than in the current code on the same input) is not met literally on four inputs: 50 random 0.230 against 0.180, 100 random 0.078 against 0.065, 177 without premorph 0.217 against 0.213, and 100 random with premorph 62.7 against 38.8. The first three are inside the tolerance and are differences of the solver path (a different cell ends at the largest error). The last is an input whose cells fall into groups with no shared boundary on the land, between which area cannot move; both codes report it as not converged, and the cell with the largest error is the one of the group that the path ends with. Four more subsets of 100 random countries (seeds 1 to 4, no premorph) end at a maximum of 0.110, 0.122, 0.126 and 0.210 against 0.148, 0.223, 0.183 and 0.213 before, and 8.0 to 10.4 s against 29.5 to 45.9 s. I did not change the solver, its tolerances or its stall rule. Whether the condition counts as met is the reviewer's decision.

## Representative code

The loop over the arcs of one cell edge (`cell_areas`): the crossings of the land boundary cut the arc into pieces that are alternately on the land, and the pieces on the land add to the area and, as samples, to the derivative:

```python
angles, on_land = _crossings(a, tangent, normal, span[q], rings, land)
if derivative:
    parts = int(span[q] / STEP) + 1
    crossed = 0
    for s in range(parts):
        angle = (s + 0.5) / parts * span[q]
        while crossed < len(angles) and angles[crossed] < angle:
            crossed += 1
        if on_land != (crossed % 2 == 1):
            _add_boundary(jacobian, i, near[plane[q]], generators, point_at(angle), span[q] / parts)
last = a
for k in range(len(angles) + 1):
    current = b if k == len(angles) else point_at(angles[k])
    if on_land:
        total += _arc_area(ref, last, current, ellipsoid)
    on_land = not on_land
    last = current
```

`_arc_area` is the signed spherical triangle from the point of the cell (Van Oosterom-Strackee); on the ellipsoid the points are mapped to the authalic sphere first and arcs longer than 0.5 degrees are cut. In the solver, one evaluation is

```python
areas, jacobian = land.areas(generators, 2.0 * w, ellipsoid)        # all cells
land.areas(generators, 2.0 * w, ellipsoid, False, np.array([i]))    # one cell, no derivative
```

## As built

- The land is flattened once: rings densified at 0.5 degrees in longitude and latitude, joined by great arcs, exteriors counterclockwise and holes clockwise, with a bounding cap per ring and per chunk of 32 edges that lets a cell skip what it cannot meet. The ring areas (sphere and authalic sphere) come from the same triangle sum; the total of the whole earth, a meridian traveled both ways with no area, is set to 4 pi.
- Crossing buffers grow as needed (the prototype had a fixed 4096).
- The area of a cell uses only the planes that bound it; the unused planes of a single-cell fit are cut before the land is scanned.
- The measure of the land is the one of the previous code (edges straight in longitude and latitude, 0.5 degree vertices), now read as great arcs between those vertices: a coastal cell differs by about 1e-4 from the previous measure and is more accurate against a 0.05 degree reference.
- Not verified: CI beyond the local run (sphere tests 30 passed, all voronoi tests 283 passed, mypy and pre-commit clean); the study's 2.2e-6 agreement is measured on a saved state, not in a test.
- Left for PR 3 (D-3): the pruning of `_owners` (about 5 s of the 177-country runs).
