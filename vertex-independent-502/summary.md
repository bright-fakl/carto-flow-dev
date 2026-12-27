---
title: "Results depend on the shapes of the input, not on where its vertices are"
description: The sphere Voronoi generators start at area centroids; other points taken from a shape are vertex independent
kind: pr
pr: 506
url: https://github.com/bright-fakl/carto-flow/pull/506
issue: 502
topic: voronoi
project: carto-flow
branch: fix/vertex-independent-502
base: main
date: 2026-12-26
before: main @ 16cda99 takes points from shapes with shapely point_on_surface
after: area centroids, on the sphere for longitude and latitude, and a vertex independent interior point
inputs: US states, US states without Alaska and Hawaii, world countries; each as given and with points every 0.1 degrees along the same edges
---

figure: conus.png — Cells of the input (black) and of the same shapes with points every 0.1 degrees (red, dashed), over the input outlines (gray). Dots are the generator starts. Median cell difference 36 % before, 0.32 % after.
figure: world.png — The same for world countries. 133 % before, 0.003 % after.
figure: us.png — The same for all US states. 44 % before, 6 % after: what remains comes from the relaxation (below), mostly in Alaska and the middle of the country.

## Cause

`shapely.point_on_surface` puts its scan line between the two vertices nearest to the middle of a shape, so more points
along an edge move the point. On the sphere the generators started at the area weighted mean of these points of the
parts. The same function, or `representative_point`, was used for the projection center and globe view, colors by
position, the planar Voronoi generator of a region whose centroid lies outside it, the fill of grouped cartograms,
landmarks and regions of value zero.

## Fix

- Sphere Voronoi: the generator starts at the area centroid on the sphere; where that lies outside the region, at a point
  inside its largest part. Edges up to 1 degree are straight in longitude and latitude, longer ones shortest paths, as
  they are read.
- The other places use the area centroid or `interior_point`, the middle of the longest stretch of a horizontal line
  through the middle of the largest polygon.

## Numbers

Difference of a cell: area of the symmetric difference over the area of the cell. Errors are mean area errors.

| Input, points every | Start shift, median / max | Median cell difference | Max |
|---|---|---|---|
| US without AK, HI, 1 degree: before | 0 / 27 km | 9.2 % | 81 % |
| after | 0.02 / 0.11 m | 0.002 % | 0.003 % |
| US without AK, HI, 0.1 degrees: before | 4.0 / 32 km | 36 % | 206 % |
| after | 0.09 / 0.60 m | 0.32 % | 1.6 % |
| US, 1 degree: before | 0 / 27 km | 38 % | 253 % |
| after | 0.02 / 0.11 m | 0.001 % | 0.008 % |
| US, 0.1 degrees: before | 4.0 / 32 km | 44 % | 212 % |
| after | 0.09 / 0.60 m | 6.0 % | 248 % |
| world, 0.1 degrees: before | 6.3 / 28 km | 133 % | 482 % |
| after | 0.14 / 0.77 m | 0.003 % | 0.010 % |
| world planar, 0.1 degrees: before | | 7.9 % | 211 % |
| after | | 0.000 % | 1.9 % |

Run time of the sphere Voronoi cartogram is unchanged: 2.5 s (US), 3.4 s (US without AK, HI), 4.5 s (world), before and
after. Mean area errors stay below 0.11 %; for the world it is 0.02 % where it was 0.0002 %.

## What remains

Edges segmented as straight lines of longitude and latitude where the input has longer edges are another shape, since
those are read as shortest paths. With 1 degree segments of the US states the cells still differ by a median 16 % (28 %
before), and by 30 % without
Alaska and Hawaii: the starts differ by up to 0.64 km, and the relaxation amplifies it.

The relaxation on the sphere turns very small differences into large ones. Moving the starts by about 1 km changes the
cells of the US states without Alaska and Hawaii by a median 47 %. The offsets of the cells are stepped by the sign of
their error, which is discontinuous. In an experiment, not part of this change, steps proportional to the error reduced
this to 0.5 %; for the world it stayed at 19 %.
