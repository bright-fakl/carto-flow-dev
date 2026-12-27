---
title: "Voronoi on the sphere reads long edges as shortest paths"
description: The Voronoi cartogram on the sphere reads its regions and boundary with the shared map reader, as the other methods do
kind: pr
pr: 500
url: https://github.com/bright-fakl/carto-flow/pull/500
issue: 484
topic: voronoi
project: carto-flow
branch: fix/voronoi-sphere-edges
base: main
date: 2026-12-26
before: main @ 3c72c9c reads a long longitude and latitude edge as a straight line in longitude and latitude
after: an edge longer than 1 degree is the shortest path between its end points (fix/voronoi-sphere-edges @ 4a11149)
inputs: two boxes along the 49th parallel; US and Mexico from a world simplified to 2 degrees; US states without Alaska and Hawaii
---

figure: regions.png — Two boxes with 30 degree edges. The top edge of the result passes through 49.98 degrees north, as for flow and compaction.
figure: boundary.png — A boundary polygon with 60 degree edges, over regions segmented at 1 degree. The top edge reaches 53 degrees north.
figure: simplified-countries.png — Simplified outlines with a 28 degree edge on the 49th parallel.
figure: us-states.png — US states, edges up to 5.7 degrees. The outline moves by 2 km at most; the cells move much more (see below).

## Cause

The Voronoi cartogram on the sphere converted the input to longitude and latitude and then used it directly. It did not
read it with the shared map reader (`_map/read.py`), so every step drew a long edge as a straight line in longitude and
latitude:

| Where the input geometry is used | Before | Now |
|---|---|---|
| input check (`check_input`) | shortest paths | unchanged |
| land of `boundary="union"`: grid samples, exact areas, clipping of the cells, map of the cells | straight | shortest paths |
| boundary polygon | straight | shortest paths |
| seeds, the point of a region without a cell, landmass check, feasibility check, `initial_area_cv` | straight | shortest paths |
| stored source regions: landmark placement, `plot`, topology analysis, continuing from the result | straight | shortest paths |
| `premorph` (the flow cartogram, and the regions it returns) | shortest paths | unchanged |
| input that is a result computed on the sphere | shortest paths | unchanged |
| projected input | straight lines of its projection | unchanged |
| `boundary="bbox"` | the whole earth | unchanged |
| animation | draws cells and placed landmarks only | unchanged |

The edges of landmark polygons themselves are placed by code shared with other methods and are not changed here.

## Fix

The regions and a boundary polygon go through `read(..., SPHERE)` and `view`. Only rows that receive added points are
replaced; all others keep their coordinates. The map that the input check already builds is used again.

## What changes

- Input whose longitude and latitude edges are all at most 1 degree (no points to add): bit-identical cells and
  positions, checked on the bundled world, the world segmented at 0.1 degrees, US states segmented at 1 degree and a
  `premorph` run on the world.
- Projected input: bit-identical, checked on the 432 congressional districts.
- Input with longer edges: the land, the areas and the seeds change.
- A boundary edge that spans more than 180 degrees of longitude, as of `box(-180, -60, 180, 80)`, has no shortest path
  and now raises a `ValueError`. Input regions with such an edge already raised one.

| Mean / max area error (%) | main | branch |
|---|---|---|
| US states, equal weights | 0.0097 / 0.238 | 0.0016 / 0.014 |
| world simplified to 2 degrees | 0.0065 / 0.145 | 0.0202 / 0.242 |

## Cells react strongly to the vertices of the input

The start of a generator is `point_on_surface` of the region, which depends on where the vertices are, not only on the
shape. Points added along an edge move 6 of 51 state seeds by up to 0.7 degrees, and the relaxation then ends in another
arrangement. This is not new: on main, the US states as bundled and the same shapes segmented along straight lines at
1 degree already differ by a median of 60 % of a cell's area (28 % on this branch). A shift of all coordinates by 1e-7
degrees changes nothing visible.

## Run time

Seconds, best of 3 (`premorph`: 1 run), two numba threads, on a machine shared with other work, so differences below
about 1 s are noise.

| Case | main | branch |
|---|---|---|
| world | 5.0 | 5.3 |
| world segmented at 0.1 degrees (98k vertices) | 9.7 | 9.2 |
| US states | 2.0 | 2.1 |
| two boxes | 3.4 | 3.0 |
| world simplified to 2 degrees | 6.0 | 5.4 |
| world, `premorph=True` | 6.6 | 5.9 |

The reading itself takes 0.02 to 0.08 s on these inputs and 0.65 s at 98k vertices; with `validate=True` it is not
repeated.
