---
title: "Sphere results in a projection follow their edges near the far pole"
description: Results converted vertex by vertex to a conic or azimuthal projection had wrong areas and invalid polygons where the projection stretches the earth (issue 513); cause, fix, figures and numbers.
kind: pr
pr: 516
url: https://github.com/bright-fakl/carto-flow/pull/516
topic: flow, voronoi, symbol
project: carto-flow
date: 2026-12-27
related: sphere-compaction-conic-pole
---
Issue [513](https://github.com/bright-fakl/carto-flow/issues/513), PR [516](https://github.com/bright-fakl/carto-flow/pull/516). Compared with `main` after PR [512](https://github.com/bright-fakl/carto-flow/pull/512).

**Cause.** A sphere result was converted to the projection of the input vertex by vertex. A conic projection draws one pole as a long arc, an azimuthal projection draws the point opposite its center as a circle: there, vertices a few kilometers apart on the earth are thousands of kilometers apart, and the straight segment between them leaves the edge. A vertex on a pole also had an arbitrary longitude, and the pole opposite the center of an azimuthal equal-area projection has no coordinates at all.

**Fix** (`geo_utils/projection.py`, all methods; also planar results returned in another projection, and symbol results, which did not use this conversion):

- Points are added on the shortest path of an edge whose straight segment is far both from that path and from the edge as a straight line in longitude and latitude: more than 1 km, or more than 10 m and enclosing more than 1 % of the square of the edge length in area on the earth.
- A vertex on a pole that is not drawn as one point takes the longitudes of its two neighbors.
- A pole without coordinates that is a circle on the map is taken 0.1 m beside it.
- Results are not repaired: an invalid result stays invalid.
- A result that has no coordinates (the far pole of Lambert conformal conic) raises a `ValueError`; a region around the point opposite the center of an azimuthal projection gives a `UserWarning`.

## Figures

![Compaction of a sector](sector.png)

The result of the flow cartogram has almost no Antarctica, by its population.

![World flow cartogram](world.png)

## Numbers

Area of the returned polygon against its area on the earth, before and with this PR.

| case | before | this PR |
|---|---|---|
| sector to the south pole, compaction, `aea` | -9.1 % | +0.09 % |
| world flow in `aea`, Antarctica | +6.1 %, invalid | +0.67 %, invalid |
| circle 30 km beside the far pole, `aea` | -34 % | +0.11 % |
| the same, north polar `laea` | -25 % | -0.15 % |
| circle 30 km beside the near pole, `aea` | +4.6 % | -0.003 % |
| cap around the far pole, `aea` | +0.003 % | -0.10 % |
| cap around the far pole, north polar `laea` | invalid, no coordinates | -0.29 %, valid |

World flow results change in Antarctica (`aea`) and slightly in Russia (`aea`, Equal Earth: below 0.03 %). US states in `EPSG:5070` are identical.

Antarctica of the world flow cartogram stays invalid in `aea`: parts of it are squeezed into thin slivers near 88° south, whose boundaries cross when their edges are read as shortest paths, though the polygon is valid in longitude and latitude.

## Run time and memory

Time in seconds and peak memory in MB, `main` → this branch (conversion only, two threads; memory is the peak of the process).

| result | returned in | time | peak |
|---|---|---|---|
| world, sphere | `aea` | 0.31 → 0.31 | 340 → 341 |
| world, sphere | north polar `laea` | 0.34 → 0.35 | 343 → 343 |
| world, sphere | oblique `laea` | 0.15 → 0.18 | 339 → 339 |
| world, sphere | Equal Earth | 0.04 → 0.08 | 334 → 338 |
| world, sphere | cylindrical equal-area | 0.04 → 0.07 | 335 → 335 |
| counties (194 k points), sphere | `EPSG:5070` | 0.15 → 0.23 | 378 → 379 |
| counties, sphere | `EPSG:9311` | 0.24 → 0.46 | 380 → 381 |
| counties, sphere | Equal Earth | 0.14 → 0.29 | 377 → 377 |
| counties, sphere | cylindrical equal-area | 0.14 → 0.22 | 381 → 379 |
| symbols, world | `aea`, `laea`, Equal Earth, cylindrical | 0.003 → 0.015-0.034 | 275 → 282 |
| symbols, states | `EPSG:5070`, `9311` | 0.002 → 0.01-0.05 | 275 → 277 |
| 3108 circles of 64 points | `EPSG:5070` | 0.03 → 0.14 | 294 → 320 |
| 3108 circles | `EPSG:9311` | 0.07 → 0.31 | 295 → 321 |
| counties, planar computation in `EPSG:3857` | input projection | 1.03 → 1.18 | 305 → 328 |
| states, planar computation in another projection | input projection | 0.02 → 0.03 | 276 → 277 |

What remains is the test itself: every edge's midpoint is projected once to see whether its straight segment draws the edge. Symbol results returned projected input vertex by vertex before and were not tested at all.

## Open

- A region around the point opposite the center of an oblique or equatorial azimuthal projection cannot be a polygon there; it now warns.
- The conversion does not cut a polygon at the edge of a conic or cylindrical map with a central meridian other than 0.
- Edges along a pole are sampled every degree of longitude (PR 512), about 0.1 % of the area of a cap around the far pole. In `aea` this cap was closer before, where two errors canceled.
