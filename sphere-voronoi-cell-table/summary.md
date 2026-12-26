---
title: "Voronoi on the sphere: a table of cells as input"
description: The union of the regions no longer has gaps of rounding size
kind: pr
pr: 477
url: https://github.com/bright-fakl/carto-flow/pull/477
topic: voronoi
project: carto-flow
branch: fix/sphere-land-precision
base: main
date: 2026-12-25
related: map-model-step8-voronoi-map-pr, sphere-voronoi-island-borders
before: a second cartogram of the cell table raises GEOSException
after: it runs
inputs: US states and world countries, projection="sphere", default options
---

## Cause

The cells of a result are computed one by one, so the points of a border that two cells share differ by rounding. The
union of the 49 cells of the US states then has 497 holes, each about 4e-10 degrees wide or less. Clipping such a
polygon to the bounds of a cell gives a ring of 3 points, and GEOS raises `GEOSException`.

## Fix

The union of the regions, from which the land is made, is taken at a precision of 1e-9 degrees (0.1 mm). Points that
differ by rounding fall on one point. The union of the pieces of a cell already used this precision. The fix applies to
any input whose neighbors differ by rounding.

## Figures

The red dots mark the holes of the union before the change. Dotted lines on the right are the input outlines. The
second row is enlarged.

![Input, holes before the change, second cartogram](cells.png)

## Measures

| Case | Before | After |
|---|---|---|
| Second cartogram of the cell table, US states | `GEOSException` | mean area error 0.001 % |
| Second cartogram of the cell table, world countries | not run | mean area error 0.002 % |

For other inputs (US states, world countries with several weights and boundaries) the cells are the same as before,
except with premorph, where single cells differ by up to 0.9 % of their area.

## Left out

The cell table still warns that rows share edges that do not match: the cells of a result are not an exact coverage.

## Limit with premorph

Limit: the cell table of a world cartogram computed with premorph=True (by population or GDP) cannot be used as input yet. It raises ValueError (invalid geometry, self-intersection): the cells are valid in longitude and latitude, but one is invalid once the input check projects it to the plane. The runs for the world countries above are without premorph.
