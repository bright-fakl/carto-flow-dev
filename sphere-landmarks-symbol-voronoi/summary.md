---
title: Landmarks of symbol and Voronoi cartograms on the sphere
description: landmarks= now works with projection="sphere" in create_symbol_cartogram and create_voronoi_cartogram.
kind: pr
pr: 350
url: https://github.com/bright-fakl/carto-flow/pull/350
topic: sphere
project: carto-flow
branch: feat/sphere-landmarks-symbol-voronoi
base: main
date: 2026-12-19
before: both functions raised ValueError for landmarks on the sphere
after: landmarks end in the cell or symbol of their region, across longitude 180 and the poles
inputs: load_world() (pop_est); US states 2020 census, as is and after a flow morph
---

## Method

Per region: the region and its landmarks in an equal-area projection centered on the region, the cell or symbol in one
centered on the cell, the planar mapping between the two, and back. Directions are carried along the great circle
between the two centers, so that they stay right at a pole.

```python
result = create_voronoi_cartogram(world, weights="pop_est", landmarks={"cities": cities})
result.landmarks["cities"]
```

## Figures

Dots per region: red north, blue east, green south, orange west of its middle; purple squares are polygon landmarks.
There is no earlier result on the sphere to compare with, so the US figures compare with the flat computation.

World, Voronoi:

![world Voronoi](world_voronoi.png)

World, symbols:

![world symbols](world_symbol.png)

US states, flat map and sphere:

![US](us.png)

US states after a flow morph:

![US morphed](us_morph.png)

## Checks

- Every point and polygon landmark of these runs lies in the cell or symbol of its region, and every polygon is valid.
- With cells equal to the regions, landmarks on main parts move by less than 1 km (north pole, split at 180,
  longitudes beyond 180).
- A region moved over the north pole keeps the positions of its landmarks relative to its shape.

## Limits

- Landmarks of a region that covers more than half of the earth stay where they are, with a warning.
- Islands under 2 % of their region are placed like the nearest point of the main part, as on the flat map.
