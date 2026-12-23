---
title: Landmarks on a collapsed region in a Voronoi cartogram
description: A landmark on a region collapsed to a point with a weight above zero moves into the region's cell instead of raising GEOSException.
kind: pr
pr: 411
url: https://github.com/bright-fakl/carto-flow/pull/411
topic: voronoi
project: carto-flow
branch: fix/voronoi-collapsed-landmark
base: main
date: 2026-12-23
before: landmarks.png
after: landmarks.png
inputs: two boxes and one region collapsed to a point, with a point landmark and a square landmark on it and two point landmarks in the boxes
---

Issue 403. On main the case with weight 1 raises `GEOSException`, so there is no figure of it.

![Input, result with weight 1 and result with weight 0; the landmarks of the collapsed region are red](landmarks.png)

## Cause

A region with a weight above zero gets a cell, also when it is a point. The landmark mapping followed the outline of the region, which has no length and no area.

## Results

- A point landmark on the collapsed region goes to the representative point of its cell.
- A polygon landmark keeps its size, moves there and is clipped to the cell.
- With weight 0 the cell is a point and the landmarks go to it, as before.
- The same holds on the sphere and with a pre-morph.
- Landmarks and cells of the US states data set are bit-identical to main.

## Unchanged

- A landmark near the point but not on it stays where it is.
- A collapsed region inside another region leaves its landmarks to the region that comes first in the table.
