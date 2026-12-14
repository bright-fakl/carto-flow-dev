---
title: A coast across narrow water moves with its own landmass
description: With component_scaling="flow", landmasses closer than the blend width pulled on each other's coasts. Maps mostly improve; the world map gets one or two more invalid polygons.
kind: pr
pr: 294
url: https://github.com/bright-fakl/carto-flow/pull/294
topic: flow
project: carto-flow
branch: fix/flow-blend-drag
base: main
date: 2026-12-14 23:30
before: main @ b4e8e59
after: fix/flow-blend-drag @ 3671db8
inputs: US states, world countries, South-East Asia, Hawaii counties
related: flow-bering-thread
---

## Change

A landmass counts fully on its own land and fades with distance elsewhere, including on other land. Across water
narrower than the blend width that drags the neighbor's coast along, which drew the thread across the Bering Strait in the
[sphere prototype](../flow-bering-thread/). Every landmass but the nearest now counts less, by the square of the ratio of
the distances. Only `"flow"` changes.

## Results

| map, grid | before: max / mean, invalid | after |
|---|---|---|
| US states, 256 | 4.5% / 0.70%, 0 | 3.7% / 0.74%, 0 |
| US states, 512 | 7.2% / 1.29%, 1 | 8.5% / 1.28%, 1 |
| world, 512 | 9.6% / 0.30%, 1 | 7.6% / 0.42%, 2 |
| world, 256 (both stall) | 15.4% / 0.83%, 1 | 18.3% / 0.77%, 3 |
| South-East Asia, 256 | 9.6% / 2.30%, 0 | 6.9% / 1.31%, 0 |
| South-East Asia, 512 | 9.8% / 1.51%, 0 | the same |
| Hawaii counties, 256 | 9.5% / 4.88%, 0 | 9.2% / 3.46%, 0 |
| Hawaii counties, 512 | 7.5% / 4.01%, 0 | 6.0% / 4.42%, 0 |
| contiguous US, 256 and 512 | | about the same |

On the world map at 256 cells the thin tail drawn from Alaska is gone. Points a few cells offshore are distorted as
before.

figure: flow.png — Input, before and after.
