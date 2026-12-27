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

## Open

- A computation on the sphere reads the parts of a region on both sides of the edge of the input map as separate parts, because the straight segments along the two sides do not coincide between vertices. A result can have an internal outline there, and after a morph the two parts are cut separately.
- One partition result on the sphere (Antarctica, Pacific-centered input) is self-intersecting along the former edge of the input. The area affected is about one millionth of the region.
- Flow and symbol cartograms of the whole world computed in a flat projection can still reach beyond the outline of the map and raise an error, as with longitude and latitude input.

## Merge order

Conflicts with PR [516](https://github.com/bright-fakl/carto-flow/pull/516) in the conversion of results and with PR [512](https://github.com/bright-fakl/carto-flow/pull/512) in imports. With 516 resolved to keep both, the projection tests pass and the Pacific-centered flow and symbol results stay valid and untorn.
