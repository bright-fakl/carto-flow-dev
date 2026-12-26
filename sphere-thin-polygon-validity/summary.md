---
title: "Sphere: thin polygons near a pole are valid input"
description: A table that is valid in longitude and latitude is no longer rejected
kind: pr
pr: 483
url: https://github.com/bright-fakl/carto-flow/pull/483
topic: voronoi
project: carto-flow
branch: fix/sphere-read-keeps-valid
base: main
date: 2026-12-25
related: sphere-voronoi-cell-table
before: the cell table of a world cartogram with premorph raises ValueError (self-intersection) as input
after: it runs
inputs: world countries by population and GDP, projection="sphere", premorph=True
---

## Cause

With `projection="sphere"` the input is read into an equal-area plane, where each edge is a shortest path. The cell of
Chile has a part that is only meters wide near the south pole, with the points of its two sides at different places.
There the two paths cross. The table itself is valid in longitude and latitude.

## Fix

A polygon that is valid as given and crosses itself only in the plane is repaired where it is read. Only the invalid
parts of a multipolygon are touched. Rows that are invalid as given are rejected as before.

## Figures

Left: the input outlines, with the place of the crossing. Then the cells of the first cartogram, and the two sides
around the crossing before and after. One row per weight.

![Input, cells, crossing before and after](crossing.png)

## Measures

| Case | Before | After |
|---|---|---|
| Second Voronoi cartogram, table by population | `ValueError` | mean area error 0.001 % |
| Second Voronoi cartogram, table by GDP | `ValueError` | mean area error 0.003 % |
| Flow cartogram of either table | `ValueError` | converged |
| Compaction of either table | not measured | runs |

The repaired cell differs from the one read before by at most 2e-10 of its area. All parts are kept. Other rows are read
as before.

The runs after the change use cell tables made with [PR 477](https://github.com/bright-fakl/carto-flow/pull/477). The
second Voronoi run needs both PRs.
