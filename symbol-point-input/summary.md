---
title: "Point input for symbol cartograms"
description: Symbol cartograms take point geometries with a boundary, the area to work in.
kind: pr
pr: 321
url: https://github.com/bright-fakl/carto-flow/pull/321
topic: nested cartograms
project: carto-flow
branch: feat/symbol-point-input
base: main
date: 2026-12-16
before: Point input gives symbols of size zero (packing, centroid) or the error "tile_size must be positive" (tiles).
after: create_symbol_cartogram(points, ..., boundary=polygon) works with the packing, centroid and tiles layouts.
inputs: One point inside each of the 48 contiguous US states, with the outline of the country as boundary; 60 random points in a circular boundary.
---

![Four rows: packing, centroid and tiles from 48 points with the US outline, each next to the same layout from the state polygons; tiles from 60 points in a circular boundary](points.png)

The middle column is the same layout run on the state polygons, for reference. It is not expected to be identical: with points, a symbol's starting position is the point, and neighbors are derived from the points.

In the last row the points are concentrated on one side. The tiles fill the boundary regardless, which is the behavior nested cartograms need for tile members inside a group's shape.

This is pull request b of [issue 209](https://github.com/bright-fakl/carto-flow/issues/209), and closes [issue 318](https://github.com/bright-fakl/carto-flow/issues/318).
