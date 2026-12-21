---
title: A vertex on a pole converts to the longitudes of its edges
description: to_lonlat gave a vertex on a pole an arbitrary longitude; it now has the longitude of each of its two edges.
kind: pr
pr: 368
url: https://github.com/bright-fakl/carto-flow/pull/368
topic: sphere
project: carto-flow
branch: fix/pole-ring
base: main
date: 2026-12-21
before: origin/main (233c629)
after: fix/pole-ring
inputs: polygons with a corner or an edge on a pole in EPSG:3995, EPSG:3031 and polar LAEA; Antarctica; world data; US states
---

## What was wrong

A vertex on a pole has no longitude. `to_lonlat` used the value the inverse projection returns there (0 in most
projections), so the polygon was bounded by the wrong meridians and had a sliver along the pole.

```python
gdf = gpd.GeoDataFrame(geometry=[box(0, 0, 1e6, 1e6)], crs="EPSG:3995")
to_lonlat(gdf).total_bounds   # before: lon 0 to 180; after: lon 90 to 180
```

## What changed

A vertex on a pole becomes an arrival and a departure vertex at the longitudes of its two edges (read at a point of the
edge close to the pole). `_ring` turns the ring at the pole by the angle between the edges, instead of the shortest way
round. Vertices on a pole that carry their own longitudes (a pole drawn as a line) are kept. A hole that shares an edge
with the exterior is subtracted.

![corner, reflex corner, edge and hole at a pole](figs/fig_pole_cases.png)

Antarctica in south polar stereographic: the edge along the pole reaches -90 instead of -89.8.

![Antarctica](figs/fig_antarctica.png)

## Checks

- Converted back to the plane, each case covers the original polygon (symmetric difference below 0.1 % of the area).
- World data and US states are byte-identical to `main` in the projections listed in the PR, `split` True and False.
- Flow, Voronoi and symbol cartograms on the sphere with four regions touching the north pole: identical to `main`
  (flow within 1e-13, numba noise).
- Sphere tests of flow, Voronoi, symbol, compaction, landmarks and `geo_utils`: pass.

## Not covered

`densify=None` with an edge that passes through a pole between two vertices.
