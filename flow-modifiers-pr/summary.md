---
title: component_scaling=\"flow\" works with anisotropy, Dx/Dy and density_mod
description: The velocity modifiers shape the flow between regions; the landmasses are scaled unchanged.
kind: pr
pr: 291
url: https://github.com/bright-fakl/carto-flow/pull/291
topic: flow
project: carto-flow
branch: feat/flow-modifiers
base: feat/flow-ladders
date: 2026-12-14 17:00
before: feat/flow-ladders
after: feat/flow-modifiers @ 416611c
inputs: US states, world countries, South-East Asia, contiguous US; grid 512
---

## Change

`anisotropy`, `Dx`/`Dy` and `density_mod` raised `ValueError` with `"flow"`; now they are accepted.

- `anisotropy` and `Dx`/`Dy` shape the flow between the regions only. Applied to the whole motion, a modifier that damps
  motion at coasts would also stop the landmasses from growing or shrinking.
- `density_mod` modulates the density the flow solver works on, as without `"flow"`.

## Plain morph against `"flow"`: max error, invalid polygons

| modifier | US states | world | South-East Asia | contiguous US |
|---|---|---|---|---|
| none | 10.0%, 0 / 7.2%, 1 | 831%, 23 / 9.6%, 1 | 6.1%, 0 / 9.8%, 0 | 10.0%, 0 / 9.9%, 0 |
| `Dx=2` | 9.8%, 0 / 7.1%, 1 | 2743%, 6 / 9.9%, 2 | 9.4%, 0 / 8.6%, 0 | 8.2%, 0 / 7.8%, 0 |
| `BoundaryDecay` | 3195%, 48 / 446%, 41 | 1.4e6%, 3 / 1.1e4%, 106 | 70%, 12 / 9.1%, 0 | 444%, 44 / 222%, 44 |
| `BoundaryNormalDecay` | 53%, 41 / 9.7%, 40 | 1.3e5%, 161 / 639%, 91 | 7.7%, 5 / 3.6%, 0 | 114%, 49 / 131%, 49 |
| velocity `Smooth` | 10.0%, 0 / 7.4%, 1 | 505%, 23 / 9.0%, 2 | 10.0%, 0 / 9.8%, 0 | 9.3%, 0 / 9.4%, 0 |
| `DensityBorderExtension` | 184%, 0 / 7.3%, 1 | 8e4%, 1 / 9.4%, 1 | 4.1%, 0 / 9.4%, 0 | 5.6%, 0 / 5.5%, 1 |
| density `Smooth` | 10.0%, 0 / 7.3%, 1 | 505%, 23 / 9.0%, 2 | 10.0%, 0 / 8.2%, 0 | 9.3%, 0 / 9.4%, 0 |

The decay length is 5% and the smoothing sigma 0.5% of the square root of the land area. With the decay modifiers several
maps fail with and without `"flow"`, with broken outlines; this was not looked into.

figure: figures/modifiers.png — Input, plain morph and flow with a modifier.
