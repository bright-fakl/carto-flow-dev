---
title: "Landmarks and displacement coordinates for the sphere flow cartogram"
description: MorphOptions(domain="sphere") accepts landmarks (points, lines, polygons) and displacement coordinates, carried by the same flow as the regions across the poles and longitude 180. Planar results are bit-identical.
kind: pr
pr: 271
url: https://github.com/bright-fakl/carto-flow/pull/271
issue: 89
topic: flow
project: carto-flow
branch: sphere-flow-landmarks
base: sphere-pole-solver
date: 2026-12-11 19:00
before: sphere-pole-solver @ 935372c
after: sphere-flow-landmarks @ 22abf2b
inputs: Natural Earth countries with pop_est > 0 (177 regions, bundled), grid 256, default options. Landmarks: 700 points uniform in the land (seed 0), a line that passes 5 degrees from the north pole, the equator from 100E to 100W across longitude 180, a polygon across longitude 180, a polygon around the south pole, a polygon in Africa, three points in the ocean.
related: sphere-pole-solver-pr
---

## Figures

figure: fig_globes.png — Landmarks before (top) and after (bottom) on four globe views: Africa and Europe, the north pole, longitude 180 and the south pole. Red: points in the land, purple: points in the ocean, blue: lines (drawn as narrow polygons, because plot_globe draws polygons and points), green: polygons.
figure: fig_flat.png — The same on the flat map (longitude and latitude, as returned by to_geodataframe and get_landmarks). The line along the equator and the polygon across longitude 180 are cut at the left and right edge; the polygon around the south pole follows Antarctica.
figure: fig_conformity.png — Landmarks that start on vertices of Brazil end on the same vertices of the output region (largest difference 0.0009 m).

## What changed

On the sphere, `landmarks=` (a GeoDataFrame of points, lines and polygons with a coordinate system) and `displacement_coords=` (points, grid or mesh, in longitude and latitude) are carried by the flow. Every vertex of a point or line, and every displacement coordinate, moves on the sphere with the velocity at its position, with the same step as the vertices of the regions, so a point outside every region moves with the field around it, and points pass the poles and longitude 180. A polygon is carried like a region, so a polygon around a pole stays closed along it. The new module is `flow_cartogram/sphere_landmarks.py`.

- `get_landmarks()` returns longitude and latitude: points in (-180, 180], lines cut at longitude 180 (a `MultiLineString`), polygons split at the antimeridian like the regions. `get_landmarks(iteration)` works for every snapshot.
- `get_coords()` returns longitude and latitude in the format and shape of the input. Points are wrapped to (-180, 180]. Grid and mesh are not wrapped: their longitudes continue from the input, so a mesh that spans longitude 180 stays connected and values can exceed +-180.
- The plane has no displacement accessor; the displacement of a coordinate is the difference of the returned and the given position. On the sphere the docs name the geodesic offset in meters (or east and north components) as the meaningful difference; a difference of longitudes is not a distance.
- Edges of a landmark may not span more than 180 degrees of longitude (as for regions); landmarks and coordinates may continue beyond +-180.
- A vertex on a pole has the velocity of the pole and leaves it in that direction. Edges are straight in the plane, so a line that passes within a few degrees of a pole needs vertices along it.
- Second passes of a workflow continue from the landmarks and coordinates of the previous pass; `save_workflow` and `load_workflow` keep them (pickle). The JSON of `Cartogram.save` stores neither, in the plane either.
- Raise with a clear error: probes, `landmark_probes`, `prescale_coords` (separate PR), `get_landmarks(uniform=True)` and `get_coords(uniform=True)`. The `uniform` correction needs the area scaling of the flow along the paths and the border-distance distributions of the regions, which are planar quantities. `prescale_components` is unsupported on the sphere until its own PR merges.

## Checks

- `tests/test_flow_sphere_landmarks.py` (17 tests). Landmarks: each geometry type on the world data; near both poles and on the north pole; across longitude 180; a landmark outside every region; rotated input gives rotated results (1 m; 500 m for vertices on a pole); 15 landmarks at representative points of the largest countries stay in their regions through 600 iterations (at least 85 %); second pass and save/load of a workflow; every error. Coordinates: points equal landmark points (near the poles and across 180); grid and mesh keep shape, continue across 180 and agree with the points format; rotated input; second pass and save/load; `uniform=True`, an out-of-range latitude and `prescale_coords` raise.
- A landmark on a region vertex ends on that vertex of the output region to 1 m.
- Planar results: bit-identical to main and to the pole solver branch with one numba thread (the planar morph has about 1e-15 relative run-to-run noise with parallel kernels, also between two runs of main).
- Full suite before the coordinates change: 2712 passed, 2 skipped, 4 xfailed. After it, the flow, sphere, workflow, serialization and cartogram subset: 1429 passed, 2 skipped. `mypy src` and pre-commit pass.
