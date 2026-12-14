---
title: The flow cartogram result holds the component of every polygon
description: Cartogram.components gives the landmass of every input polygon with component_scaling="flow". No morph result changes.
kind: pr
pr: 289
url: https://github.com/bright-fakl/carto-flow/pull/289
topic: flow
project: carto-flow
branch: feat/flow-components-result
base: main
date: 2026-12-14 17:00
before: main
after: feat/flow-components-result @ afb39f5
inputs: US states, world countries, South-East Asia
---

## Change

`Cartogram.components` is an array with the landmass of every polygon, in the order of `shapely.get_parts` of the input.
It is None without `component_scaling="flow"`. `save` and `load` keep it. No morph result changes.

figure: figures/components.png — Every polygon colored by its landmass. Colors repeat after 20.
