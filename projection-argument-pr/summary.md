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
date: 2026-12-11 04:53
before: longitude and latitude computed as given (projection=None)
after: feat/projection-argument @ 096ddac, default projection="auto"
related: sphere-3-0-decisions
inputs: Natural Earth countries of Africa and of Europe without Russia, longitude and latitude, values pop_est.
---

## Figures

figure: fig_africa.png — Africa. Top as given, bottom with the default. All maps are drawn in one equal-area projection; errors are of areas on the earth.
figure: fig_europe.png — Europe, zoomed to the mainland (overseas territories fall outside the panels).

## What to judge

- Longitude and latitude input now gives areas that are those on the earth. The gain is large in Europe (high latitudes) and small in Africa.
- Shapes of the cartograms change as well: the computation runs in a projection centered on the data.
- Voronoi errors stay large for very small countries; that is a property of the method.

## Behavior

- "auto": data without a CRS or in an equal-area projection is computed as given; other data within a cap of 80 degrees is projected around its center; larger data uses the sphere, or Equal Earth with a warning where the sphere method lacks an argument.
- Results are in the CRS of the input; result.projection records what was used.
- Distances in options are meters when the data was projected.
- Added vertices on shared borders and the parts of regions split at longitude 180 are snapped, so that projected neighbors keep matching borders (checked on Africa, South America and Europe).

## Not in this PR

- plot() and animations taking projection=: a second PR.
- Symbol functions: on top of PR 266.
- Update: to_lonlat now winds holes against the outer ring (partition plots lost their shares), with a typing fix for Python 3.10.
- Conflicts with PRs 265 and 266; the one merged later needs them resolved.
