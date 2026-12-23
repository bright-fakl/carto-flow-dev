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

Each symbol is north-up in the equal-area projection centered on it. A pair is compared in a flat frame along the great circle between the two centers, with a separating-axis test. This is an approximation: large boxes have curved sides and can overlap slightly. `aspect="geometry"`, `"bbox"` and `"moments"` read each region in its own projection.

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

Overlaps are measured on the drawn shapes: an intersection above 0.5 % of the smaller symbol, each pair in the equal-area projection between the two. One run per case.

| World, 177 regions | overlapping pairs | largest | time (s) |
| --- | --- | --- | --- |
| centroid, circles | 0 | 0 | 6 |
| centroid, squares | 1 | 0.6 % | 13 |
| centroid, rectangles 1.6 | 1 | 0.6 % | 13 |
| centroid, rectangles from the geometry | 1 | 0.7 % | 16 |
| centroid, squares, spacing 0 | 17 | 7.3 % | 13 |
| packing, circles | 0 | 0 | 6 |
| packing, squares | 2 | 1.0 % | 29 |
| packing, rectangles 1.6 | 1 | 0.5 % | 49 |
| packing, rectangles from the geometry | 1 | 0.8 % | 42 |
| packing, squares, spacing 0 | 12 | 5.8 % | 27 |

US states and Europe without Russia: no overlapping pair in any case; 2 to 7 s.

## Unchanged results

Positions, sizes, metrics and geometries are bit-identical to the main branch on 18 cases: circles on the plane and on the sphere (world, Europe, points, `tile_count` with `collapse_group`), and circles, squares and rectangles on the plane, with both layouts.
