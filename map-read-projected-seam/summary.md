---
title: Reading projected input across longitude 180
description: Projected input read straight onto the sphere now takes the added points of each edge from the line of a region that has the edge, so neighbors across longitude 180 get their own areas.
kind: pr
pr: 445
url: https://github.com/bright-fakl/carto-flow/pull/445
issue: 444
topic: flow, infra
project: carto-flow
branch: fix/read-projected-seam
base: main
date: 2026-12-24
before: origin/main @ f8bf078
after: fix/read-projected-seam @ 395dfe7
inputs: two boxes that meet at longitude 180 (-10 to 10 and 40 to 80 degrees latitude), bundled world countries and US states; equal-area, Equal Earth and Mollweide coordinates
---

## What was wrong

On the sphere, identical points become one point, and one position in the input coordinates was kept for it. In a projection the two sides of longitude 180 are far apart. The points added every 25 km along the edges of
the other region were placed between the kept positions, along a line across the whole map.

```python
import geopandas as gpd
from shapely.geometry import box
from carto_flow._map import SPHERE, read  # internal
from carto_flow.geo_utils import equal_area_crs

regions = gpd.GeoDataFrame(geometry=[box(170, -10, 180, 10), box(-180, -10, -170, 10)], crs="EPSG:4326")
regions = regions.set_geometry(regions.segmentize(1.0))
m = read(regions.to_crs(equal_area_crs()), SPHERE)
m.areas()  # before: the second region about 170 times too large
```

## Change

Only `_map/read.py`. The straight line of every edge of projected input (its length and added points) is taken from the two input coordinates of one ring that walks it, not from the positions kept for its end points.

## Before and after

![Edges of the maps read onto the sphere, drawn in longitude and latitude](figure.png)

Drawn in longitude and latitude; edges that cross longitude 180 are left out of the drawing. Left: the input in longitude and latitude. Middle and right: the same input in equal-area coordinates, before and after.

## Measured

| Input, read onto the sphere | Before | After |
|---|---|---|
| Two boxes, equal-area: areas (million km²) | 2.45 and 424.33 | 2.45 and 2.45 |
| Two boxes, equal-area: points | 3,687 | 499 (99 of the input, 400 added) |
| Sphere flow workflow on them: added points marked | 392 | 400 |
| World, equal-area: total area (million km²) | 646.90 | 147.36 |
| World, Equal Earth: total area (million km²) | 646.90 | 147.36 |

- World after the change: every region is within 0.14 % of its area from longitude/latitude input (median 0.003 %). The difference is that edges are straight lines of the input's projection.
- Bit-identical before and after, on the sphere and in another projection: all longitude/latitude input, and the US states in every coordinate system tried.
- No library call changes its results: the flow reads projected input only to mark which points were added.

## Not covered

Seen while testing; the same before the change.

- World in a projection read onto the sphere: the 360 vertices along the South Pole come back up to 3·10⁻⁶ degrees from the pole, outside the 10⁻⁹ degrees within which a latitude counts as the pole, so they stay separate points. No noticeable effect on areas.
- Reading into a plane whose edge separates the two neighbors gives each shared point one position, so one region is wrong. Longitude/latitude input does this too.
- Mollweide input with vertices on longitude 180 is rejected as outside the projection.

Figure script: `scripts/figure.py`.
