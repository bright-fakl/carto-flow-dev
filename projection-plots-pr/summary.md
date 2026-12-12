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
date: 2026-12-12 05:30
before: drawn in the input coordinates (projection=None)
after: feat/projection-plots with main of 2026-12-12 merged, default view
related: projection-argument-pr
inputs: Natural Earth world countries; Europe without Russia, and France without French Guiana, for the per-region methods.
---

## Figures

figure: fig_plots.png — Left in longitude and latitude, right the default view.
figure: fig_poles.png — Whole-earth flow cartogram with main merged in (regions move across the poles). Left as this branch drew it before, right as plot() draws it now.

## What to judge

- Default views: Equal Earth for a result computed on the sphere, otherwise the projection of the computation.
- The geometry animations keep the vertices of the regions. In Equal Earth, a region of a sphere result that has moved past longitude 180 is therefore drawn outside the outline, far outside for Antarctica (left panel of the second figure). plot() no longer does this, so the last frame of an animation differs from the plot.

## Behavior

- plot() and the geometry animations take projection=: "auto" (default), any coordinate system, or None for that of the input.
- plot() of a sphere flow cartogram cuts the regions at longitude 180.
- Plot results record the coordinate system of the axes.
- Field, displacement and topology plots draw the coordinates of the computation.

## Changes made while main was merged in

- With main, regions of the flow cartogram on the sphere move across the poles and can lie more than a full turn from the map. The vertex-by-vertex conversion drew Antarctica far outside the outline; plot() now cuts at longitude 180.
- Animations of reprojected results in another view (for example projection=None) added vertices, a different number in each frame; they now keep the vertices.
- Animations of sphere results in a custom projection converted through longitude and latitude split at longitude 180, and longitudes far from 0 gave infinite coordinates; they now convert vertex by vertex.
- Checked with a world flow cartogram with landmarks: plot, plot_comparison, history and keyframe animations in the default view, the input system and a polar projection. animate_workflow raises for this result with linear interpolation, because Antarctica's ring loses its closure along the pole (the same on main); interpolation="nearest" works.
- get_landmarks() is in the input system; no plot draws landmarks.

## Fix in PR 267

to_lonlat wrote holes with the same winding as the outer ring, so plots of converted polygons filled the holes (a partition plot showed only the complement). Fixed on the branch of PR 267.
