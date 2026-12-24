---
title: "Map model, step 7: compaction"
description: Compaction takes and returns a map; unchanged in the plane, and on the sphere the whole world is compacted again
kind: pr
pr: 442
url: https://github.com/bright-fakl/carto-flow/pull/442
topic: infra
project: carto-flow
branch: feat/map-model-step7-compaction
base: main
date: 2026-12-24
related: map-model-plan
before: on the world, Africa, Europe and Asia stay almost as they were
after: all landmasses are compacted
inputs: bundled world countries and US states, Africa
---

## The change

```python
compacted = compact_coverage(world, strength=0.3, projection="sphere")
again = compact_coverage(compacted)          # a result can be passed on
flow = create_flow_cartogram(states, "v", projection="sphere")
rounded = compact_coverage(flow)             # stays on the sphere, with the points of the flow
```

- The calculation takes its borders from the internal map. Joining neighbors that touch without sharing points is a
  step of its own.
- On the sphere, landmasses are the polygons that share points, each is computed in its own equal-area view, and the
  result is a new map. The copies shifted by 360 degrees, the 1 m grid and the union of the pieces are gone.

## Go/no-go check of the plan: go

In the plane, the starting points, rings, arcs and islands of the calculation are bit-identical to main for the US
states in three coordinate systems, the world in two and Africa (`gonogo.py`). The results of `compact_coverage` are
bit-identical too: states (also strength 1 with a coast floor, and target areas with landmarks), Africa, the world, and
states after a flow cartogram.

## The world on the sphere

On main, the landmass of Africa, Europe and Asia is left almost as it was. A part of the input that is only
centimeters across becomes a triangle of 1 m2 on the 1 m grid. It touches other land, so it is meshed, with edges of
0.17 m, and it stops the solver after 170 iterations. Without that triangle, the same calculation on main runs 1,253
iterations. The new reading joins points within 1 m, so the triangle has no area and is left out.

The solver defect itself is not fixed: a part of a few meters that touches land in the same way can stop a landmass
again. A detached triangle of 1 m2 touching one coast point of a US state did not.

![World: input, before, after](world.png)

## US states

![States at strength 0.3](states.png)

![States at strength 0.8](states-strong.png)

## Africa

![Africa at strength 0.3](africa.png)

## Overlap across a strait

Landmasses are compacted one by one, so two can overlap. On the world at strength 0.3, the mainland of the United
States now reaches the southern tip of Vancouver Island (0.045 square degrees). It did not on main.

![Vancouver Island](strait.png)

## Numbers

Sphere, strength 0.3, `world_sphere.py`.

| | US states | Africa | World |
|---|---|---|---|
| Regions that differ from main: median / largest share of area | 0.4 / 18 % | 0.5 / 8 % | 18 / 184 % |
| Largest area error, main / new | 0.000 / 0.003 % | 0.001 / 0.008 % | 1.7 / 1.7 % |
| Vertices of the result, main / new | 6,149 / 6,028 | 8,046 / 4,147 | 38,496 / 19,919 |
| Run time, main / new | 3.9 / 4.4 s | 2.8 / 3.5 s | 31-35 / 40-41 s |
| Peak memory, main / new | 400 / 391 MB | 377 / 398 MB | 464 / 493 MB |

- The world takes longer because Africa, Europe and Asia are now computed. Times vary by several seconds on the shared
  machine.
- Fewer vertices: a table in longitude and latitude no longer has a point every 25 km. A projected table still has one.
- Within a landmass, neighbors share their borders. One crossing remains in the world, between two coast edges of about
  50 m at the border of Belgium and the Netherlands. Small overlaps of the order of 1e-5 square degrees between some
  neighbors in the export occur on main and on the branch.

## Not done

- The plan expected about 500 lines less. The change adds more than it removes.
- The coast share used by `coast_floor` is still measured on the polygons. Measured on the joined borders, it differs
  for input whose neighbors overlap slightly, and results with a floor would change.
- Reading projected input straight onto the sphere goes wrong where neighbors meet across longitude 180. Compaction
  and the flow convert to longitude and latitude first.
