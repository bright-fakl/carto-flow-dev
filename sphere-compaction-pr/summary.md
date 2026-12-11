---
title: "Compaction of the whole earth (globe views, stage S5)"
description: compact_coverage with local_equal_area=True compacts each landmass in its own equal-area projection.
kind: pr
pr: 257
url: https://github.com/bright-fakl/carto-flow/pull/257
issue: 89
topic: infra
project: carto-flow
branch: feat/sphere-compaction
base: feat/globe-continent
date: 2026-12-11 02:00
before: compaction of the world in one flat projection can move shapes off the map
after: feat/sphere-compaction
related: globe-visualization-proposal, plot-globe-pr, sphere-voronoi-pr
inputs: Natural Earth world countries (bundled).
---

## Figures

figure: fig_before_after.png — The world (top) and compacted with strength 0.5 (bottom).

## Behavior

- Area error on the earth: mean 0.02 %, maximum 2.2 % (Japan, whose islands come to overlap).
- Africa, Europe and Asia are one landmass, as are the Americas. Roundness is measured in the projection of the landmass, which distorts shapes far from its center.
- Two landmasses separated by a narrow strait can come to overlap.
- Conflicts with PR 244, which changes the return type of compact_coverage.

## Update 2026-12-10: merge blockers

Main (with PR 240) is merged into the branch through the stack below it. The full test suite passes on all nine sphere branches merged together (2539 passed, 2 skipped, 4 xfailed).

## Update 2026-12-11: main merged after PR 244

`compact_coverage(..., local_equal_area=True)` returns a `CompactedCoverage`, like the planar call; take the table with
`.to_geodataframe()`. Its `target_areas` and `area_error_pct` refer to areas on the earth in square meters. With this
option, `landmarks`, zero target values and regions collapsed to a point raise a `ValueError`. The compacted
geometries are computed as before, so the figure is unchanged.
