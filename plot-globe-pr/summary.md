---
title: "plot_globe: any cartogram on a globe (globe views, stage S1)"
description: One function draws every result type, polygons or points, as an orthographic globe.
kind: pr
pr: 252
url: https://github.com/bright-fakl/carto-flow/pull/252
issue: 89
topic: infra
project: carto-flow
branch: feat/plot-globe
base: feat/sphere-flow
date: 2026-12-10 18:00
before: no globe drawing in the library
after: feat/plot-globe
related: globe-visualization-proposal, sphere-flow-pr
inputs: Natural Earth world countries (bundled), edges densified to 2 degrees.
---

## Figures

figure: fig_flow.png — Input and the flow cartogram on the sphere from four views, including longitude 180 and the south pole.

figure: fig_continent_types.png — Voronoi, symbols, tiles and compaction of Africa, each computed in an azimuthal equal-area projection.

figure: fig_world_types.png — Whole earth: noncontiguous, partitions, dot density and Voronoi.

figure: fig_styles.png — Data fill with a log scale, categories with a legend, and the dark style.

## Behavior

- Takes a result with `to_geodataframe()` or a GeoDataFrame; projected data is converted to longitude and latitude.
- The far side is cut off. The cuts of polygons at longitude 180 and along a pole are not drawn as borders.
- Fills follow the plot styles; the color scale comes from all rows, so it does not change with the view.
- A second call with the same `ax` adds a layer on the same globe.
- Exported as `carto_flow.plot_globe`.

## To judge in the figures

- Borders use the style's edge color (light in the default style).
- The default ocean color equals the style's reference fill, so a layer drawn in that color would not be visible on it.

## Update 2026-12-10: merge blockers

Main (with PR 240) is merged into the branch through the stack below it. The full test suite passes on all nine sphere branches merged together (2539 passed, 2 skipped, 4 xfailed).

The central point of geometries moved from `globe._default_view` to `geo_utils.sphere`, so that PRs 253 and 254 share it.
