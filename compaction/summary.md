---
pr: 213
url: https://github.com/bright-fakl/carto-flow/pull/213
title: compact_coverage makes regions rounder at unchanged areas
description: A new subpackage, carto_flow.compaction, applies surface tension to any polygon coverage while every region keeps its area. Ported from the surface tension prototype, with three defects fixed and one open point on thin arms at weak settings.
kind: pr
topic: flow
project: carto-flow
base: main
branch: feat/compact-coverage
date: 2026-12-04 16:00
related: surface-tension-speed-2, surface-tension-foam
before: surface tension prototype (surface-tension-prototype/v4)
after: feat/compact-coverage @ 027f5f3
inputs: equal-area flow cartograms and input maps of South America, Asia, Europe, Africa; population flow cartograms and input maps of Europe and the US; population flow cartogram of the 254 Texas counties. Default settings unless stated.
---

figure: flow_cartograms_1.png — Equal-area South America, Asia, Europe: flow cartogram, prototype, compact_coverage.
figure: flow_cartograms_2.png — Equal-area Africa, population Europe, population US: same columns.
figure: input_maps.png — Input maps compacted with areas unchanged: input, strength 0.3, strength 0.95.
figure: settings_eq-s-america.png — South America input: strength 0.05, 0.3, 0.95 (columns) by coast_weight 0, 30, 300 (rows).
figure: settings_pop-us.png — US input: same grid.
figure: thin_arms_gentle.png — Open point. US input at two weak settings and the default: as in the pull request, and without the thin-arm test.
figure: straight_borders.png — Defect fixed: borders with few vertices could not bend (square, bar, Europe input).
figure: target_areas_pop-us.png — target_areas moving from the input areas toward population, US.
figure: target_areas_eq-s-america.png — target_areas moving from the input areas toward equal areas, South America.
figure: counties_tx.png — 254 Texas counties: flow cartogram and compact_coverage.

Red dashed lines mark neighbor pairs that part, blue lines pairs that meet. Scripts: `figures.py` and
`counties.py` in this folder.

## Compared with the prototype

On the same targets the mesh, energy and gradient are identical. After many iterations the vertex positions differ
by up to 0.6 mesh spacings; the prototype differs from itself by 0.4 to 0.9 spacings when its start is perturbed by
1e-13. The table is for flow cartograms, with the final code (including the densification fix).

| Map | Compactness: flow / prototype / compact_coverage | Parted, met: prototype / compact_coverage | Time |
|---|---|---|---|
| South America (equal) | 0.44 / 0.74 / 0.76 | 7, 4 / 7, 4 | 3 s |
| Asia (equal) | 0.35 / 0.63 / 0.62 | 11, 10 / 10, 10 | 14 s |
| Europe (equal) | 0.44 / 0.66 / 0.65 | 6, 4 / 4, 2 | 5 s |
| Africa (equal) | 0.43 / 0.69 / 0.69 | 5, 5 / 5, 5 | 7 s |
| Europe (population) | 0.43 / 0.68 / 0.68 | 3, 1 / 3, 1 | 3 s |
| US (population) | 0.31 / 0.60 / 0.60 | 3, 2 / 3, 2 | 13 s |

Holes created: 2 on the population US map (prototype 1), none elsewhere.

## Defects fixed

- Arcs with fewer source vertices than the mesh spacing calls for were not densified. A square stayed a square.
  The flow cartograms used for the prototype were dense, which hid it; the Europe input map was affected.
- A region made only of small parts divided by zero or missed its area.
- Target areas were based on the areas of the resampled mesh; they are now based on the input areas.

## target_areas

On the US map no new holes appear while no region is asked to change by more than 1.1 times, 2 at 1.3, 7 at 1.7 and
22 at 2.7. The function warns beyond a factor of 1.25.

## Open point: thin arms at weak settings

With `strength=0.05` or `coast_weight=300` the US map loses 3 to 4 neighbor pairs, more than at the default
settings, which lose none. The traced pairs at `strength=0.05, coast_weight=30` and `strength=0.3,
coast_weight=300` are all releases by the thin-arm test of borders still at 94 to 103 % of their original length:
the Oklahoma panhandle, southwest Virginia and western North Carolina. Without the test no pair changes, and mean
compactness is lower by 0.04 to 0.05. At the default settings tension widens these parts before the test runs.

Options:

1. Keep the behavior and document it (the state of the pull request).
2. Let the threshold of the test fall with `strength` below the default. This would not cover a high `coast_weight`.
3. Expose the test as an option, so that it can be switched off.

## County scale

254 Texas counties: 145 s, 33 rounds, finished, mean compactness 0.23 to 0.45, largest area error 0.11 %. Thin
strips remain. The nine-state set (869 counties) was not run with this code.
