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

| dataset | regions | default | strength 1, coast weight 0 | strength 1, coast weight 30 |
|---|---|---|---|---|
| US states | 49 | 11 | 20 | 32 |
| South America | 13 | 7 | 10 | 20 |
| Congressional districts | 432 | 151 | not run | not run |

These are about twice the times of an earlier, shorter run on the same machine, so read them for the ratios between settings and not as absolute values.

## After merging

The Update Benchmarks workflow has to run. The stored results date from 2026-09-25 and hold neither compaction nor Voronoi and proportional timings.
