---
title: Point input for symbol cartograms on the sphere
description: Points such as world cities can be placed with projection="sphere", with or without a boundary.
kind: pr
pr: 348
url: https://github.com/bright-fakl/carto-flow/pull/348
topic: symbol cartograms
project: carto-flow
branch: feat/sphere-point-input
base: main
date: 2026-12-19
before: Point input raised with projection="sphere"; world points needed a world projection and a hand-made boundary.
after: The packing and centroid layouts place point input on the sphere; without a boundary the area is the whole earth.
inputs: 40 large world cities with population, the 243 sample cities, Pacific points across longitude 180, polar points
---

```python
create_symbol_cartogram(cities, "pop", projection="sphere", size_normalization="max")
create_symbol_cartogram(points, "value", projection="sphere", boundary=polygon)
```

Each point gets its spherical Voronoi cell within the boundary. The cells give areas and neighbors as polygons do; symbols start at the points.

## World cities

Before is the closest possible run without the change: Equal Earth with a box of the whole earth as boundary. The plane does not join the two sides of longitude 180 and draws circles in the projection.

![cities](cities.png)

The default packing layout moves the symbols toward the mean direction of the symbols (compactness), here to the north. The centroid layout stays closer to the points.

## Cells

![cells](cells.png)

## Across longitude 180

![antimeridian](antimeridian.png)

## To decide: symbol size without a boundary

The scale follows the area of the earth, as the issue describes. The symbols then have to cover the whole earth under `"total"`, which cannot be done without overlap for similar sizes.

![scale](scale.png)
