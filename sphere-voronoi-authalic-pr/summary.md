---
title: "Voronoi on the sphere: cell areas on the ellipsoid (#304)"
description: A converged solution is refined with areas on the authalic sphere.
kind: pr
pr: 308
url: https://github.com/bright-fakl/carto-flow/pull/308
topic: voronoi
project: carto-flow
branch: fix/voronoi-sphere-authalic
base: perf/voronoi-sphere-cells
date: 2026-12-15 23:45
before: perf/voronoi-sphere-cells
after: fix/voronoi-sphere-authalic
inputs: the world and the most populous countries, weighted by population
---

## Changes

The area solve measured cells as on a sphere with the latitudes of the ellipsoid: cells near the poles came out too large and cells near the equator too small. A converged solution is now refined with areas on the authalic sphere, and `area_errors` are the errors on the ellipsoid.

| input | mean area error on the ellipsoid, before | after |
|---|---|---|
| world, `bbox` | 0.363 % | 0.013 % |
| world, `union` | 0.561 % | 0.561 % (refinement not kept: a small cell got worse) |
| 10 most populous, `union` | 0.370 % | 0.058 % |
| 15 most populous, `union` | 0.408 % | 0.183 % |
| 20 most populous, `union` | 0.332 % | 0.088 % |
| 25 most populous, `union` | 0.352 % | 0.059 % |
| 30 most populous, `union` | 0.768 % | 0.768 % |
| 35 most populous, `union` | 0.293 % | 0.024 % |
| 40 most populous, `union` | 0.370 % | 0.095 % |

Converting the input to the authalic sphere before the solve was tried and dropped: the `union` solve is sensitive to the shift, and the world went from converged to diverging.

## Figures

![errors](errors.png)

Area error of each cell on the ellipsoid, on the same color scale.
