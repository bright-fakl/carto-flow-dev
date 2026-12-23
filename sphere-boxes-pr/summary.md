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

## Follow-up: source of the remaining overlaps

Measured on the world data with 177 regions; none of the changes below are in the pull request. Each number counts pairs that overlap by more than 0.5 % of the smaller symbol, with the largest overlap in parentheses. "On a sphere" draws the same result on a sphere instead of the ellipsoid.

| Layout, symbols, spacing | drawn | still there on a sphere | only on the ellipsoid |
| --- | --- | --- | --- |
| centroid, squares, 0 | 17 (7.3 %) | 2 (5.1 %) | 15 (7.3 %) |
| centroid, rectangles 1.6, 0 | 18 (3.8 %) | 3 (4.8 %) | 15 (3.5 %) |
| packing, squares, 0 | 12 (5.8 %) | 2 (1.5 %) | 10 (3.7 %) |
| packing, rectangles 1.6, 0 | 13 (1.7 %) | 0 | 13 (1.7 %) |
| centroid, squares, default | 1 (0.6 %) | 0 | 1 (0.6 %) |
| centroid, rectangles 1.6, default | 1 (0.6 %) | 1 (0.7 %) | 0 |
| packing, squares, default | 2 (1.0 %) | 1 (0.7 %) | 1 (1.0 %) |
| packing, rectangles 1.6, default | 1 (0.55 %) | 0 | 1 (0.55 %) |

| Source | Effect |
| --- | --- |
| Ellipsoid: the layout measures distances on a sphere, the symbols are drawn on the WGS84 ellipsoid, where distances differ by up to 0.6 % | most of the pairs |
| Flat test per pair against curved sides | at most 3 pairs, up to 5 % |
| Half-sides of rectangles scaled from the equal-area circle's angle instead of computed per side | rectangles only: up to 2 pairs, 3.4 %, by the solver's flat model |
| Solver not converged | none: no overlapping pair in the solver's own flat model in any case |
| Densification of the drawing (25 km against 3 km) | none |

Enlarging the box extents by a factor in the solver only (the drawing is unchanged):

| Pairs drawn above 0.5 % at spacing 0 | 1.000 | 1.003 | 1.006 | 1.012 |
| --- | --- | --- | --- | --- |
| centroid, squares | 17 | 7 | 0 | 0 |
| centroid, rectangles 1.6 | 18 | 5 | 0 | 0 |
| packing, squares | 12 | 3 | 2 | 0 |
| packing, rectangles 1.6 | 13 | 2 | 1 | 0 |

## Follow-up: run time

In the NumPy version the time goes into the pair test. Packing with squares calls it about 100 000 times, mostly for a single pair, in the sequential separation pass, which then evaluates the same pair a second time for the direction (8 of 29 s). The centroid layout applies it to all 15 576 pairs about 5 500 times; finding the pairs that are near costs more than testing them. Boxes also need more iterations than circles (packing 386 against 263), and the last pass of the centroid layout more sweeps.

A variant with the same formulas as a serial numba kernel (about 20 lines more than the NumPy code) gives bit-identical positions to the NumPy version in all 14 world cases below, and the same positions from run to run.

| World | NumPy (s) | numba (s) |
| --- | --- | --- |
| centroid, circles | 6 | 6 |
| centroid, squares | 13 | 8 |
| centroid, rectangles 1.6 | 13 | 8 |
| centroid, rectangles from the geometry | 16 | 10 |
| packing, circles | 6 | 6 |
| packing, squares | 28 | 9 |
| packing, rectangles 1.6 | 42 | 9 |
| packing, rectangles from the geometry | 46 | 10 |
| packing, rectangles 1.6, `axis_min` | 61 | 10 |

Compiling the kernel takes about 1 s once and is cached. Timings are single runs with 2 threads on a lightly loaded machine; repeated runs differed by up to 2 s.
