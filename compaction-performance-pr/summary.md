---
title: "Docs: compaction performance page"
description: A benchmark of compact_coverage and a performance page that shows it.
kind: pr
pr: 264
url: https://github.com/bright-fakl/carto-flow/pull/264
issue: 235
topic: proportional
project: carto-flow
branch: docs/compaction-performance
base: main
date: 2026-12-11 02:57
---

## Figures

figure: fig_runtime.png — The figure of the page, from a local run on a 16-core machine that was busy with other work. The published page will show the timings of the benchmark workflow.

## Local timings, seconds

On an idle 16-core machine, mean over 3 rounds (the two largest district sets: 1 round).

| dataset | regions | default | strength 1, coast weight 0 | strength 1, coast weight 30 |
|---|---|---|---|---|
| US states | 49 | 3.8 | 6.3 | 6.0 |
| South America | 13 | 1.1 | 1.6 | 3.8 |

## Scaling with the size of the input

Added after a review comment: how the run time grows with the number of regions and vertices.

| input | regions | vertices | seconds |
|---|---|---|---|
| nested sets of districts | 73 | 13,398 | 5.4 |
| | 113 | 19,886 | 7.8 |
| | 209 | 42,799 | 17.5 |
| | 432 | 92,198 | 31.3 |
| US states simplified at 10 km | 49 | 22,815 | 3.0 |
| 5 km | 49 | 24,630 | 3.0 |
| 2 km | 49 | 28,743 | 3.2 |
| 500 m | 49 | 50,707 | 4.4 |

The run time grows about in proportion to the number of regions (5.9 times the regions takes 5.8 times as long), and more slowly than the number of vertices at a fixed number of regions (2.2 times the vertices takes 1.5 times as long). It also depends on the arrangement of the regions. On larger inputs the run time grows faster than proportionally: one run on all 3,108 US counties (about 194,000 vertices) took about 8 minutes, twice what proportional growth from the districts predicts. The docs say that a map with many regions is likely slow to compute and give no numbers.

figure: fig_scaling.png — Run time against the number of regions (left) and vertices (right), both axes logarithmic.

## After merging

The Update Benchmarks workflow has to run. The stored results date from 2026-09-25 and hold neither compaction nor Voronoi and proportional timings.
