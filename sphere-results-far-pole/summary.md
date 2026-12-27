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
Issue [513](https://github.com/bright-fakl/carto-flow/issues/513), PR [516](https://github.com/bright-fakl/carto-flow/pull/516). Based on PR [512](https://github.com/bright-fakl/carto-flow/pull/512).

**Cause.** A sphere result was converted to the projection of the input vertex by vertex. A conic projection draws one pole as a long arc, an azimuthal projection draws the point opposite its center as a circle: there, vertices a few kilometers apart on the earth are thousands of kilometers apart, and the straight segment between them leaves the edge. A vertex on a pole also had an arbitrary longitude, and the pole opposite the center of an azimuthal equal-area projection has no coordinates at all.

**Fix** (`geo_utils/projection.py`, all methods; also planar results returned in another projection, and symbol results, which did not use this conversion):

- Points are added on the shortest path of an edge whose straight segment is more than 1 km from it, or more than 10 m and enclosing more than 1 % of the square of the edge length in area on the earth.
- A vertex on a pole that is not drawn as one point takes the longitudes of its two neighbors.
- A pole without coordinates that is a circle on the map is taken 0.1 m beside it.
- A polygon valid in longitude and latitude but not in the projection is repaired when that changes its area by less than 1 %.
- A result that has no coordinates (the far pole of Lambert conformal conic) raises a `ValueError`; a region around the point opposite the center of an azimuthal projection gives a `UserWarning`.

## Figures

![Compaction of a sector](sector.png)

The result of the flow cartogram has almost no Antarctica, by its population.

![World flow cartogram](world.png)

## Numbers

Area of the returned polygon against its area on the earth, before (PR 512) and with this PR.

| case | before | this PR |
|---|---|---|
| sector to the south pole, compaction, `aea` | -9.1 % | +0.09 % |
| world flow in `aea`, Antarctica | +6.1 %, invalid | +1.1 %, valid |
| circle 30 km beside the far pole, `aea` | -34 % | +0.11 % |
| the same, north polar `laea` | -25 % | -0.15 % |
| circle 30 km beside the near pole, `aea` | +4.6 % | -0.003 % |
| cap around the far pole, `aea` | +0.003 % | -0.10 % |
| cap around the far pole, north polar `laea` | invalid, no coordinates | -0.29 %, valid |

Returned world results in `aea`, Equal Earth and cylindrical equal-area differ only in Antarctica and, in the flow cartograms, in Russia (area change below 0.04 %). US states in `EPSG:5070` are identical. Converting a world result takes up to 0.25 s longer.

## Open

- A region around the point opposite the center of an oblique or equatorial azimuthal projection cannot be a polygon there; it now warns.
- The conversion does not cut a polygon at the edge of a conic or cylindrical map with a central meridian other than 0.
- Edges along a pole are sampled every degree of longitude (PR 512), about 0.1 % of the area of a cap around the far pole. In `aea` this cap was closer before, where two errors canceled.
