---
title: "projection= on plots and animations"
description: Results are drawn in an equal-area projection by default. Compare each plot with longitude and latitude.
kind: pr
pr: 268
url: https://github.com/bright-fakl/carto-flow/pull/268
issue: 89
topic: infra
project: carto-flow
branch: feat/projection-plots
base: feat/projection-argument
date: 2026-12-11 05:12
before: drawn in the input coordinates (projection=None)
after: feat/projection-plots @ 6ab034a, default view
related: projection-argument-pr
inputs: Natural Earth world countries; Europe without Russia, and France without French Guiana, for the per-region methods.
---

## Figures

figure: fig_plots.png — Left in longitude and latitude, right the default view.

## What to judge

- Default views: Equal Earth for a result computed on the sphere, otherwise the projection of the computation.
- In the whole-earth flow cartogram, a few vertices that moved past longitude 180 are drawn just outside the outline.

## Behavior

- plot() and the geometry animations take projection=: "auto" (default), any coordinate system, or None for that of the input.
- Plot results record the coordinate system of the axes.
- Field, displacement and topology plots draw the coordinates of the computation.

## Fix in PR 267

to_lonlat wrote holes with the same winding as the outer ring, so plots of converted polygons filled the holes (a partition plot showed only the complement). Fixed on the branch of PR 267.
