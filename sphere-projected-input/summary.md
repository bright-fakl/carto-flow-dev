---
title: "Projected input with polygons at a pole or at longitude 180"
description: Why the world in an equal-area projection was rejected on the sphere (issue 505), the fix, figures and checks.
kind: pr
pr: 508
url: https://github.com/bright-fakl/carto-flow/pull/508
status: open
topic: flow, voronoi, symbol
project: carto-flow
date: 2026-12-26
related: sphere-output-valid
---
Issue [505](https://github.com/bright-fakl/carto-flow/issues/505), PR [508](https://github.com/bright-fakl/carto-flow/pull/508).

**Cause.** The sphere methods read projected input through the inverse of its projection. Next to a pole that inverse is not exact: a vertex on the south pole came back as latitude -89.999993 (Equal Earth) or -89.999998 (cylindrical equal-area, azimuthal). The reader takes a latitude within 1e-9 degrees as the pole, so the edges of Antarctica along the pole line were not joined, and what remained was an invalid polygon ("Too few points in geometry component"). On the outline of a map, the inverse also gave no position for some vertices (Mollweide, Robinson), which rejected the input as outside the area of the projection.

**Fix.** In the shared inverse (`geo_utils/sphere.py`), used by the reader of maps and by `to_lonlat`:

- A vertex next to a pole or to longitude 180 is put on it if the projected position of that place is the vertex (within 0.5 m for a pole, 1 mm for longitude 180).
- A vertex without a position on the outline of the map is read just inside it.
- The conversion of single shapes from local and per-tile projections detects a pole that its inverse misses.

Results for longitude and latitude input are identical on the world data.

## Figures

World by population with `projection="sphere"`, input in four projections; results are returned in the projection of the input. Antarctica is highlighted in the input. On `main`, flow and Voronoi fail for all four rows, and tiles fail for Mollweide and Robinson.

![World in four projections](world.png)

## Checks

Flow, Voronoi, symbols, tiles, compaction, noncontiguous and flow with `projection="auto"` on the world in 14 coordinate systems (longitude and latitude; cylindrical, pseudocylindrical, azimuthal, conic and interrupted projections).

| Input | `main` | this PR |
|---|---|---|
| Equal Earth, cylindrical equal-area, `+proj=laea` | flow, Voronoi (and compaction, where run) fail | run |
| Mollweide, Robinson | the sphere methods fail | run |
| Eckert IV, sinusoidal, equirectangular, Mercator, polar azimuthal | run | same results |
| cylindrical with central meridian 11° | flow, Voronoi, compaction and noncontiguous fail | unchanged |
| Goode (interrupted) | fails | unchanged |

**Results that differ from `main`** (all others are identical or differ by rounding, below 1e-6 m):

- Symbol cartograms of Equal Earth, cylindrical equal-area and `+proj=laea` input (hexagon symbols move by up to some hundred kilometers; up to 1900 km for `+proj=laea`). `main` read Antarctica as an invalid polygon and used it without a message; it is now valid, and the layout moves (the other regions are read as before).
- Symbol cartograms of input with central meridian 11°, which is torn (see below).

**Run time** (world, best of 7, `main` → this PR): reading is unchanged (108 to 116 ms for projected input); `to_lonlat` takes 115 to 124 ms → 124 to 130 ms.

## Open

- A projection whose map is cut inside a region (central meridian other than 0°, oblique aspects) tears that region in `to_crs`. The sphere methods read the torn outline as given; symbol and tile cartograms return without an error.
- Compaction of the world in `+proj=aea +lat_1=20 +lat_2=60` runs out of memory, on `main` and with the fix.
