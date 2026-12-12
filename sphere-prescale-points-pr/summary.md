---
pr: 276
kind: pr
title: "Prescale with landmarks and displacement coordinates on the sphere"
description: Landmarks, and with prescale_coords the displacement coordinates, move with the group that the pre-scaling shrinks, as on flat maps.
url: https://github.com/bright-fakl/carto-flow/pull/276
topic: flow
project: carto-flow
issue: 89
branch: feat/sphere-prescale-points
base: main
related: sphere-prescale-pr, sphere-flow-landmarks-pr
date: 2026-12-12 12:00
before: origin/main @ ea4db82 (the combination raises)
after: feat/sphere-prescale-points @ 165a223
inputs: Natural Earth world countries (population, bundled); 1658 points spread evenly over the land as landmarks.
---

## What changes

`MorphOptions(domain="sphere", prescale_components=True)` accepts `landmarks=` and `displacement_coords=`. Landmarks
move with the group of the region that contains them; displacement coordinates only with `prescale_coords=True`. A
point outside every region, or in a group that is not scaled, stays where it is.

## Points stay in their regions

| run | points ending in their own region (within 1 km) | Antarctica (140 points) | iterations | mean area error |
|---|---|---|---|---|
| without prescale | 99.9 % | 100 % | 500 | 2.9 % |
| with prescale | 99.9 % | 100 % | 280 | 0.6 % |

figure: fig_points.png — Antarctica with its points: input, morphed without prescale, morphed with prescale. Each panel is zoomed to the region; its width is in the title.

Without prescale Antarctica ends as a thread 3,000 km long. With prescale it keeps its shape, 16 km across, with the
points arranged as in the input.

## Checks

Full test suite: 2768 passed, 2 skipped, 4 xfailed. `mypy src` and pre-commit pass.
