---
title: "Pre-scaling accepts groups of single polygons"
description: The pre-scaling functions and point moves take polygon groups; callers still pass whole regions.
kind: pr
pr: 279
url: https://github.com/bright-fakl/carto-flow/pull/279
topic: flow
project: carto-flow
branch: feat/prescale-polygon-groups
base: feat/polygon-components
date: 2026-12-13 19:50
related: flow-combined-prescale-study
after: feat/prescale-polygon-groups @ df43909
---

`prescale_connected_components`, `prescale_scalings` and `prescale_sphere` take `polygon_components`. The value of a region
is shared among its polygons by area, and the output keeps one geometry per region.

No figures: callers still pass whole regions, so no result changes. The US and world maps (plane and sphere) match `main`,
and polygon groups made of whole regions give the same geometries as region groups to within 1e-8 m.
