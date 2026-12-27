---
title: "Sphere methods reject projected input that reprojection has torn"
description: Why symbol and tile cartograms returned wrong areas for to_crs output with a shifted central meridian or oblique aspect (issue 509), why such input is rejected and not rejoined, and checks.
kind: pr
pr: 509
url: https://github.com/bright-fakl/carto-flow/issues/509
status: open
topic: flow, voronoi, symbol
project: carto-flow
date: 2026-12-26
related: sphere-projected-input
---
Issue [509](https://github.com/bright-fakl/carto-flow/issues/509). The branch is based on PR [508](https://github.com/bright-fakl/carto-flow/pull/508).

**Cause.** `to_crs` moves the vertices of a polygon and keeps its edges straight. It does not split a polygon at the edge of the map. With a central meridian other than 0, an oblique aspect or an interrupted projection, an edge between the two sides of the map then runs across the whole map. The sphere methods read edges as given. Symbol and tile cartograms accept overlapping regions, so they ran on such input; flow, Voronoi and compaction rejected some cases because of the overlap.

**Fix.** The shared reader of maps (`_map/read.py`) rejects, for a computation on the sphere with projected input, and names the rows:

- an edge for which the path through the middle of its straight line is more than 3 times as long as the shortest path between its ends (and 1 degree longer), unless both ends lie on the edge of the map (rectangle around the world, outline of the map);
- a polygon whose outline lies within 80 degrees of a point and which holds another region farther from that point (a region around the point opposite the center of an azimuthal projection, which turns inside out).

Voronoi with `validate=False`, which did not use this reader for the input, calls the same check.

## Reject or rejoin

The input is rejected.

- The coordinates do not determine the meaning. A rectangle in projected coordinates that spans 340 degrees of longitude has the same vertices as a torn region 20 degrees wide.
- A ring around the point opposite the center of an azimuthal projection bounds two areas of the sphere. Which one is meant is not in the projected coordinates.
- Reading torn edges as shortest paths needs the inside of every ring to be determined again, and rests on the detection above. A wrong detection would then change the geometry without a message.
- Converting the torn data back to longitude and latitude does not help in general: regions split at longitude 180 come back with vertices on the wrong side (8 of 9 torn projections of the world tested). The data from before the projection is correct input.

## Figures

World by population. Columns: the projected input, how `main` reads it on the sphere (equal-area plane), the symbol cartogram `main` returns for it, and the cartogram from longitude and latitude. With the fix, all three inputs raise an error.

![Torn input](torn.png)

## Checks

**Torn input** (world and US states in up to 40 projections each, those with finite coordinates). Largest area ratio error of a region as `main` reads it, for the rejected cases:

| Input | error on `main` |
|---|---|
| `+proj=cea`, central meridian 11 / 150 / -100 | 54 / 223 / 2595 |
| `+proj=moll +lon_0=150`, `+proj=eqearth +lon_0=90` | 223 / 24333 |
| `+proj=sinu +lon_0=-60`, `+proj=eqc +lon_0=180` | 1730 / 2009 |
| `+proj=laea +lat_0=40`, `+proj=aeqd +lat_0=40` | 1838 / 1836 |
| US states, `+proj=aeqd +lat_0=-30 +lon_0=100` | 3350 |
| Goode (`+proj=igh`) | already rejected, with a message about the area of the projection |

No accepted case of these has an area error above 0.16 (a ratio of 1.16); the largest is a small island in `+proj=laea`.

Coarse outlines near the far side of an azimuthal projection are rejected by the same rule, as the world simplified to 1 or 5 degrees in `+proj=laea +lat_0=52 +lon_0=10` or `+proj=aeqd +lat_0=90`; `main` reads New Zealand and Antarctica there with areas 3 to 2300 times the correct ones.

**Valid input.**

| Input | rejected |
|---|---|
| World in projections that do not cut a region, and in 10 projections in the tests | 0 |
| 300 random longitude and latitude boxes that do not cross the cut, per case: 13 projections with random central meridians, vertex spacing 1, 5, 30 degrees and corners only | 0 |
| Outlines of the whole map, rectangles around the world, disks of an azimuthal map | 0 |
| 4-corner rectangles in projected coordinates up to 60 % of the map: cylindrical equal-area, equirectangular, Mercator, conic, stereographic, Mollweide, orthographic | 0 |
| The same, larger: cylindrical equal-area and equirectangular (spans above about 270 degrees) | 90 to 110 of 300 |
| The same in Robinson and azimuthal projections, near the far side of the map | 1 to 4 per case of 3 to 169 |

The rejected rectangles have an edge that runs far from the shortest path between its corners. The same edge in longitude and latitude is rejected above 180 degrees of span. Points along the edge make the input valid.

**Run time** of the check: 0.02 s for the world (14 500 vertices), 0.1 s for 98 000 vertices, 0.4 s for the US counties (194 000 vertices). Reading the same input takes 0.2 to 0.8 s.

## Open

- A region around the point opposite the center of an azimuthal projection that is the only region, or holds no other one, is read as the projected coordinates say (inside out).
- A projected computation in another projection (`projection="EPSG:8857"` with torn input) and `to_lonlat` are not checked.
- A polygon that covers more than half of the earth and overlaps other regions, such as a background disk in a polar projection, is rejected as inside out.
