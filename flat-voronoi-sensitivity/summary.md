---
title: "Voronoi on flat maps: exact areas, a convergence monitor, and what they cost"
description: Issue 521 and the follow-up to PR 524; equal areas, when a run stops, the area solve on large maps, run time, memory and the sensitivity that remains.
kind: pr
pr: 524
url: https://github.com/bright-fakl/carto-flow/pull/524
issue: 521
topic: voronoi
project: carto-flow
date: 2026-12-27
related: sphere-voronoi-sensitivity
---
Issue [521](https://github.com/bright-fakl/carto-flow/issues/521), PR [524](https://github.com/bright-fakl/carto-flow/pull/524).

## To decide

**Running until the points settle brings the sensitivity of issue 521 back for large maps.** With the automatic stop,
a move of the start points by 1 m changes up to 46 % of the land (counties). The same happens on `main` when it runs
that long, so it comes from the relaxation: equal cells on a large map have many stable arrangements, and which one is
reached depends on the last meter. Stopping early avoids it but leaves points outside their cells. The PR takes the
automatic stop; the alternative is a lower default limit (about 100 iterations).

Congressional districts without weights, start points moved by 1 m, land that changes region:

| iterations | 30 | 100 | 200 | 400 | 700 |
|---|---|---|---|---|---|
| main | | 28 | | 48 | |
| PR before this update | | 0.2 | | 9.9 | 13 |
| PR now | 0.65 | 0.86 | 9.0 | 20 | 24 (default) |

## What changed in this update

- **Equal areas without weights.** Unweighted runs get the same final area solve as weighted runs.
- **The run stops by itself.** *Settled*: the largest step of an iteration is below 0.3 % of the square root of the mean
  cell area for 10 iterations. *Stalled*: the median of the largest step over 100 iterations has not fallen by 10 % for
  300 iterations. The limit `n_iter` is now 2000 (30 on the sphere). `metrics["stop_reason"]` says which; a stalled run
  and a run at the limit warn and are not converged. A `tol` replaces both rules; `area_cv_tol` is an additional, earlier
  stop, and says nothing about the final areas.
- **The area solve on large maps.** It stopped at 50 Newton steps. It now needs about 100 from an unfinished relaxation
  of 3000 regions and fewer than 20 from a finished one, and each step is far cheaper.

## Why the area solve failed

A Newton step often leaves some small cells without land; each gets its offset raised again. Finding that offset built
a dense table of every land vertex against every region, several times per step: 1.8 GB and most of the run time.
The lowest of a vertex's powers is that of the cell it is a vertex of, so the table is not needed. With that, 100 steps
cost less than 50 did, and the limit is 500.

Counties, same generators, different start of the solve (zero offsets, offsets disturbed, points moved by 1 m): the
results differ on at most 0.03 % of the land. Before, the mean area error ranged from 0.001 % to 25 %.

## Choosing when to stop

Land that differs from a very long run (2000 or 3000 iterations), at the iteration where a threshold on the largest step
is first met for 10 iterations:

| input | threshold 1 % | threshold 0.3 % (chosen) |
|---|---|---|
| states | 134 iterations, 3.3 % | 199, 1.0 % |
| states by population | 172, 4.8 % | 400 (stalled), 4.2 % |
| districts | 497, 12.5 % | 707, 9.0 % |
| districts by population | 442, 12.3 % | 733, 4.7 % |
| counties | 723, 25 %, 58 % of points outside their cell | 1761, 4.8 %, 0.2 % outside |

The world map and counties by population never meet either threshold within 2000 to 3000 iterations: their points keep
moving. That is why there is a stall rule.

## Distortion

At the default settings, points lie in their cells, except where the run stalls: world 3 % of the points outside,
world by population 16 %, counties by population 29 %. With a small `n_iter` the areas are exact and the cells are not:

| input, `n_iter=30` | points outside their cell | mean compactness of the cell hulls (default run) |
|---|---|---|
| states | 47 % | 0.83 (0.86) |
| districts | 99 % | 0.76 (0.88) |
| counties | 96 % | 0.80 (0.89) |
| counties by population | 100 % | 0.60 (0.80) |

## Figures

Each figure: input, `main`, the PR before this update, the PR now; the lower row enlarges the red square.

![US states](states-unweighted.png)

![US states by population](states-weighted.png)

![World countries](world-unweighted.png)

![World countries by population](world-weighted.png)

![Congressional districts](districts-unweighted.png)

![Congressional districts by population](districts-weighted.png)

![Counties](counties-unweighted.png)

![Counties by population](counties-weighted.png)

## Run time, memory and area errors

Default settings of each version (30 iterations before this update), 2 numba threads, one core of a shared machine,
compiled functions cached. Peak memory of the whole process. World is projected to EPSG:8857.

| input | iterations | stop | time (s) main / before / now | memory (MB) main / before / now | mean area error (%) main / before / now |
|---|---|---|---|---|---|
| states | 199 | settled | 1.1 / 0.5 / 1.4 | 393 / 358 / 360 | 5.6 / 3.7 / 0.25 |
| states by population | 510 | stalled | 0.8 / 1 / 3.1 | 345 / 386 / 359 | 0.0019 / 0.0006 / 0.0004 |
| world | 1010 | stalled | 1.7 / 0.6 / 13 | 392 / 349 / 351 | 36 / 37 / 0.0025 |
| world by population | 1310 | stalled | 4.5 / 5.1 / 21 | 385 / 429 / 352 | 0.0001 / 0 / 0.0001 |
| districts | 707 | settled | 6.3 / 1.6 / 8.9 | 472 / 372 / 375 | 37 / 41 / 0.33 |
| districts by population | 733 | settled | 6.7 / 6.2 / 12 | 532 / 571 / 373 | 0.014 / 0.014 / 0.16 |
| counties | 1761 | settled | 43 / 4.2 / 175 | 652 / 532 / 409 | 54 / 54 / 0.0006 |
| counties by population | 1210 | stalled | 346 / 288 / 139 | 1849 / 1893 / 411 | 15 / 3.2 / 0 |

The elastic, geodesic and `ExactBackend` rows of an earlier pass, clocked less reliably:

| input | iterations | stop | time (s) main / before / now | memory (MB) main / before / now | mean area error (%) main / before / now |
|---|---|---|---|---|---|
| elastic boundary, states | 301 | settled | 1.8 / 1.4 / 2.7 | 458 / 383 / 373 | 8.2 / 6.2 / 0.045 |
| elastic boundary, states by population | 170 | settled | 1.3 / 1.5 / 1.7 | 383 / 387 / 371 | 0.15 / 0.089 / 0.035 |
| elastic boundary, world | 565 | stalled | 2.1 / 1.1 / 12 | 453 / 359 / 359 | 20 / 17 / 0.012 |
| elastic boundary, world by population | 840 | stalled | 2.9 / 3.4 / 17 | 393 / 399 / 358 | 0.0001 / 0.0009 / 0.0002 |
| elastic boundary, districts | 624 | settled | 6.4 / 2.8 / 20 | 527 / 382 / 389 | 17 / 17 / 0.096 |
| elastic boundary, districts by population | 713 | settled | 3.6 / 3.9 / 21 | 406 / 491 / 392 | 0.001 / 0.0001 / 0.35 |
| elastic boundary, counties | 1496 | stalled | 29 / 4.1 / 91 | 707 / 543 / 417 | 36 / 30 / 0.26 |
| geodesic, states | 49 | settled | n/a / 1.5 / 1.9 | 455 / 455 / 443 | 35 / 39 / 38 |
| geodesic, world | 66 | settled | 1.7 / 1.7 / 2.1 | 437 / 438 / 439 | 73 / 78 / 76 |
| geodesic, districts | 68 | settled | 4.1 / 4.4 / 3.7 | 510 / 511 / 509 | 60 / 66 / 65 |
| ExactBackend, states | 299 | settled | 1.4 / 1.5 / 13 | 309 / 309 / 312 | 32 / 32 / 8.8 |
| ExactBackend, world | 423 | settled | 1.6 / 1.6 / 21 | 300 / 303 / 302 | 54 / 54 / 43 |
| ExactBackend, districts | 1200 | stalled | 4.1 / 4.1 / 189 | 325 / 327 / 328 | 57 / 57 / 16 |

`ExactBackend` and geodesic distances do not solve for areas; `ExactBackend` now runs much longer by default.

## Sensitivity at default settings

Land that changes region when the start points are moved (one random move per value):

| input | 1 m | 1 km | iterations |
|---|---|---|---|
| states | 0.00 | 4.2 | 199 |
| states by population | 0.00 | 0.94 | 510 |
| world | 42 | 71 | 1010 |
| world by population | 32 | 44 | 1310 |
| districts | 24 | 67 | 707 |
| districts by population | 19 | 61 | 733 |
| counties | 46 | 73 | 1761 |

The same input gives the same result again.

## Causes addressed earlier in this PR

Cells were counted on a grid of pixels, and each generator stepped up to 1.9 times the way to its centroid. Both are
replaced: areas and centroids are measured on the cell polygons, and `RasterBackend` uses plain Lloyd steps.

## What remains

- The sensitivity above (to decide).
- World maps and counties by population end as stalled, with a warning.
- `ExactBackend` and geodesic distances have no equal-area solve.
- The sphere keeps 30 iterations and has no monitor.
