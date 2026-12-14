---
title: component_scaling=\"flow\" runs in ladders of grids
description: Every level of a ladder uses the component scaling. All maps tried converge; the world map is worse than on a single grid.
kind: pr
pr: 290
url: https://github.com/bright-fakl/carto-flow/pull/290
topic: flow
project: carto-flow
branch: feat/flow-ladders
base: feat/flow-components-result
date: 2026-12-14 17:00
before: feat/flow-components-result
after: feat/flow-ladders @ f2669da
inputs: US states, world countries, South-East Asia, Hawaii counties, contiguous US
---

## Change

A ladder of grids with `"flow"` raised `ValueError`; now every level uses the scaling. Later runs of a workflow keep the
landmasses of the input, so landmasses that touch after a run are not joined.

The plan proposed starting the ladder at the first grid that resolves the blend. It is not needed: with the scaling on
every level all maps tried converge. The failure seen on the world map (maximum error 103%) came from switching the
scaling off after the first level.

## Single grid of 512 against a ladder from 128 to 512, with `"flow"`

| map | single grid: max / mean error, invalid, time | ladder: max / mean error, invalid, time |
|---|---|---|
| US states | 7.2% / 1.29%, 1, 7 s | 8.4% / 1.49%, 0, 6 s |
| world | 9.6% / 0.30%, 1, 9 s | 10.0% / 0.33%, 4, 14 s |
| South-East Asia | 9.8% / 1.51%, 0, 1 s | 9.6% / 2.81%, 0, under 1 s |
| Hawaii counties | 7.5% / 4.01%, 0, 1 s | 5.9% / 2.15%, 0, 1 s |
| contiguous US | 9.9% / 0.69%, 0, 4 s | 5.2% / 0.91%, 0, under 1 s |

On the world map the ladder is slower, leaves more invalid polygons and draws a longer thin thread from Alaska. A ladder
stops at the first level that converges, which is the 128 grid for the contiguous US and South-East Asia.

figure: figures/ladders.png — Input, single grid and ladder.
