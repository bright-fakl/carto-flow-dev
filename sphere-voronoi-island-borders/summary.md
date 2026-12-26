---
title: "Voronoi on the sphere: tiny regions on an island reach their areas"
description: The area solve measures every stretch of land along a border between two cells
kind: pr
pr: 476
url: https://github.com/bright-fakl/carto-flow/pull/476
topic: voronoi
project: carto-flow
branch: fix/sphere-boundary-derivative
base: main
date: 2026-12-25
related: map-model-step8-voronoi-map-pr, sphere-voronoi-cell-table
before: two equal tiny regions on a detached island end up to 32 % off their areas
after: they reach their areas (0.002 % or less)
inputs: four boxes and two tiny regions on a small detached island (issue 474), US states, world countries, default options
---

## Cause

The area solve takes Newton steps. Their derivative weighs the border between two cells by its length on the land.
That length was sampled: a border was cut into pieces of 0.5 degrees, and a piece counted if its middle point was on
the land. A border on an island shorter than a piece could count as absent. Such a cell had a derivative of 0, the
solve could not move it, and it ended off its target. Whether the middle point fell on the land depended on details of
the input such as the spacing of its points.

## Fix

The length is integrated over every stretch of the border between two coast lines, which the area computation already
finds.

## Figures

![Input outline, before and after](whole.png)

The red box marks the island. The two tiny cells lie in its southeast corner:

![East coast of the island: input outline, before and after, for three spacings of the input points](island_zoom.png)

## Measures

| | before | after |
|---|---|---|
| Issue case, largest error, input points at corners only / every 2 / every 0.2 degrees | 7.1 / 16.3 / 31.8 % | 0.002 % or less |
| 84 island cases (6 positions, 7 weight sets, 2 spacings) above 1 % | 2 | 0 |
| Derivative against finite differences, US states, largest relative error | 0.04 | 3e-6 |
| Derivative against finite differences, world countries, largest relative error | 1 | 3e-6 |

## Effect on other results

The solve takes different steps, so results on the sphere differ within its tolerance. Difference between before and
after, share of a cell's area:

| Case | Median | Largest | Mean area error before / after | Largest area error before / after |
|---|---|---|---|---|
| US states, equal weights | 0.48 % | 0.69 % | 0.004 / 0.10 % | 0.02 / 0.24 % |
| World, equal weights | 0.005 % | 0.03 % | 0.002 / 0.0002 % | 0.02 / 0.006 % |
| World by population | 0.08 % | 15 % | 0.023 / 0.008 % | 0.22 / 0.18 % |
| World by GDP | 0.004 % | 0.35 % | 0.010 / 0.013 % | 0.21 / 0.23 % |
| World by population, premorph | 0.002 % | 26 % | 0.004 / 0.0002 % | 0.18 / 0.02 % |
| World by population, boundary="bbox" | 0 | 0 | 0.004 / 0.004 % | 0.07 / 0.07 % |

The largest differences are in single small cells. Run times are similar (3 to 12 s).

The US states with equal weights end further from their targets than before, inside the tolerance of the solve.
