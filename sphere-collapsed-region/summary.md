---
title: Regions collapsed to a point on the sphere
description: Flow and Voronoi cartograms on the sphere accept a region collapsed to a point, as in a flat projection.
kind: pr
pr: 402
url: https://github.com/bright-fakl/carto-flow/pull/402
topic: flow
project: carto-flow
branch: fix/sphere-collapsed-region
base: main
date: 2026-12-22
before: flat_vs_sphere.png
after: flat_vs_sphere.png
inputs: two boxes and two regions collapsed to a point, one outside the boxes and one inside the first box
---

Issue 359. On main the sphere raised for every case in the figure (`ValueError` in the flow cartogram, `GEOSException` or `ValueError` in the Voronoi cartogram); a flat projection computed all of them.

![Input, flat result and sphere result; the collapsed regions are red crosses](flat_vs_sphere.png)

## Results

- A region of value 0 stays a point polygon. The flow moves it, in the plane and on the sphere.
- A region with a weight above 0 gets a Voronoi cell in both.
- The flow cartogram raises for a value other than 0 in both, with the same message.
- Position of a Voronoi cell of weight 0: in a flat projection where the generator ends, on the sphere the (pre-morphed) position of the region. This is the existing sphere behavior for every region of weight 0.
- Results for input without collapsed regions are identical to main.

## Not covered

- A landmark exactly on a collapsed region with a weight above 0 raises `GEOSException`, in a flat projection and on the sphere.
- A weighted region without land of its own triggers the sphere warning about land that must change hands. More than 90 degrees from all land its cell stays empty.
- Empty geometries raise a differently worded `ValueError` on the sphere.
