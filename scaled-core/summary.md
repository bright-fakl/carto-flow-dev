---
title: Faster shrink and radial slices for circles, squares and other regular shapes
description: Scaled copies for shrink and direct radial slices, chosen by a test on the geometry.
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

## Radial slices

![radial slices before and after](radial.png)

```python
# qualifies: one ring, and no triangle from the centroid to a side has negative area
triangles = (v[:, 0] * w[:, 1] - v[:, 1] * w[:, 0]) / 2  # v, w: ends of the sides, counterclockwise
cumulated = np.concatenate([[0.0], np.cumsum(triangles)])

# the point up to which the area from the first vertex is `area`
k = np.searchsorted(cumulated, area, side="right") - 1
point = v[k] + (area - cumulated[k]) / triangles[k] * (w[k] - v[k])
```

| `split(strategy="radial")`, five parts | Before | After |
|---|---|---|
| 49 circles | 0.12 s | 0.04 s |
| 49 hexagons | 0.22 s | 0.04 s |
| 300 qualifying counties | 1.15 s | 0.28 s |

The parts agree with the previous ones to within 3e-8 of the shape's area. 3 of 49 states and 795 of 3108 counties
qualify. `radial_treemap` does not use this path.

## Rings at once

For a shape with an incircle, `shrink` builds the core and all shells in one step, without peeling or `difference`:

```python
factors = np.sqrt(np.cumsum(fractions))  # core first
rings = [center + f * (outline - center) for f in factors]
parts = [Polygon(rings[0])] + [Polygon(outer, [inner[::-1]]) for inner, outer in zip(rings, rings[1:])]
```

A 64-vertex circle: 0.48 to 0.36 ms for three parts, 1.19 to 0.57 ms for ten. The parts agree with the peeled ones.
