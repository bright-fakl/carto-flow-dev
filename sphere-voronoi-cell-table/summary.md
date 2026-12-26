---
title: "Voronoi: neighboring cells share the points of their borders"
description: Cells form a coverage, and a table of cells on the sphere is input again
kind: pr
pr: 477
url: https://github.com/bright-fakl/carto-flow/pull/477
topic: voronoi
project: carto-flow
branch: fix/sphere-land-precision
base: main
date: 2026-12-25
related: map-model-step8-voronoi-map-pr, sphere-voronoi-island-borders, sphere-thin-polygon-validity
before: neighboring cells differ by rounding (sphere and some planar paths) or overlap (smoothed raster cells)
after: no borders that do not match, no overlaps
inputs: US states and world countries, sphere and plane
---

## Cause

The cells were clipped to the boundary one by one, so each neighbor had its own rounding of the points where their
border meets it. On the sphere each cell also computed its corners and the points along its edges on its own, so all
borders between cells differed by rounding. A second cartogram of such a cell table raised `GEOSException`.

In the plane, the smoothing of raster cell borders needs a coverage. Given cells that did not match, it made neighbors
overlap.

## Fix

- On the sphere a corner is computed from the generators that meet there, in one order, and an edge is followed from
  one of its ends. Neighbors get the same points.
- On the sphere and in the plane, all cells are clipped at once: the edges of the cells and of the boundary are cut into
  faces in one operation, and each face goes to its cell.
- The union of the input regions is taken at a precision of 1e-9 degrees (first part of the PR). It is no longer needed
  for cells of a result, but it is kept: tables written by earlier versions or by other tools can differ by rounding.

## Sphere

US states, no weights. The second row enlarges the corner of three cells where their copies differ most. The third line
(green) is 5e-10 degrees off before the change.

![Input, borders before and after, one corner enlarged](borders.png)

Rows of the cell table with a border that does not match, and holes in the union of the cells:

| Case | Rows before | Rows after | Holes before | Holes after | Run time before, after |
|---|---|---|---|---|---|
| US states | 49 of 49 | 0 | 497 | 0 | 3.4 s, 3.1 s |
| US states, whole earth | 49 | 0 | 3118 | 0 | 4.1 s, 3.5 s |
| World countries | 173 | 0 | 3254 | 1 | 3.5 s, 3.8 s |
| World, by population | 171 | 0 | 1451 | 1 | 4.2 s, 4.5 s |
| World, by GDP | 171 | 0 | 1602 | 1 | 6.7 s, 7.0 s |
| World, by population, whole earth | 174 | 0 | 4529 | 0 | 4.3 s, 4.7 s |

The area errors are unchanged. No cell differs by more than 4e-8 of its area.

## Plane

Cells before (overlaps in red) and after, enlarged at the largest overlap, with the input outlines of the same window.

![Input, overlaps before the change, cells after](overlaps.png)

Rows with a border that does not match, and the total overlap:

| Case | Rows before, after | Overlap before | Overlap after |
|---|---|---|---|
| US states, default | 3, 0 | 97 km² | none |
| World, default | 21, 0 | 46,109 km² | none |
| World, geodesic | 4, 0 | 2,225 km² | none |
| World, elastic boundary | 26, 0 | 18,978 km² | none |
| US states, elastic boundary | 4, 0 | 19 km² | none |
| World, exact backend | 6, 0 | none | none |
| World and US states, raster with weights; US states, exact backend | 0, 0 | none | none |

Cells of the raster backend with weights and of the US states with the exact backend are unchanged. Smoothed cells next
to a former overlap differ by up to 2.3 % of their area (world countries, default). Run times differ by at most about
0.2 s.

## Table of cells as input

The red dots mark the holes of the union before the change. Dotted lines on the right are the input outlines. The second
row is enlarged.

![Input, holes before the change, second cartogram](cells.png)

A second cartogram of the cell table now runs: mean area error 0.001 % for the US states and 0.002 % for the world
countries. Before, it raised `GEOSException`. The cell table of a world cartogram with premorph=True also needs
[PR 483](https://github.com/bright-fakl/carto-flow/pull/483).
