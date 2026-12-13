---
title: "projection= on the cartogram functions"
description: Data that is not equal-area is now projected, or computed on the sphere, before the cartogram. Compare areas and shapes before and after.
kind: pr
pr: 267
url: https://github.com/bright-fakl/carto-flow/pull/267
issue: 89
topic: infra
project: carto-flow
branch: feat/projection-argument
base: main
date: 2026-12-12 05:30
before: longitude and latitude computed as given (projection=None)
after: feat/projection-argument with main of 2026-12-12 merged, default projection="auto"
related: sphere-3-0-decisions
inputs: Natural Earth countries of Africa, of Europe without Russia and of the world, longitude and latitude, values pop_est.
---

## Figures

figure: fig_africa.png — Africa. Top as given, bottom with the default. All maps are drawn in one equal-area projection; errors are of areas on the earth.
figure: fig_europe.png — Europe, zoomed to the mainland (overseas territories fall outside the panels).
figure: fig_world.png — The whole earth with six city landmarks and prescale_components. Left in Equal Earth, which such a call fell back to before main was merged in; right the default, now on the sphere.

## What to judge

- Longitude and latitude input now gives areas that are those on the earth. The gain is large in Europe (high latitudes) and small in Africa.
- Shapes of the cartograms change as well: the computation runs in a projection centered on the data.
- Voronoi errors stay large for very small countries; that is a property of the method.

## Behavior

- "auto": data without a CRS or in an equal-area projection is computed as given; other data within a cap of 80 degrees is projected around its center; larger data uses the sphere, and an argument or option that the sphere method lacks raises an error.
- Results, landmarks and displacement coordinates are in the CRS of the input; result.projection records what was used.
- Distances in options are meters when the data was projected.
- Added vertices on shared borders and the parts of regions split at longitude 180 are snapped, so that projected neighbors keep matching borders (checked on Africa, South America and Europe).

## What main changed, and what follows from it

- On the sphere the flow cartogram now supports landmarks, displacement coordinates and prescale_components (with prescale_coords), so these are accepted. The symbol functions on the sphere are taken up in PR 269.
- It still lacks: a ladder of grids or a Grid object, a grid margin or squareness, an odd number of grid cells around the equator, Dx/Dy, anisotropy, density_mod, validity repairs, density_rasterization="center" and landmark_probes. Each of these raises an error.
- get_landmarks(uniform=True) and get_coords(uniform=True) raise on the sphere; they are calls on a finished result and cannot select the projection.
- A CartogramWorkflow that computes on the sphere raises for a later option or ladder that the sphere lacks, and says how to get it.
- compare_results converts a frame to the coordinates of the computation (before, it compared longitude and latitude with projected coordinates).
- Fixed: world data in an equal-area projection failed when a tiny region part collapsed on the grid that joins the parts split at longitude 180 (the fix was on the branch of PR 269).

## Decided: "auto" looks only at the data

An argument or option that the sphere method lacks raises an error for data that "auto" computes on the sphere. "auto"
warns where it computes in other coordinates than those given.

Known limit: a flow cartogram of the whole earth computed with projection="EPSG:8857" can move vertices outside the
outline of the map, and exporting it then raises an error.

Known cosmetic issue: world data converted to a flat projection has borders that differ by up to 1 m in 7 more countries,
which the input check reports. No neighbors are lost.

## Not in this PR

- plot() and animations taking projection=: PR 268.
- Symbol functions: PR 269.
