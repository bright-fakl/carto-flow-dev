---
title: Exact and faster shrink for circles, squares and hexagons
description: Convex polygons with an incircle shrink to scaled copies, without a width search.
kind: pr
pr: 340
url: https://github.com/bright-fakl/carto-flow/pull/340
topic: proportional cartogram
project: carto-flow
branch: feat/scaled-core
base: main
date: 2026-12-19
before: Every shape searches for the width of an inward buffer
after: Convex polygons with a circle touching every side are scaled about its center
inputs: Population of the 49 states as circles, squares and hexagons, three parts
---

![shrink before and after](compare.png)

The test is on the geometry, not on the layout that made it:

```python
# center c and radius r with normal . c + r = offset for every side of a convex polygon
system = np.column_stack([normals, np.ones(len(normals))])
solution = np.linalg.lstsq(system, offsets, rcond=None)[0]
qualifies = np.all(np.abs(system @ solution - offsets) <= 1e-9 * solution[2])

# then the core with a given area is
factor = np.sqrt(target / geom.area)
core = affinity.scale(geom, factor, factor, origin=tuple(center))
```

| Symbols | Qualify | Before | After | Largest area error before | after |
|---|---|---|---|---|---|
| Circles | 49 of 49 | 0.28 s | 0.03 s | 0.23 % | 0 |
| Squares | 49 of 49 | 0.24 s | 0.03 s | 1.06 % | 0 |
| Hexagons | 49 of 49 | 0.23 s | 0.03 s | 0.28 % | 0 |

Parts differ from the previous ones by at most 0.56 % of the shape's area.

## Radial slices: measured, not built

Where a polygon has one ring and all of its outline faces the centroid, the area from a start ray grows edge by
edge and linearly along each edge. The cut points then follow without a search, and a slice is the centroid plus a
stretch of the outline, without an intersection.

```python
triangles = (r[:-1, 0] * r[1:, 1] - r[:-1, 1] * r[1:, 0]) / 2  # r: vertices around the centroid, counterclockwise
qualifies = np.all(triangles >= 0)
cumulated = np.concatenate([[0.0], np.cumsum(triangles)])
k = np.searchsorted(cumulated, target, side="right") - 1
point = r[k] + (target - cumulated[k]) / triangles[k] * (r[k + 1] - r[k])
```

| Shape, parts | Current | Prototype |
|---|---|---|
| Circle, 3 / 10 | 1.6 / 3.9 ms | 0.24 / 0.56 ms |
| Hexagon, 3 / 10 | 1.9 / 5.6 ms | 0.23 / 0.54 ms |
| Square, 3 / 10 | 1.8 / 6.8 ms | 0.23 / 0.54 ms |
| 300 qualifying counties, 3 | 644 ms | 71 ms |

The slices agree with the current ones to about 4e-8 of the area. 3 of 49 states and 795 of 3108 counties qualify.
