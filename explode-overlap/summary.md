---
title: "Explode: overlaps without a gap, and groups with the same centroid"
description: explode_geodataframe removes overlaps with distance=0, separates bodies whose centroids coincide, and reaches the requested gap.
kind: pr
pr: 320
url: https://github.com/bright-fakl/carto-flow/pull/320
topic: nested cartograms
project: carto-flow
branch: fix/explode-overlap
base: main
date: 2026-12-16
before: distance=0 moves nothing, and bodies with coincident centroids are never separated. Neither gives a warning.
after: Both are separated, and a warning is given if bodies are still too close at the end.
inputs: Contiguous US states grouped by census region, each region grown by 25 % so that they overlap; two rectangles with the same centroid; a square in the hole of another.
---

![Four rows, each with input, main and this PR: US regions at distance 0, US regions at distance 100 km, two rectangles with the same centroid, a square inside another](explode.png)

| | `main` | this PR |
|---|---|---|
| US regions, `distance=0` | nothing moves, 5 pairs overlap | separated, no gap opened |
| US regions, `distance=100 km` | smallest gap 97 km | smallest gap 101 km |
| same centroid, `distance=0.5` | nothing moves | separated, gap 0.55 |
| square inside another, `distance=0.5` | nothing moves, gap 0.20 | moved out, gap 0.50 |

The second row already worked. It changes slightly because the neighbor search now looks as far as the requested gap; before, it looked half as far, and a pair could drop out before reaching the gap.

This is pull request a of [issue 209](https://github.com/bright-fakl/carto-flow/issues/209).
