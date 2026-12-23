---
title: "Flow cartogram: warning for targets below a grid cell"
description: Threshold of one grid cell, from the share of regions off at the end of a run by target size.
kind: pr
pr: 412
url: https://github.com/bright-fakl/carto-flow/pull/412
topic: flow
project: carto-flow
branch: feat/flow-small-target-warning
base: main
date: 2026-12-23
before: main
after: feat/flow-small-target-warning
inputs: "synthetic 6 x 6 coverages of unit squares with small targets (bordering, or a separate square) at grids 128, 256 and 512; bundled US states, congressional districts, counties and world (sphere and EPSG:8857) at grids 64 to 1024 and auto."
---

## Change

A run that does not converge warns when regions with a target below one grid cell are off by `max_tol` or more, and gives their number. A converged run never warns. Results are unchanged.

## Measurements

Regions off by `max_tol` (10 %) or more, over all regions of that size, by target area in grid cells. A region with value 0 is not counted. The bundled row holds only the runs that did not converge.

figure: threshold.png — Share of regions off at the end of a run, by target size.

| Target in cells | <0.1 | 0.1-0.3 | 0.3-0.5 | 0.5-0.7 | 0.7-1 | 1-1.5 | 1.5-2.5 | 2.5-5 | 5-10 | >10 |
|---|---|---|---|---|---|---|---|---|---|---|
| Synthetic: borders others | 17/18 | 30/54 | 4/18 | 15/54 | 15/72 | 0/90 | 0/36 | 0/18 | 0/18 | 1/4374 |
| Synthetic: own landmass, scaling none | 7/9 | 5/18 | 1/9 | 1/15 | 0/27 | 0/27 | 0/9 | 0/10 | 0/6 | 0/4754 |
| Synthetic: own landmass, scaling flow | 0/9 | 0/18 | 0/9 | 0/15 | 0/27 | 0/27 | 0/9 | 0/10 | 0/6 | 0/4754 |
| Bundled data, runs that did not converge | 387/462 | 875/1051 | 619/837 | 437/662 | 461/817 | 401/974 | 432/1363 | 557/2146 | 374/2118 | 505/5187 |

## Threshold

- Bordering regions: off in every size bin below 1 cell, never between 1 and 10 cells (0 of 144). 1 of 4374 regions above 10 cells is off.
- Separate landmass, `component_scaling="flow"`: never off, down to 0.03 cells. Such a region is sized directly and is not limited by the grid. With `"none"` it is off only below 0.7 cells.
- Bundled data: the share off falls with size without a step. Counties and world runs that end at the iteration limit also leave large regions off, so above 1 cell a failure cannot be attributed to the grid.

The threshold is 1 cell. Below it a region does not necessarily fail; the warning counts only those that are off.

## Scope

- The check runs after the run, once per ladder, on the grid of the last level that ran.
- On the sphere the cell is the cell at the equator, as in the existing resolution warning.
- The existing warning before the run (smallest target below 2.5 cells) also fires on runs that converge. It is unchanged.

## Small inputs on the sphere

Two adjacent squares of weights 1 and 2 in EPSG:3857, default options. Areas over target; the target is that of the smaller region.

| Side | Target in cells | Sphere | Flat (`projection="auto"`) | Warning |
|---|---|---|---|---|
| 10 m | 3e-9 | stalled, 1.17 and 0.58 | converged | yes |
| 1 km | 3e-5 | stalled, 1.50 and 0.75 | converged | yes |
| 100 km | 0.27 | converged, 1.04 and 0.94 | converged | no |
| 1000 km | 27 | converged, 1.00 and 1.01 | converged | no |

The grid of the sphere covers the whole globe, so on the sphere the message names a flat projection for a local input. A Voronoi premorph on the sphere shows the same warning.
