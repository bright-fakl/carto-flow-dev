---
title: The thread across the Bering Strait is drag from the other side
description: A landmass across narrow water keeps a large weight in the blend, also on land. Fading others by the ratio of distances removes the thread on the sphere; it is a change to the merged flat blend too.
related: flow-combined-prescale-study
outcome: "Closed by the reviewer: part of the experiments on combining component scaling with the flow morph (see flow-combined-prescale-study); no separate follow-up."
kind: exploration
topic: flow
project: carto-flow
date: 2026-12-14 23:00
before: main @ b4e8e59 and the sphere prototype
inputs: world countries on the sphere and flat, South-East Asia, US states, contiguous US, Hawaii counties
status: no-action
closed: 2026-12-22 00:10
---

## Cause

The blend gives a landmass weight 1 on its own land, and every other landmass adds `exp(-(distance / width)^2)` there.
The Bering Strait is about 85 km wide and the blend width about 190 km, so Russia's eastern cape is moved partly by the
Americas, which move east.

Motion of the vertices that end in the thread, east component, by source (world on the sphere, 512 cells):

| source | thread vertices | rest of the eastern cape |
|---|---|---|
| Russia's own landmass, scaling and shift | 551 km | 763 km |
| flow between regions | -166 km | -254 km |
| other landmasses | **271 km** | 5 km |

Protecting rasterized land does not help: the tip is thinner than a cell and counts as water, and it gets more exposed
as it thins. Removing St. Lawrence Island does not help either.

## A fix to decide on

Every landmass but the nearest has its weight multiplied by `((d_nearest + s) / (d + s))^2`, with `s` a tenth of the blend
width. At its own coast a landmass then moves alone.

figure: sphere_world.png — The strait and the world on the sphere: input, as planned, with the weighting.

| sphere world, 512 | max error | mean error | invalid |
|---|---|---|---|
| as planned | 9.9% | 0.58% | 0 |
| with the weighting | 7.7% | 1.00% | 1 |

## On flat maps, where "flow" is merged

| map, grid | as merged: max / mean, invalid | with the weighting |
|---|---|---|
| world, 512 | 9.6% / 0.30%, 1 | 7.6% / 0.42%, 2 |
| world, 256 (both stall) | 15.4% / 0.83%, 1 | 18.3% / 0.77%, 3 |
| South-East Asia, 256 | 9.6% / 2.3%, 0 | 6.9% / 1.3%, 0 |
| South-East Asia, 512 | 9.8% / 1.51%, 0 | the same |
| US states, 256 / 512 | 4.5% / 0.70%, 0 and 7.2% / 1.29%, 1 | 3.7% / 0.74%, 0 and 8.5% / 1.28%, 1 |
| contiguous US, 256 / 512 | | about the same |
| Hawaii counties, 256 / 512 | 9.5% / 4.9% and 7.5% / 4.0% | 9.2% / 3.5% and 6.0% / 4.4% |

At 256 cells the weighting also removes the thin tail the merged version draws from Alaska. The distortion of points a
few cells offshore is unchanged.

figure: flat.png — Input, as merged, with the weighting.
