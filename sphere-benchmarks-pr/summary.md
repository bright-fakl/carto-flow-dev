---
title: "Benchmarks on the sphere (#113)"
description: Benchmark cases and performance page sections for Voronoi, symbol and compaction on the sphere.
kind: pr
pr: 310
url: https://github.com/bright-fakl/carto-flow/pull/310
topic: performance
project: carto-flow
branch: bench/sphere
base: main
date: 2026-12-15 23:59
before: main
after: bench/sphere
inputs: the countries of the world, the countries of Africa
---

## Changes

One run on a laptop with 4 numba threads, to check that the cases run. The published numbers come from the Update Benchmarks workflow.

| case, `projection="sphere"` | regions | time |
|---|---|---|
| Voronoi, `boundary="union"` | 177 | 20 s |
| Voronoi, `boundary="bbox"` | 177 | 18 s |
| symbols, `centroid` | 177 | 6.5 s |
| symbols, `packing` | 177 | 5.3 s |
| compaction, Africa | 51 | 6.4 s |
| compaction, world (one round) | 177 | 40 s |

All six together take about 4.5 minutes. The change adds benchmarks and documentation only, so there is no figure.
