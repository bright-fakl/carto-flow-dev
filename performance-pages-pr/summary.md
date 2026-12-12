---
title: "Docs: performance pages for every cartogram type"
description: The Voronoi and proportional pages are split, and symbol cartograms, noncontiguous cartograms and dot density maps get a benchmark and a page.
kind: pr
pr: 275
url: https://github.com/bright-fakl/carto-flow/pull/275
issue: 113
topic: infra
project: carto-flow
branch: docs/performance-pages
base: docs/compaction-performance
date: 2026-12-11 20:30
after: docs/performance-pages @ 8d32260
---

No cartogram output changes. The figures are the notebook outputs of a local benchmark run; the published pages show the timings of the benchmark workflow.

## Figures

figure: fig_voronoi_1.png — Voronoi cartogram, raster and exact backend.
figure: fig_proportional_1.png — Proportional cartogram, shrink and split.
figure: fig_noncontiguous_1.png — Noncontiguous cartogram, group and parts.
figure: fig_dot-density_1.png — Dot density map, runtime against the number of dots.
figure: fig_symbol-cartogram_1.png — Symbol layouts on the states and the districts.
figure: fig_symbol-cartogram_2.png — Symbol layouts against the number of regions (nested sets of districts).
figure: fig_symbol-cartogram_3.png — Symbol layouts against the number of symbols (tile_count on the states).

## Local timings, seconds

| case | states (49) | districts (432) |
|---|---|---|
| Voronoi raster / exact | 0.75 / 1.32 | 4.7 / 5.1 |
| symbol centroid | 0.45 | 23.2 |
| symbol packing | 0.36 | 18.1 |
| symbol flow_density | 1.4 | 4.5 |
| symbol tiles / tiles pre_morph | 1.4 / 1.6 | 6.0 / 6.7 |
| noncontiguous group / parts | 0.012 / 0.041 | 0.037 / 0.069 |
| dot density, 100 dots | 0.012 | 0.26 |

Symbols with `tile_count` on the states:

| symbols | centroid | packing | flow_density | tiles | tiles pre_morph |
|---|---|---|---|---|---|
| 203 | 4.0 | 2.5 | 3.0 | 0.9 | 1.0 |
| 502 | 22.2 | 14.9 | 4.7 | 1.1 | 1.3 |
| 997 | | | 11.8 | 2.2 | 1.9 |
| 1800 | | | 35.7 | 7.8 | 3.6 |

Nested sets of districts (73, 113, 209, 432 regions): centroid 0.6, 1.1, 3.5, 23.2; packing 0.6, 1.3, 2.6, 18.1; flow_density 2.6, 2.0, 2.5, 4.5; tiles 1.0, 1.8, 3.5, 6.0.

Dot density: states 0.01 / 0.07 / 0.71 s for 100 / 1,000 / 10,000 dots of the largest region; districts 0.26 / 2.8 s for 100 / 1,000.

## Added workflow time

About 10 minutes locally (symbol cartograms about 9), so 15 to 20 minutes on a CI runner at 1.5 to 2 times slower.

## Not covered

Sphere cartograms (unmerged), plotting, export and data loaders (no heavy step), the named symbol presets (wrappers of `create_symbol_cartogram`). The district series of dot density stops at 1,000 dots (10,000 gives 3 million dots, 28 s); centroid and packing stop at 500 symbols (about 100 s at 1,000).
