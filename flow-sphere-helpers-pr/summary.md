---
title: SphereRings gives the area and center vector of any grouping of its rings
description: Step 13 of the component scaling plan. Two calculations move from the sphere pre-scaling to SphereRings. Results are bit-identical.
kind: pr
pr: 295
url: https://github.com/bright-fakl/carto-flow/pull/295
topic: flow
project: carto-flow
branch: refactor/sphere-scaling-helpers
base: main
date: 2026-12-15 00:30
before: main @ 495e7f4
after: refactor/sphere-scaling-helpers @ 6de084f
inputs: world countries, US states
---

## Change

`SphereRings.unit_areas` and `SphereRings.unit_vectors` give the area and the center vector of regions, polygons or any
other grouping of rings; `ring_polygon` numbers the polygon of every ring. The sphere pre-scaling uses them. The
component scaling field on the sphere (step 14) needs both per polygon.

## Evidence

Nothing to show: coordinates are bit-identical to `main` on one thread.

| input | sphere morph, no scaling | sphere morph, `"prescale"` | pre-scaling of polygon groups |
|---|---|---|---|
| world countries | identical | identical | identical (18 groups scaled) |
| US states | identical | identical | identical (1 group scaled) |
