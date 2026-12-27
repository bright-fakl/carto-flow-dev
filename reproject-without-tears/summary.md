---
title: "Reprojection without torn polygons"
description: One function that reprojects and cuts polygons at the edge of the new map, used for results in the coordinate system of the input (issue 509); design, figures and numbers.
kind: pr
pr: 519
url: https://github.com/bright-fakl/carto-flow/pull/519
topic: flow, voronoi, symbol
project: carto-flow
date: 2026-12-27
---
Issue [509](https://github.com/bright-fakl/carto-flow/issues/509), PR [519](https://github.com/bright-fakl/carto-flow/pull/519).

`to_crs` moves vertices and keeps edges straight. On a map whose edge is not at longitude 180, regions that cross the edge become bands across the whole map.

## Design

`carto_flow.geo_utils.reproject(data, crs)` reads the central meridian from `crs`.

1. Every geometry is first converted with `to_crs`. It is replaced only if it crosses or touches the edge of the new map, or has parts that the edge of the old map had cut apart. All other geometries are those of `to_crs`.
2. A replaced geometry is read in longitude and latitude. Points are inserted where its edges cross the edge of the new map, computed from the same end for both neighbors of a border.
3. It is cut there, the pieces are moved into the turn of the map, and pieces that met at a cut of the input are joined.
4. Vertices on the edge are placed 1e-9 degrees (about 0.1 mm) inside it. There is no visible gap.
5. Points are added only along curved parts of the new edge (1 degree steps) and along a pole. Other edges are not segmentized.

Maps whose edge is not a line of longitude (azimuthal, oblique, transverse, polar) raise a `ValueError`.

The same code converts results to the coordinate system of the input, and converts input to a computation in another projection. Before, `projection="EPSG:8857"` rejected Pacific-centered input as invalid. Where the maps involved have their edge at longitude 180, nothing changes.

## User reprojection

![World map centered on the Pacific: input, to_crs and reproject](reproject.png)

## Results from correctly cut Pacific-centered input

![Flow and symbol cartograms on the sphere: input, main and this PR](results.png)

The wide band near the top of the symbol cartogram is the symbol that lies around the north pole.

## Numbers

World countries (177 rows, 14,544 vertices).

| Target | time | rows changed against `to_crs` | vertices | invalid | torn |
|---|---|---|---|---|---|
| Equal Earth, 150° E | 0.06 s | 5 | 14,585 | 0 | 0 |
| Robinson, 90° W | 0.06 s | 8 | 14,696 | 0 | 0 |
| cylindrical equal-area, 150° E | 0.06 s | 5 | 14,535 | 0 | 0 |
| Albers, 96° W | 0.06 s | 7 | 14,545 | 0 | 0 |

From one of these maps to another, or back to longitude and latitude: 0.13 to 0.18 s, all valid, none torn.

Results in longitude and latitude, Equal Earth at 0° and North America Albers input are identical to `main`, vertex for vertex (Voronoi, noncontiguous and symbol cartograms; sphere, `"auto"` and EPSG:8857).

## Vertex correspondence

A geometry that is cut or joined does not keep its vertices one for one: it gains points at the cut and along curved edges, a polygon that is cut becomes a MultiPolygon, and the order of parts and vertices can change. All other geometries keep their vertices and order.

## Both sides of the edge are read as one on the sphere

The edge of a Pacific-centered map is a curve, and the straight segments along its two sides showed different places. A sphere computation read a region cut there as separate parts.

On input whose map is cut elsewhere than at longitude 180:

- a vertex within 1 m of the edge is on it;
- an edge with both ends on one side of the edge follows the meridian, and both sides get the same points;
- the parts are then joined as at longitude 180, by the sphere reading and by `to_lonlat`.

![Greenland read on the sphere and as a noncontiguous result: input, main and this PR](joined.png)

World countries reprojected to Equal Earth, cylindrical equal-area, Robinson (two central meridians), Mollweide, sinusoidal and Albers: the sphere reading has the same 286 polygons and 287 rings as longitude and latitude input, every region has the same number of parts, and areas agree within 0.2 %.

**Data cut by other means** (two boxes 1° to 25° long at 30° W, with sides of different length, projected without added points):

| gap on each side | joined |
|---|---|
| 0.1 mm to 0.44 m | yes, in all four maps tried |
| 1.1 m | only where the longitude gap is below 1 m at the latitude |
| 111 m | no, two parts as before |

The world cut by hand at 30° W with a gap of up to 0.1 m is read with the same polygons as longitude and latitude input. With a 111 m gap it is read as on `main`.

**Tolerance.** 1 m is far above the rounding of projections (0.1 mm) and far below the detail of map data. It has to allow for Robinson, whose inverse and forward are off by about 1 m next to the latitudes of its table.

## Sphere methods on Pacific-centered input

World countries in Equal Earth at 150° E, against `main` with 516 and 518. "Peak" is the peak resident memory of the process.

| method | time `main` / PR | peak MB `main` / PR | torn | invalid |
|---|---|---|---|---|
| flow | 3.2 / 3.4 s | 392 / 388 | 3 / 0 | 3 / 0 |
| Voronoi | 9.5 / 6.5 s | 721 / 721 | 0 / 0 | 3 / 0 |
| noncontiguous | 0.9 / 1.1 s | 381 / 383 | 0 / 0 | 0 / 0 |
| symbol | 5.6 / 4.9 s | 423 / 427 | 4 / 0 | 4 / 1 |
| partition | 1.2 / 1.2 s | 385 / 384 | 1 / 0 | 3 / 0 |
| dot density | under 1 s | 321 / 320 | 0 / 0 | 0 / 0 |
| compaction | 71 / 51 s | 574 / 570 | 1 / 0 | 3 / 0 |

Reading alone: `to_lonlat` 0.20 / 0.25 s, the sphere reading 0.07 / 0.12 s, with the same peak of allocated memory.

## Open

- The one invalid symbol (United States) lies around the north pole. The computation returns it as two parts that meet at 22.6° W, and `to_crs` of it is invalid on a map centered elsewhere, also without this change to the input.
- `to_lonlat` of the world cut by hand at 30° W without joining the parts at longitude 180 first can give invalid polygons at 180 for Fiji and Russia, as on `main`. `reproject` joins them.
- Computations in a flat projection keep the two sides of the input's edge as separate parts, unless the edge of the computation's map is a meridian too.
- Flow and symbol cartograms of the whole world computed in a flat projection can still reach beyond the outline of the map and raise an error, as with longitude and latitude input.
