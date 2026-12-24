---
title: "Map model, step 1: the internal map, and tiny parts on the sphere"
description: New internal package for the map model, and a fix for a part of centimeters that was read as the whole earth
kind: pr
pr: 428
url: https://github.com/bright-fakl/carto-flow/pull/428
topic: flow
project: carto-flow
branch: feat/map-model-step-1
base: main
date: 2026-12-24
related: map-model-plan
before: a part of centimeters covers the whole earth on the sphere; a flow with it stalls at 98 % area error
after: the part has its own area; the flow converges
inputs: the polygon of issue 426, bundled world, US states and counties
---

## The fix

The area of a ring in the plane of the sphere was summed about the equator, and its closing edge missed the first vertex
by rounding. For a ring of centimeters this noise (about 0.006 m2) exceeds its area (0.000009 m2). A negative value
was read as a ring around both poles, so the region covered the earth. Rings below about 500 m2 are now summed about
their first vertex.

```python
create_flow_cartogram(regions, "v", projection="sphere")
```

Top: the tiny polygon and what `to_plane` returns. Bottom: a flow of two regions with equal values, one with the tiny
part; the input outlines are dashed red on the results.

![](tiny_part.png)

| Sphere flow | Before | After |
|---|---|---|
| US states, population | converged, mean 1.077 % | identical output |
| World, population | mean 7.5989 %, max 17668 % | same to about 1e-11 relative |
| World, GDP | mean 9.4517 %, max 1634 % | same to about 1e-11 relative |

## The internal map

`carto_flow._map`: points and rings, plane and sphere, read and view. Nothing public uses it yet.

| Check | Result |
|---|---|
| Read, view, read: world, four turns, states, counties, pole cases | same borders and areas |
| Landmasses of the world | 124, as today |
| Triangle around the pole at 60 degrees north | shortest-path area |

| Data | Read (s) | Peak memory of Python arrays (MB) | View (s) | `to_plane` today (s) |
|---|---|---|---|---|
| World | 0.03 | 4 | 0.10 | 0.20 |
| US states | 0.05 | 7 | 0.18 | 0.35 |
| US counties | 0.38 | 34 | 1.1 | 1.9 |

`read` and `to_plane` do different work, so the columns give the size of the cost, not a speed-up.

## Open: `to_plane` and the new reading

The plan routes `to_plane` through the new reading. The pull request does not: the fault was in the area function that
the sphere flow also reads with, and the new reading joins the cuts at longitude 180, which through `to_plane` would
change results for regions cut there.

## Not measured

Grid filling from borders, landmass scaling, the flow on the map and compaction belong to later steps.

Figure script: `scripts/figure.py`.
