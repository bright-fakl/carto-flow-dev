---
title: "North polar stereographic world input failed in to_lonlat"
description: Edges of the input that run toward a pole at infinity were cut into equal steps of the plane (issue 514); cause, fix, figure and numbers.
kind: pr
pr: 518
url: https://github.com/bright-fakl/carto-flow/pull/518
topic: flow, voronoi, symbol
project: carto-flow
date: 2026-12-27
related: sphere-compaction-conic-pole
---
Issue [514](https://github.com/bright-fakl/carto-flow/issues/514), PR [518](https://github.com/bright-fakl/carto-flow/pull/518). Based on PR [512](https://github.com/bright-fakl/carto-flow/pull/512).

**Cause.** A north polar stereographic projection puts the south pole at infinity; `to_crs` gives Antarctica vertices about 4·10²³ m from the origin. `to_lonlat` added a point every 25 km of the plane along every edge, about 10¹⁹ points on one edge. Equal steps in the plane also do not cover such an edge on the earth: all but one would lie next to the pole. In Mercator input the same edges got their points, but the check that a point lies on the map of the projection failed next to the pole, where the forward projection does not return the point.

**Fix.**

- An edge longer than 500,000 km in the plane (12 times around the earth) gets points spaced 25 km apart on the earth, found by sampling the straight line in steps that halve toward its ends and toward the origin. `to_lonlat` and the reading of a map on the sphere use the same rule.
- A vertex more than 100,000 km out whose position is next to a pole that is as far out counts as on the map.

## Figure

![Antarctica, input, main and this PR](antarctica.png)

## Numbers

World data, input in `+proj=stere +lat_0=90`.

| | `main` | this PR |
|---|---|---|
| `to_lonlat` | error | 0.9 s, 191,146 points, all valid, largest area error 0.15 % (Vanuatu) |
| flow, population, sphere | runs | runs, 27 s |
| symbol, population, sphere | runs | runs, 15 s, peak 1.0 GB |
| Voronoi, population, sphere | error | 286 s, peak 762 MB |
| compaction, sphere | error | 93 s, peak 580 MB |

`to_lonlat` of the world in `+proj=merc`: `main` raises an error, this PR returns valid polygons (largest area error 0.13 %). A sector from 60° W to 60° E down to the south pole, in stereographic and Mercator input, keeps its area within 0.01 %.

## What changes

Only edges longer than 500,000 km in the plane, and vertices that were rejected before, are handled differently. All other input is converted as before.

## Open

- Lambert conformal conic puts one pole at infinity and returns no finite coordinates for it. Such input is still rejected, because its longitudes are lost.
- A ring that reaches a pole at infinity has to run around it in steps. A ring closed along the pole by one edge between longitude 180 and -180 has both ends on one point of the plane and then covers the rest of the earth.
