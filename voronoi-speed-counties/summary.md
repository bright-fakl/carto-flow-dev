---
title: "Voronoi on flat maps: US counties in under 40 seconds"
description: Issue 526 and PR 534; where the time went, what changed, timings per part, results before and after, and the trade-off of a looser stop rule.
kind: pr
pr: 534
url: https://github.com/bright-fakl/carto-flow/pull/534
issue: 526
topic: voronoi
project: carto-flow
date: 2026-12-28
related: flat-voronoi-sensitivity
---
Issue [526](https://github.com/bright-fakl/carto-flow/issues/526), PR [534](https://github.com/bright-fakl/carto-flow/pull/534).

## Result

US counties (3108 cells), 2 numba threads:

| run | before | after |
|---|---|---|
| weighted by population | 269 s, 679 iterations | 37 s, 599 iterations |
| equal areas | 83 s, 152 iterations | 14 s, 153 iterations |

States and districts by population take 0.7 s and 2.1 s (before: 1.5 s and 5.5 s). Peak memory on counties is 0.42 GB.

## Cause

- The line search of the area solve rejected a full Newton step unless the gradient at its end still pointed along the
  step. Close to the solution that sign is random. In one step from iteration 100, full Newton steps brought the largest
  area error from 14 % to 0.18 %, 0.05 %, 0.013 % and were rejected each time; half steps only halved it.
- Every diagram was a Qhull 3D hull plus sorting in NumPy, and restoring empty cells builds many diagrams.
- Every cell was clipped against the boundary tiles, although about 90 % of the cells do not reach the boundary.

## Fix

- A step is also accepted if it halves the area residual (for a full step) without emptying another cell.
- Power diagrams are built by a compiled incremental construction. Where the rounding error could decide a predicate
  (points on a lattice, on one circle), Qhull builds the diagram as before.
- A grid marks the land away from the boundary; cells inside it are measured without clipping.
- The sparse solve uses a symmetric factorization; the empty-cell levels are computed in compiled code.

## Time per part

Counties by population, single steps replayed from positions recorded in a run.

| step | before | after |
|---|---|---|
| first iteration | 33 s | 6.8 s |
| second iteration | 63 s | 10 s |
| a late iteration | 0.06 to 0.41 s | 0.02 to 0.03 s |

| part | before | after |
|---|---|---|
| one diagram of 3108 cells | about 14 ms (hull 11 ms, ordering 2.5 ms) | 1.7 ms |
| measuring its cells | 4 ms | 1.5 ms |
| one sparse solve | 7 ms | 5 ms |
| diagrams of a late iteration | 3 to 19 | 2 to 3 |

Whole run by population, before (seconds): Qhull 105, empty-cell restore 49, measuring 38, sparse solve 27, NumPy
ordering 25.

The first run after installation compiles the new kernels once: a states run took 12 s instead of 7 s with an empty
numba cache.

## Results before and after

| input | cells changed (% of land) | iterations before / after | roundness before / after | neighbors kept (%) before / after | change after 1 km (%) before / after |
|---|---|---|---|---|---|
| states | 0.02 | 37 / 37 | 0.848 / 0.848 | 68.8 / 68.8 | 1.4 / 1.4 |
| states by population | 0.02 | 83 / 83 | 0.814 / 0.814 | 52.3 / 52.3 | 0.16 / 0.17 |
| districts | 0.12 | 107 / 108 | 0.875 / 0.875 | 52.6 / 52.6 | 20 / 20 |
| districts by population | 0.04 | 119 / 119 | 0.874 / 0.874 | 53.0 / 52.9 | 26 / 26 |
| world | 0.01 | 76 / 76 | 0.824 / 0.824 | 45.7 / 45.7 | 5.7 / 5.7 |
| world by population | 0.00 | 114 / 114 | 0.734 / 0.734 | 28.6 / 28.6 | 2.0 / 2.0 |
| counties | 0.10 | 152 / 153 | 0.885 / 0.885 | 71.5 / 71.5 | not measured |
| counties by population | 2.3 | 679 / 599 | 0.823 / 0.824 | 37.7 / 37.8 | not measured |

No generator lies outside its cell in any of these runs. The largest area error is below 0.8 % before and after, and on
counties by population it falls from 0.57 % to 0.014 %. Sphere results are unchanged.

## Figures

States:

![States: input, main, this PR](states.png)

Congressional districts:

![Districts: input, main, this PR](districts.png)

Counties:

![Counties: input, main, this PR](county.png)

## Open: a looser stop rule

The run stops when the largest step stays below 1 % of the square root of the mean cell area. Looser limits were
compared and are not part of the PR.

| input | limit | iterations | roundness | neighbors kept (%) | change after 1 km (%) |
|---|---|---|---|---|---|
| states by population | 1 % / 2 % / 3 % | 83 / 73 / 63 | 0.814 / 0.815 / 0.813 | 52.3 / 53.2 / 52.3 | 0.17 / 0.10 / 0.18 |
| districts | 1 % / 2 % / 3 % | 108 / 48 / 34 | 0.875 / 0.868 / 0.864 | 52.6 / 53.9 / 54.1 | 20 / 13 / 11 |
| districts by population | 1 % / 2 % / 3 % | 119 / 37 / 30 | 0.874 / 0.866 / 0.863 | 52.9 / 54.6 / 54.6 | 26 / 20 / 15 |
| counties | 1 % / 2 % / 3 % | 152 / 65 / 29 | 0.885 / 0.879 / 0.871 | 71.5 / 72.8 / 74.0 | not measured |
| counties by population | 1 % / 2 % / 3 % | 679 / 357 / 316 | 0.823 / 0.822 / 0.822 | 37.7 / 38.8 / 39.1 | not measured |

The county rows are taken from the recorded iterations of one run before this PR. At 3 % the county cells differ from
those of the 1 % stop on 21 % (equal areas) and 13 % (by population) of the land. Areas are on target at every
limit (largest error below 0.7 % on states and districts).
