---
title: "Docs: how a projected computation reads long edges"
description: Corrects the how-to on long edges in longitude and latitude
kind: pr
pr: 494
url: https://github.com/bright-fakl/carto-flow/pull/494
topic: infra
project: carto-flow
branch: docs/projected-long-edges
base: main
date: 2026-12-26
related: sphere-long-edges
before: the how-to says a projected computation reads edges as shortest paths
after: it says edges are read as straight lines in the projection
inputs: two boxes with a shared edge, 14 degrees of the 49th parallel each
---

## Cause

The sentence added with PR 487 was inaccurate. A projected computation joins the end points of an edge with a straight
line in its projection.

## Measures

Latitude at the middle of the edge in the result (flow cartogram and compaction):

| Computation | Latitude |
|---|---|
| sphere (shortest path) | 49.21 |
| `projection="auto"` (equal-area projection around the data) | 49.19 |
| EPSG:5070 | 49.17 |
| ESRI:54034 (cylindrical) | 49.00 |

No figure: no code changes.
