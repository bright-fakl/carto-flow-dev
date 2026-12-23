---
title: "Squares and rectangles on the sphere"
description: The centroid and packing layouts place oriented boxes on the sphere, compared by a separating-axis test in the frame of each pair.
kind: pr
pr: 405
url: https://github.com/bright-fakl/carto-flow/pull/405
topic: symbol
project: carto-flow
branch: feat/sphere-boxes
base: main
date: 2026-12-23
before: shape="square" and "rectangle" raised with projection="sphere", and with "auto" for world data
after: boxes north-up in the projection centered on each symbol; circle and planar results unchanged
inputs: bundled world data by population, US states by population, synthetic regions and points around the pole and longitude 180
---

# Squares and rectangles on the sphere

Each symbol is north-up in the equal-area projection centered on it. A pair is compared in a flat frame along the great circle between the two centers, with a separating-axis test, compiled with numba. This is an approximation: large boxes have curved sides and can overlap slightly. The layouts keep boxes 0.6 % farther apart than a sphere needs, because symbols are drawn on the ellipsoid; drawn sizes are unchanged. `aspect="geometry"`, `"bbox"` and `"moments"` read each region in its own projection.

## World, size by population

![Input and four box layouts in the Equal Earth projection](world_map.png)

![Input and four box layouts on three views of the globe](world_globe.png)

In the flat map, symbols that contain a pole or cross longitude 180 are cut there, and the cut edges show as lines.

## US states

![Input, centroid squares and packing rectangles with ratios from the geometry](us_globe.png)

North-up boxes look tilted in a view with one center, by the convergence of the meridians.

## Pole and longitude 180

![Inputs and box layouts across longitude 180 and around the north pole](pole_seam.png)

In the last row one point lies exactly on the pole. The line in a symbol at the pole is the cut at longitude 180.

## Overlaps and run time

Overlaps are measured on the drawn shapes: an intersection above 0.5 % of the smaller symbol, each pair in the equal-area projection between the two. Timings are single runs with 2 threads.

| World, 177 regions | overlapping pairs | largest | time (s) |
| --- | --- | --- | --- |
| centroid, circles | 0 | 0 | 6 |
| centroid, squares | 0 | 0 | 8 |
| centroid, rectangles 1.6 | 0 | 0 | 7 |
| centroid, rectangles from the geometry | 0 | 0 | 10 |
| centroid, squares, spacing 0 | 0 | 0 | 7 |
| centroid, rectangles 1.6, spacing 0 | 0 | 0 | 7 |
| packing, circles | 0 | 0 | 6 |
| packing, squares | 0 | 0 | 7 |
| packing, rectangles 1.6 | 0 | 0 | 8 |
| packing, rectangles from the geometry | 0 | 0 | 11 |
| packing, squares, spacing 0 | 2 | 0.9 % | 7 |
| packing, rectangles 1.6, spacing 0 | 1 | 0.9 % | 8 |

US states and Europe without Russia: no overlapping pair with circles, squares or rectangles at the default spacing; 1 to 2 s.

## Unchanged results

Positions, sizes, metrics and geometries are bit-identical to the main branch on 18 cases: circles on the plane and on the sphere (world, Europe, points, `tile_count` with `collapse_group`), and circles, squares and rectangles on the plane, with both layouts. Box results on the sphere are identical between two processes (6 cases).

## How the first version differed

The first version of the pull request used NumPy for the pair test, scaled the angles of rectangle sides from the equal-area circle and had no margin. The figures and tables above are from the current version; the measurements below led to the changes.

| World, pairs above 0.5 % | drawn | still there when drawn on a sphere |
| --- | --- | --- |
| centroid, squares, spacing 0 | 17 (7.3 %) | 2 (5.1 %) |
| centroid, rectangles 1.6, spacing 0 | 18 (3.8 %) | 3 (4.8 %) |
| packing, squares, spacing 0 | 12 (5.8 %) | 2 (1.5 %) |
| packing, rectangles 1.6, spacing 0 | 13 (1.7 %) | 0 |

Most pairs came from the difference between the sphere and the ellipsoid. The solver's own flat model had no overlapping pair in any case, and drawing with vertices every 3 km instead of 25 km changed nothing. Pairs above 0.5 % at spacing 0 for margins of 1.000, 1.003, 1.006 and 1.012: centroid squares 17, 7, 0, 0; centroid rectangles 18, 5, 0, 0; packing squares 12, 3, 2, 0; packing rectangles 13, 2, 1, 0.

Run time of the first version on the world data: centroid 13 to 16 s, packing 28 to 61 s, mostly spent in NumPy calls for single pairs.
