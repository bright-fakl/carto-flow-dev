---
title: "Input that reaches a pole at infinity is rejected with a clear message"
description: Projected input with edges to a pole that the projection puts at infinity failed with unrelated messages (issue 514); cause, change and checks.
kind: pr
pr: 518
url: https://github.com/bright-fakl/carto-flow/pull/518
topic: flow, voronoi, symbol
project: carto-flow
date: 2026-12-27
related: sphere-compaction-conic-pole
---
Issue [514](https://github.com/bright-fakl/carto-flow/issues/514), PR [518](https://github.com/bright-fakl/carto-flow/pull/518).

**Cause.** Some projections put a pole at infinity: a polar stereographic projection the opposite pole, Mercator both poles, Lambert conformal conic one. `to_crs` gives vertices there huge or infinite coordinates. A straight edge to such a vertex says nothing that can be followed: a point every 25 km of the plane is about 10¹⁹ points on one edge in stereographic input, and in Lambert conformal conic the longitude is lost.

**Change.** `to_lonlat` and the reading of a map on the sphere raise a `ValueError` that names the rows. A pole is at infinity where a point 11 cm from it has no coordinates, or is more than 50,000 km from the origin. An earlier version of this PR spaced points by their distance on the earth instead; it was replaced by the error.

## Figure

![Input and messages](error.png)

## What changes

- The flow and symbol cartograms read a region that reaches such a pole only along a cut at longitude 180 as before, such as Antarctica of the world in north polar stereographic or Mercator input.
- A Mercator region with other edges to the pole was accepted by these two methods and is now rejected.
- `to_lonlat`, and with it Voronoi and compaction, rejects the world in these projections as before, with the new message.
- `to_lonlat` with `densify=None` and input in other projections are not affected.
