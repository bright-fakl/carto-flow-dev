---
title: "Compaction of conic input ran out of memory"
description: The straight lines between points on the pole arc of a conic projection left 360 slivers in Antarctica (issue 510); cause, fix, figures and numbers.
kind: pr
pr: 512
url: https://github.com/bright-fakl/carto-flow/pull/512
status: open
topic: compaction, voronoi, symbol
project: carto-flow
date: 2026-12-26
related: sphere-projected-input
---
Issue [510](https://github.com/bright-fakl/carto-flow/issues/510), PR [512](https://github.com/bright-fakl/carto-flow/pull/512).

**Cause.** A conic projection draws the south pole as an arc. `to_lonlat`, which converts projected input for the sphere methods, adds points every 25 km along the straight edges of the input, also along the straight line between two vertices on that arc. Those two vertices are one point on the earth, and the line between them leaves it by up to 68 km. In `+proj=aea` input, Antarctica had 360 such edges, each cutting a thin sliver out of the polygon at the pole (7,729 vertices instead of 1,374 in longitude and latitude).

The slivers were meshed as 361 rings with 9,863 vertices, all within 68 km of the pole, while the mesh spacing of Antarctica is 175 km. The compaction stores every vertex-edge pair closer than two spacings, so all edges paired with all edges: 10^8 candidate pairs.

**Fix.**

- `to_lonlat` adds no points to an edge between two vertices on the same pole where the projection draws the pole as a curve. The edge runs along the pole, as the reader of maps already takes it.
- The way back does the same in reverse: a result returned in a conic projection gets points along the pole where an outline runs along it. Before, a straight line joined the two ends, for a region around the pole across the whole map.

## Figures

Antarctica of the `+proj=aea` input, converted to longitude and latitude, seen from above the south pole.

![Antarctica at the pole, before and after](pole.png)

World compaction with `projection="sphere"`. On `main` the second input runs out of memory.

![World compaction from two inputs](world.png)

## Numbers

World data, `compact_coverage(..., projection="sphere")` under a 4.5 GB address space limit.

| Input | `main`: time, peak memory | this PR: time, peak memory | largest area error |
|---|---|---|---|
| `+proj=aea` | out of memory | 50 s, 524 MB | 0.07 % |
| `+proj=eqdc` | not run | 55 s, 522 MB | 0.08 % |
| longitude and latitude | 71 s, 569 MB | 51 s, 499 MB | 0.07 % |
| Equal Earth | 53 s, 534 MB | 53 s, 535 MB | 0.08 % |

The longitude and latitude and Equal Earth results are bit-identical to `main`; the difference in time between these two runs of longitude and latitude input is not a change of the method.

## What changes

- `to_lonlat` output was compared with `main` for 20 inputs (the world in 18 coordinate systems, US states, part of Europe). It differs only for the world in `+proj=aea` and `+proj=eqdc`, in Antarctica.
- For those inputs the slivers are now part of the region: Antarctica is about 0.07 % larger on the sphere, and symbol, Voronoi and compaction results of it change accordingly (Voronoi by population: Antarctica cell area 0.829 to 0.831 million km²).

## Open

- The memory of the compaction still grows with the square of the number of edges that lie within two mesh spacings of each other. A square with 121 holes of 2 km inside 1,000 km needs 1.7 GB (8.4 million pairs).
- In a conic projection, points 25 km apart next to the far pole are thousands of kilometers apart. A result whose outline passes close to that pole, without running along it, is distorted when returned in the projection; the flow cartogram of the world in `+proj=aea` returns an invalid Antarctica, before and after this change.
