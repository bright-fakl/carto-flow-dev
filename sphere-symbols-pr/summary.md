---
title: "Symbols of the whole earth (globe views, stage S4)"
description: 'layout="sphere" places symbols on the sphere and returns them in longitude and latitude.'
kind: pr
pr: 255
url: https://github.com/bright-fakl/carto-flow/pull/255
issue: 89
topic: symbol
project: carto-flow
branch: feat/sphere-symbols
base: feat/globe-continent
date: 2026-12-10 23:00
before: symbols of the whole earth leave the map and cannot be drawn on a globe
after: feat/sphere-symbols
related: globe-visualization-proposal, plot-globe-pr
inputs: Natural Earth world countries (bundled).
---

## Figures

figure: fig_before_after.png — Before, the flat packing layout of the world pushes symbols off the map of the earth, and plot_globe raises an error. After, layout="sphere" places them on the sphere.

figure: fig_sphere.png — The same result from six views. Circles stay round on the sphere; they look elliptic near the limb because of the view.

## Behavior

- Symbol areas are proportional to the values; total area is 0.6 % below that of the countries, because circles are drawn as polygons.
- No two symbols overlap. Median distance from the country 726 km, maximum 3616 km (the large symbols push their neighbors far).
- Placement compares all pairs of symbols, so time and memory grow with the square of their number. Not measured above a few hundred.
- `group_by` is not supported.

## Update 2026-12-10: merge blockers

Main (with PR 240) is merged into the branch through the stack below it. The full test suite passes on all nine sphere branches merged together (2539 passed, 2 skipped, 4 xfailed).
