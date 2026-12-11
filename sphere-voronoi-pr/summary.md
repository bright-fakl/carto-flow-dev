---
title: "Voronoi cartograms on the sphere (globe views, stage S5)"
description: SphereBackend computes the cells on the sphere, across longitude 180 and the poles.
kind: pr
pr: 256
url: https://github.com/bright-fakl/carto-flow/pull/256
issue: 89
topic: voronoi
project: carto-flow
branch: feat/sphere-voronoi
base: feat/globe-continent
date: 2026-12-11 01:00
before: planar cells in a cylindrical projection, stretched at high latitudes and stopped at longitude 180
after: feat/sphere-voronoi
related: globe-visualization-proposal, plot-globe-pr, sphere-symbols-pr
inputs: Natural Earth world countries (bundled).
---

## Figures

figure: fig_before_after_uniform.png — Equal-area cells, seen over the Pacific. Planar cells are strongly stretched at high latitudes; sphere cells keep a compact shape.

figure: fig_before_after_population.png — The same comparison with cells sized by population.

figure: fig_uniform.png — Equal-area sphere cells from six views, including both poles.

figure: fig_population.png — Sphere cells sized by population.

## Behavior

- Cells tile the land without gaps or overlaps.
- Unweighted world: mean area error 0.07 %, maximum 0.9 %. By population: mean 0.12 %, maximum 11 %.
- The population run takes about a minute, the unweighted run about 25 s.
- A cell that covers a whole island has its area solved by trial steps, which is the weakest part of the method.
- Not supported: group_by, premorph, history, topology repair, prescaling, boundary simplification.

## Update 2026-12-10: merge blockers

Main (with PR 240) is merged into the branch through the stack below it. The full test suite passes on all nine sphere branches merged together (2539 passed, 2 skipped, 4 xfailed).

## Update 2026-12-11: brought up to date with main

`create_voronoi_cartogram(..., backend=SphereBackend())` raises a `ValueError` for `landmarks`, which it dropped
without a message after current main was merged. A region of weight zero is a polygon collapsed to a point, as in the
plane. `plot_globe` and `to_globe_html` raised on such a polygon, for any zero-value result and also on main; this
branch fixes that. Cells of regions with a weight above zero are unchanged.
