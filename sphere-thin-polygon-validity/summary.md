---
title: "Sphere: thin polygons near a pole are valid input"
description: Points are added along the shortest paths where edges would cross in the computing plane
kind: pr
pr: 483
url: https://github.com/bright-fakl/carto-flow/pull/483
topic: voronoi
project: carto-flow
branch: fix/sphere-read-keeps-valid
base: main
date: 2026-12-26
related: sphere-voronoi-cell-table
before: the cell table of a world cartogram with premorph raises ValueError (self-intersection) as input
after: it runs; 6 (population) and 3 (GDP) points are added
inputs: world countries by population and GDP, projection="sphere", premorph=True
---

## Cause

A computation draws straight segments between the points it reads. On the sphere the segments are those of an
equal-area cylindrical plane, and a longitude and latitude edge shorter than 1 degree got no points in between. Such a
segment follows neither the straight line in longitude and latitude nor the shortest path. The cell of Chile has a part
that is only meters wide near the south pole, with the points of its two sides at different places, and there the
segments of the two sides cross.

## Fix

Where two edges of a region that is valid as given would cross, points are added on them along the shortest paths, the
documented reading of such edges, until they do not. Nothing is removed or repaired: rings and parts stay. The added
points are marked as added in the map, and neighbors share the edge and so the points.

- **Where.** In `read`, which the sphere computations of the Voronoi, flow, compaction and symbol functions use, and in
  the conversion to a flat projection, which all cartogram functions use.
- **What is not resolved.** After 10 doublings of the pieces (about 100 m apart) the edges keep the points they had. On
  the sphere the input check then raises `ValueError` and names the rows. In a flat projection the polygon stays invalid
  and the input check rejects it.

## Figures

Left: the input outlines, with the place of the crossing. Then the cells of the first cartogram, and the two sides
around the crossing before and after. One row per weight. The windows after the change are wider, to show the added
points.

![Input, cells, crossing before and after](crossing.png)

## Points and rings

The cell table as given, and as read on the sphere:

| Table | Parts | Rings | Coordinates given | Read before | Read after | Points added |
|---|---|---|---|---|---|---|
| By population, all rows | 397 | 408 | 54,155 | 54,031 | 54,037 | 6 |
| By population, Chile | 26 | 34 | 3,258 | 3,258 | 3,264 | 6 |
| By GDP, all rows | 422 | 437 | 48,319 | 48,105 | 48,108 | 3 |
| By GDP, Chile | 43 | 50 | 2,713 | 2,713 | 2,716 | 3 |

Reading joins the polygons that are cut at longitude 180, which gives 393 and 420 parts before and after the change.

## Runs

| Case | Before | After |
|---|---|---|
| Second Voronoi cartogram, table by population | `ValueError` | mean area error 0.001 % |
| Second Voronoi cartogram, table by GDP | `ValueError` | mean area error 0.003 % |
| Flow cartogram of either table | `ValueError` | converged |
| Compaction of either table | `ValueError` | runs |

## Limits

- The test is on the segments that are drawn, not on the shortest paths themselves. In the table by GDP the shortest
  paths of two pairs of edges of the Chile cell still cross, by up to about 150 m, while the drawn segments do not.
- The Chile cell of the table by GDP alone, in a polar azimuthal projection (also what `projection="auto"` picks for this
  one row), stays invalid: there the segments follow the paths closely, and the paths cross.
- A flat projection otherwise reads an edge as a straight line between its projected end points, not as the shortest
  path. Only the edges that would cross get points on the path.

## Run time and other results

Reading one of these tables on the sphere takes 0.34 to 0.48 s, against 0.22 to 0.30 s on `main`. Points are added only
where edges would cross, so the points read from an input without such edges are the same as before.
