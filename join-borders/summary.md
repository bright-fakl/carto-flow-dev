---
title: "join_borders: join the borders of neighbors within a chosen tolerance"
description: A public function for the plane and the globe that changes only places where the borders of two rows differ
kind: pr
pr: 473
url: https://github.com/bright-fakl/carto-flow/pull/473
branch: feat/join-borders-public
base: main
topic: infra
project: carto-flow
date: 2026-12-25
related: prototype-border-joining
before: borders were joined only inside the library (compaction, map of Voronoi cells on the globe), with fixed tolerances
after: carto_flow.geo_utils.join_borders(geometries, tolerance)
inputs: US states and South American countries, each region simplified on its own; Spain and Morocco
---

[PR 473](https://github.com/bright-fakl/carto-flow/pull/473) adds `join_borders`. Neighbors whose copies of a border
differ by less than the tolerance share it afterwards. Overlaps wider than the tolerance stay
([issue 472](https://github.com/bright-fakl/carto-flow/issues/472)).

## What it does

- Takes a GeoDataFrame or GeoSeries and returns the same kind, with rows, index, columns and coordinate system.
- Longitude and latitude are joined on the globe, with the tolerance in meters. Projected coordinates, or none, are
  joined in the plane, with the tolerance in coordinate units.
- Near points of two neighbors become one, and a point of one neighbor that lies on the border of the other is inserted.
- A ring that does not take part keeps its coordinates exactly.
- Coastlines are not simplified, and borders that match stay as they are. The joining inside the compaction also merges
  short edges; the function does not, and the compaction and the Voronoi cartogram are unchanged.

The inputs below are made to mismatch: every region is simplified on its own, so the two copies of a border differ.

## Plane

US states in EPSG:5070, simplified by 2 km per state, joined with 4000 m. Input on the left.

![US states, plane](plane.png)

## Globe

Countries of South America in longitude and latitude, simplified by 0.1 degrees per country, joined with 25 km. The
detail is at the largest overlap of the input.

![South America, detail](globe.png)

![South America](globe_wide.png)

| Input | Tolerance | Rows | Rows unchanged | Rows with mismatched edges | Overlap, km2 | Holes, km2 |
|---|---|---|---|---|---|---|
| US states | 4000 m | 51 | 21 | 36 to 0 | 725 to 0 | 644 to 0 |
| South America | 25 km | 13 | 7 | 7 to 0 | 3148 to 0 | 870 to 0 |
| South America | 40 km | 13 | 4 | 7 to 0 | 3148 to 0 | 870 to 1820 |
| South America | 60 km | 13 | 3 | 7 to 2 | 3148 to 1662 | 870 to 0 |

No result has an invalid or an empty polygon.

## Limits

**A strait narrower than the tolerance is closed.** Spain and Morocco with 30 km:

![Strait of Gibraltar](limit_strait.png)

**A tolerance larger than needed can make the result worse.** With 40 km the narrow end of the Río de la Plata is
closed, which leaves a hole between Argentina and Uruguay:

![Hole at an estuary](limit_estuary.png)

With 60 km, more than the distance between neighboring points of the outlines, Suriname and Brazil come to overlap at
the coast:

![Overlap at a coast](limit_overlap.png)

Other limits:

- A part, a hole or a region narrower than the tolerance can disappear. A region that disappears gets an empty polygon
  and a warning.
- On the globe an edge is the shortest path between its points. A long edge along a parallel does not match points that
  a neighbor has along the parallel; add points to it first.
- Longitude and latitude edges that span more than 180 degrees of longitude raise an error, as elsewhere in the library.
- Where an inlet that is closed leaves a ring touching itself, the polygon is repaired.

## Bundled maps

At 100 m, the US states change in one row (a point where the border of Virginia and North Carolina reaches the coast is
missing in one of the two; in longitude and latitude). `load_world()` changes in 8 or 9 of 177 rows, where the source
borders differ by less than a meter or so.

With the borders of the bundled states, world and counties moved by up to 1 m (1e-5 degrees for the world on the globe)
and a tolerance of 10 m, no rows with mismatched edges remain.

The figures and the table come from [make_figures.py](make_figures.py).
