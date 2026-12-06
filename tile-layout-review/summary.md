---
title: "Tiles layout: review of the approach"
description: Default settings of the tiles layout, with and without the contact descent, and the grid layout, on US states, Europe, Africa and, as maps not used for tuning, South America and Asia.
kind: exploration
topic: symbol
project: carto-flow
related: tile-layout-pr, tile-single-assignment-pr
date: 2026-12-03 20:00
inputs: 49 contiguous US states, 38 European countries without overseas territories, Africa, South America, Asia; hexagon lattice.
status: superseded
closed: 2026-12-06 00:32
---
## Default settings on five maps

Tiles outlined in red are not connected to the main block of their own landmass. South America and Asia were not used for tuning.

![Defaults](fig_defaults.png)

## Outcome (2026-12-06)

The review led to the design of carto-flow#215.
