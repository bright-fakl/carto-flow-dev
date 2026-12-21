---
title: Point input on the sphere
description: Symbol cartograms of points on the sphere follow the point-input design of PR 363: positions, a great-circle Gabriel graph, the area of the boundary on the earth, and polygon kinds with a sphere version.
kind: pr
pr: 348
url: https://github.com/bright-fakl/carto-flow/pull/348
topic: symbol
project: carto-flow
branch: feat/sphere-point-input
base: main
date: 2026-12-21
before: fig_before_after.png (left column)
after: fig_before_after.png (right column)
inputs: 243 world cities (load_sample_cities), size pop_max, packing and centroid layouts, projection="sphere", size_normalization="max"
---

# Point input on the sphere

## What changed

The first version of PR 348 turned every point into a spherical Voronoi cell of the boundary and ran the layouts on the cells. After PR 363 the point input is a step of its own, so the sphere is ported to it:

- `PointInput` on the sphere: positions (the points, in the equal-area plane of the sphere pipeline), adjacency, `total_area` (the area of the boundary on the earth), bounds, boundary, shape kind, and `sphere=True` with the boundary in longitude and latitude.
- Neighbors: the Gabriel graph by great-circle distance, limited to the boundary.
- `"cell"`: spherical Voronoi cells in the boundary (`_cells(..., derivative=False)`); `"disk"`: a spherical cap with the area of the symbols. Each kind in `SHAPE_STRATEGIES` is a `ShapeStrategy(plane, sphere)`, so no layout is named.
- Kept from the first version: `boundary` optional on the sphere (whole earth), `projection="auto"` from the extent of the boundary or the points, one point with the whole earth raises, longitude 180, coincident points.

## Why the Gabriel graph and not the cell adjacency

The plane rule of 363 is the Gabriel graph limited to the boundary, with no cells. Its great-circle analogue keeps the two geometries behind one rule and keeps neighbors independent of polygons (a layout without polygons never builds cells). The cell adjacency would also need the cells of the whole boundary to be built for layouts that read none. The Gabriel edges are a subset of the spherical Delaunay edges, that is of the cell borders, which a test checks. The candidates are the convex hull of the unit vectors; the diametral disk test is `v_k . m > |v_i + v_j| / 2` with `m` the midpoint of the arc, so no trigonometry and no seam at longitude 180 or at the poles. Points on a plane through the sphere (one great circle, one latitude circle) have no hull volume, so every pair is tested.

## Results

243 world cities, packing and centroid layouts, `size_normalization="max"`. Left column: first version of the PR (cells as regions); right column: now. The input points are the black dots.

![Before and after](fig_before_after.png)

Median shift of a symbol from its point, in radii of the mean symbol (area of the earth divided by the number of points):

| Layout | Before | After |
| --- | --- | --- |
| centroid | 0.03 | 0.03 (identical) |
| packing | 3.99 | 3.42 |

The centroid layout never read the neighbors in a way that changed, so it is identical. The packing result differs because its neighbors are now the Gabriel graph and not the cell adjacency. The packing symbols gather in one region (north) in both versions. The cause was not investigated; it is not tied to the neighbors and is not changed here.

Run time of the packing run: 18 s before, 11 s after (no cells are built). The graph of 1000 random points on the earth takes 0.05 s.

## Representative code

```python
from carto_flow.data import load_sample_cities
from carto_flow.symbol_cartogram import create_symbol_cartogram

cities = create_symbol_cartogram(
    load_sample_cities(), "pop_max", layout="packing", projection="sphere", size_normalization="max"
)
```

## Checks

- `tests/test_symbol_point_input.py` and `tests/test_symbol_point_shapes.py`: 115 pass. New: the parametrized test over every layout with a sphere mode and every kind it reads; a layout without a sphere mode raises; the sphere neighbor graph (longitude 180, pole, a point in the disk of an arc, boundary gap, coincident points, a great circle, edges are borders of two cells); caps with the area of the symbols at longitude 180 and next to a pole; cells fill the earth; normalization by the area of the boundary on the earth; `collapse_group` weights.
- Earlier sphere, landmark, flow-density, tiles-input and Voronoi-sphere tests pass; docstring examples of `symbol_cartogram` and `gabriel.py` run; mypy and pre-commit are clean.
- Polygon input and point input in the plane: their tests are unchanged and pass.

## Not covered

- Tiles on the sphere (no sphere mode, raises as before).
- No layout reads polygons on the sphere today, so the sphere versions of `"cell"` and `"disk"` are tested directly and through `prepare_layout_data`, not through a layout.
- The boundary is read in longitude and latitude with edges as for polygon input; the arcs are tested against it by sampling every 0.25 degrees, so a boundary feature narrower than that can be missed.
- Full test suite: left to CI.

## Decisions for the user

1. Size of the symbols when the boundary is the whole earth: unchanged. Similar sizes overlap and a warning reports the pairs.
2. Packing on the whole earth collects the symbols into one region (north in this example). Both versions do it, so it is not caused by this change; the cause was not investigated.
