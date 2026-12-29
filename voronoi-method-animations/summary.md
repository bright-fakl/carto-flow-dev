---
title: "Voronoi docs: animated example of the method"
description: Two animations for the Voronoi algorithm explanation, relaxation only and relaxation with resizing, on a toy island with eleven regions.
kind: pr
pr: 535
url: https://github.com/bright-fakl/carto-flow/pull/535
topic: voronoi
project: carto-flow
branch: docs/voronoi-method-animation
base: main
date: 2026-12-29 00:24
before: main at 0bfc3bc
after: docs/voronoi-method-animation at 46e3c19
inputs: a toy island with eleven regions; unequal targets (values 4 to 18); defaults of create_voronoi_cartogram.
---

The animations are on the Voronoi algorithm explanation page, in the section "A Step at a Time". The docs build draws them from the code that `create_voronoi_cartogram` runs, and fails if the last state differs from the result of that function. The files below are copies of the generated ones. They loop, and the last state stays for 4 s.

## Relaxation only

Plain cells (`area_control=False`). Every point moves to the middle of its cell. The first four steps are shown as motions, the later ones as single frames. The cells settle after 83 steps, evenly spread and of roughly equal size. 19 s, 0.7 MB.

![Plain cells on an island becoming evenly spread](voronoi_relaxation.gif)

## Relaxation and resizing

Area control with unequal targets. Each bar is the area of a cell, and the black line is its target. The first three steps show both halves: the cells are resized with the points at rest, then the points move to the middle of their cells, and the cells of the new positions miss their targets again. The later steps are shown after resizing only. The run settles after 47 steps. 31 s, 0.9 MB.

![Cells with unequal targets, resized and moved in turn](voronoi_area_control.gif)
