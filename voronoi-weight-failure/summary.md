---
title: "Weighted Voronoi cartogram: areas with weights over orders of magnitude"
description: The power-diagram offset solve reaches the target areas when relaxation leaves generators with empty cells or on separate landmasses.
kind: pr
pr: 329
url: https://github.com/bright-fakl/carto-flow/pull/329
topic: voronoi cartogram
project: carto-flow
branch: fix/voronoi-weight-failure
base: main
date: 2026-12-16
before: "`create_voronoi_cartogram` with `weights` and the default 30 relaxation steps ended with a mean area error of 697 % for the Texas counties by population."
after: The same run reaches its areas (mean error 0.00 %). Other inputs that failed (Michigan and California counties, Florida counties with `premorph`) reach them too.
inputs: US county outlines of Texas, Michigan, California and Florida sized by population, default `VoronoiOptions`; district and world inputs in the table.
---

## Cause

After the relaxation steps the generators are at positions where 11 to 18 power cells are empty (Texas, step 8). The solve raised the offset of each empty cell, which emptied other cells in turn, and stopped with empty cells left; Newton steps never change an empty cell. Failures at other inputs: a generator on a landmass of its own (an island, or Florida's Keys after `premorph`) has a flat area until its cell reaches other land, and its unreachable area made the step blow up.

## Change

- If the cell-by-cell fix leaves empty cells and the solve does not converge, it restarts from the smallest offsets that keep every generator inside its own cell.
- The Newton step leaves out the part of the residual that offsets cannot change for a group of cells, and moves a cell without an edge inside the boundary by its own residual, enlarging that move until a step is accepted.

## Results

Metric: relative area error of each output cell against its weight share of the output area, over all cells. Mean, maximum, and cells off by more than 5 % or without area.

| Input | Before | After |
|---|---|---|
| Texas counties | mean 697 %, max 23,541 %, 251 cells > 5 %, 15 without area | mean 0.00 %, max 0.3 %, 0, 0 |
| Michigan counties | mean 93 %, max 1,883 %, 76 cells > 5 % | mean 0.02 %, max 0.3 %, 0 |
| California counties | mean 134 %, max 1,802 %, 52 cells > 5 % | mean 0.01 %, max 0.3 %, 0 |
| Florida counties, `premorph` | mean 34 %, max 348 %, 34 cells > 5 % | mean 0.01 %, max 0.3 %, 0 |
| World countries, `premorph` | mean 7.2 %, max 598 %, 15 cells > 5 % | mean 2.6 %, max 99.9 %, 12 cells > 5 % |
| World countries | mean 304,543 %, 175 cells > 5 %, 90 without area | mean 17,215 %, 157 cells > 5 %, 36 without area |

Unchanged (mean at most 0.12 %, identical before and after): Florida, Georgia, Virginia, New York, Kentucky, Montana and Louisiana counties with and without `premorph` where they already reached their areas; Texas, California, New York, Florida and Pennsylvania congressional districts, with and without `premorph`.

The world countries are not solved: the smallest weight is a share of 2e-8 of the total, and 36 cells still end without area without `premorph`. With `premorph` the remaining cells are those with the smallest weights (shares of 1e-8 to 1e-4). Both runs warn and report `converged = False`.

Color is the area error, clipped at 10 %.

## Figures

![Texas counties: input outline, before, after](texas.png)

![Michigan counties: input outline, before, after](michigan.png)

![California counties: input outline, before, after](california.png)

![Florida counties with premorph: input outline, before, after](florida-premorph.png)
