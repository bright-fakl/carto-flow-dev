---
title: "Sphere: thin polygons near a pole are valid input"
description: Points are added where straight segments would cross edges that do not meet in the input
kind: pr
pr: 483
url: https://github.com/bright-fakl/carto-flow/pull/483
topic: voronoi
project: carto-flow
branch: fix/sphere-read-keeps-valid
base: main
date: 2026-12-26
related: sphere-voronoi-cell-table
before: the cell table of a world cartogram with premorph raises ValueError (self-intersection) as input
after: it runs; 6 (population) and 3 (GDP) points are added
inputs: world countries by population and GDP, projection="sphere", premorph=True
---

## Cause

A computation draws straight segments between the points it reads. On the sphere the segments are those of an
equal-area cylindrical plane, in a flat projection those of the projection. An edge means another line: the shortest path
for longitude and latitude. Where edges are close, the segments can cross although the edges do not. The cell of Chile
has a part only meters wide near the south pole, and there they do. On `main`, two regions can also overlap this way
without either being invalid.

## Fix

One routine, `_map/untangle.py`, used by the map on the sphere and by the conversion to a flat projection. The flat
conversion does not use the map reader, which adds its 25 km points along shortest paths and would change every flat
result.

- All edges of the input are tested against all others. A crossing of segments counts if the two edges do not cross or
  touch in the input, other than at a shared end.
- Both edges get more points on the lines they mean, doubling up to 10 times, until no such crossing is left. Every
  polygon with an edge gets the same points. Nothing is removed or repaired.
- Input that already overlaps is left as it is: its crossing edges meet in the input.
- Points that differ only by rounding (within 1e-9 degree) count as one point, and two edges with the same ends as one
  line. No number of added points separates them. Later rounds test only segments near a changed edge.
- The added points are marked in the map and in the state of a flow cartogram, on the sphere and in a flat projection.
- Not resolved: edges of one region that still cross raise `ValueError` on the sphere (in a flat projection the input
  check rejects the polygon). Borders of two regions that cross as shortest paths, as borders without shared points do,
  give a `UserWarning`; such pairs get no points.

## Figures

Left: the input outlines, with the place of the crossing. Then the cells of the first cartogram, and the two sides
around the crossing before and after. One row per weight. The windows after the change are wider, to show the added
points.

![Input, cells, crossing before and after](crossing.png)

Two regions about 20 m apart. On `main` the straight segment of the blue edge passes above the orange vertex, so the
regions overlap; with added points it passes below.

![Two regions, input, main and this PR](two-regions.png)

## Points and rings

The cell table as given, and as read on the sphere:

| Table | Parts, given → read | Rings, given → read | Coordinates given | Read on `main` | Read | Points added |
|---|---|---|---|---|---|---|
| By population | 397 → 393 | 408 → 404 | 54,155 | 54,031 | 54,037 | 6 |
| By GDP | 422 → 420 | 437 → 435 | 48,319 | 48,105 | 48,108 | 3 |

The changes of parts and rings are those of `main`, which joins polygons cut at longitude 180.

## Runs on these tables

| Case | Before | After |
|---|---|---|
| Second Voronoi cartogram, by population / GDP | `ValueError` | mean area error 0.0007 % / 0.0026 % |
| Flow cartogram | `ValueError` | converged |
| Compaction | `ValueError` | runs (about 100 s) |

## Other input, compared with `main`

World and US states, as given and densified, on the sphere and in several projections: the output is identical. The cell
tables, with and without shared borders, differ in one row (the thin part near the pole). A table made before the fix of
shared borders has 6 and 3 points added. With GDP weights its cartograms raise for one row whose ring has too few
points after reading, as on `main`.

The first version of this routine added 2,500 to 6,600 points to that table and 8 to densified US states. Those edges
differed only by rounding.

## Run time

| Input (vertices) | Reading on the sphere, `main` → first version → now | Flat conversion, `main` → first version → now |
|---|---|---|
| world (14,500) | 0.12 → 0.12 → 0.15 s | 0.06 to 0.08 → 0.10 to 0.42 → 0.09 to 0.15 s |
| world, densified (98,000) | 0.81 → 0.80 → 0.89 s | 0.06 → 0.31 → 0.13 s |
| US states, densified (110,000) | 0.44 → 0.51 → 0.54 s | 0.02 → 0.71 → 0.25 s |
| cell tables (54,000) | 0.13 to 0.19 → 0.16 to 0.26 → 0.26 to 0.30 s | 0.07 to 0.08 → 0.21 to 0.24 → 0.24 to 0.37 s |
| cell tables without shared borders (54,000) | 0.21 → 1.4 to 1.6 → 0.35 to 0.54 s | 0.07 → 8 to 9 → 0.26 to 0.44 s |

Times are single runs and vary by about 0.1 s. The profiled time in the crossing test of the flat conversion of the
table without shared borders went from about 8.6 s to 0.01 s.

## Two further checks

- **Rings between a segment and its line.** For every edge of the world, the US states and the cell tables, on the
  sphere and in two or three projections: no ring lies wholly between the segment and the shortest path. One or two
  single vertices do, in the thin part near the pole.
- **Conversion back to the input projection.** Round trips through two projections and flat Voronoi, flow and compaction
  results added no crossings. A flow cartogram of the world on the sphere exports 30 crossings and 1 invalid row in
  longitude and latitude, the same as `main`: an exported edge is a straight line, a computed edge the shortest path.
  `line_tolerance=1000` does not change this. A flat flow cartogram of the whole world fails to export, with vertices
  outside the projection.

## Limits

- The test is on the segments that are drawn. Segments can be free of crossings while two shortest paths still cross (in
  the table by GDP, two pairs of edges of the Chile cell, by up to about 150 m).
- Only crossings of edges are found. A ring that lies wholly between a segment and the line it stands for changes sides
  without a crossing.
- Edges are compared within one table. Frames converted separately (parents and children of a grouped cartogram,
  landmarks) are not compared with each other.
- A flat projection reads an edge as a straight line of the projection, but the points added where edges would cross are
  on the shortest path.
- Marks are kept where a result is built from a map with marks: the flow cartogram. The other methods return plain
  polygons on both surfaces, and no export option leaves added points out.
