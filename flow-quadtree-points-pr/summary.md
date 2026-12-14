---
title: With repair-quadtree, landmarks move with the mesh
description: Regions followed the adaptive mesh while landmarks and displacement coordinates followed the velocity field. On a 64 cell grid 57 of 156 landmarks stayed inside their region; now all do.
kind: pr
pr: 293
url: https://github.com/bright-fakl/carto-flow/pull/293
topic: flow
project: carto-flow
branch: fix/quadtree-points
base: main
date: 2026-12-14 21:00
before: main @ 7cbc625
after: fix/quadtree-points @ c8597f1
inputs: South-East Asia, 12 landmarks inside the outline of every region, grid 64
---

## Change

With `validity="repair-quadtree"` the vertices of the regions move with the adaptive mesh. Landmarks, probe points and
displacement coordinates moved with the velocity field instead, so on a coarse grid they ended outside their regions.
They now move with the mesh. A point outside the grid keeps moving with the field. The geometries of a morph are
unchanged.

## Landmarks inside their region, one landmark per region

| grid | before | after |
|---|---|---|
| 64 | 7 of 13 | 13 of 13 |
| 128 | 12 of 13 | 13 of 13 |
| 256 and 512 | 13 of 13 | 13 of 13 |

The bug did not depend on component scaling. It was worse in ladders of grids, whose first levels are coarse.

figure: before.png — Input and result on main. Red: landmarks outside their region.
figure: after.png — The same with the change.
