---
title: "Sphere cartograms: regions larger than half of the earth (G16, part 2)"
description: Correct areas, and errors that name the regions where no centered projection can hold them.
kind: pr
pr: 302
url: https://github.com/bright-fakl/carto-flow/pull/302
topic: infra
project: carto-flow
branch: fix/sphere-large-regions
base: chore/sphere-helpers
date: 2026-12-15 17:00
before: chore/sphere-helpers base, main @ 54acc5c
after: fix/sphere-large-regions @ 9d79468
inputs: an ocean around a box of land in four parts
---

## Changes

With `projection="sphere"`, a region that covers more than half of the earth, such as an ocean with the continents cut out:

| | before | after |
|---|---|---|
| `geodesic_area` of the ocean (true share 73 %) | -27 % | 73 % |
| noncontiguous, partition, dot density | drawn at a wrong size, or an odd error | `ValueError` naming the rows, suggesting to split them or to use `projection=equal_area_crs()` |
| compaction | `IndexError` | `ValueError` naming the touching regions, suggesting to project the data first |
| flow cartogram | correct | unchanged |
| Voronoi | correct with three or more regions | unchanged |
| symbol layouts | clear error when a symbol is too large | unchanged |
| tiles on data that fills the map | "lattice window has 5 tiles for 13 needed" | the same, with the suggestion of `tile_scale` below 1 |

Known limit, not changed: with only two regions that cover the whole earth, the spherical Voronoi cells are two hemispheres whatever the weights, and the result is reported as not converged.

## A noncontiguous cartogram of an ocean and four land regions

![ocean](ocean.png)

The ocean has the value 4 and each land region 1. On `main` the ocean is missing from the result. With this pull request
`projection="sphere"` raises an error, and the middle panel's call is replaced by the projection that the error suggests.
