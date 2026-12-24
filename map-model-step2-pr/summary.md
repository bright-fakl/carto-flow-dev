---
title: "Map model, step 2: the flow cartogram in the plane runs on the map"
description: The state of a flow in the plane is the points of the internal map; results equal today's to rounding, default runs are faster
kind: pr
pr: 429
url: https://github.com/bright-fakl/carto-flow/pull/429
topic: flow
project: carto-flow
branch: feat/map-model-flow-plane
base: main
date: 2026-12-24
related: map-model-plan, map-model-step1-pr
before: the loop moves every ring's own coordinates, so a shared point twice; coasts are found by rounding coordinates
after: a shared point is moved once; coasts are the edges one polygon has; same polygons, vertex for vertex
inputs: bundled US states and counties, world countries in ESRI:54009
---

## Short answer

- Results equal `main`'s to rounding for states and counties, with the same status, step counts and vertices, for every
  option tried (repair by quadtree: within the spread of `main` itself).
- Default runs are 10 to 20 % faster with the same peak memory.
- One case on the world differs more than rounding: `component_scaling="flow"` with a ladder of grids. This needs a
  decision.
- Calls are unchanged, and the map stays internal.

```python
create_flow_cartogram(gdf, "Population")
create_flow_cartogram(gdf, "Population", options=MorphOptions(validity="repair-crossings"))
```

## What changed

| Part | Before | After |
|---|---|---|
| State of the loop | coordinates of every ring | positions of the points of the map |
| Output polygons | rebuilt from packed coordinates | the points in the arrangement of the input rings: same order, orientation, repeated vertices and types |
| Density and areas | shapely polygons built each time | the rings of the map; areas for the density round as `shapely.area` does |
| Repair | adds vertices to the packed coordinates | adds points shared by neighbors, marked with the input edge and the position on it |
| Coast of a landmass | edges found once after rounding coordinates | edges that one polygon has, by point identity |

## Input, and the two results overlaid

Left the input, right `main` (red, wide) under the branch (black, thin).

![](overlay.png)

## Comparison with `main`

States and counties: default, `component_scaling` "flow" and "prescale", both repair modes, ladders (also with repair),
landmarks. States also: `grid="auto"`, center rasterization, internals, anisotropy, density modulation, lagging regions,
constant step, snapshots, probes, displacement coordinates. Differences are relative to the width of the map.

| Case | Status, steps, vertices | Largest coordinate difference |
|---|---|---|
| All but the two below | same | 1e-11 or less |
| `component_scaling="flow"` | same | 1e-6 on counties, which is also how much `main` differs from process to process; 1e-7 for states with a ladder |
| `validity="repair-quadtree"`, states | same status and steps; vertices vary | `main` itself gives 38,533 to 38,645 vertices and mean errors 0.757 to 0.762 % between processes; the branch is inside this range and matched single `main` runs exactly |

### Go/no-go checks of the plan

| Check | Result |
|---|---|
| Landmass scaling `"flow"` on the map, full run | states identical; world same status and steps, errors equal to 1e-6 |
| Repair with quadtrees | shared input vertices and inserted vertices stay bit-identical between neighbors, so one point each |
| Ladder of grids | the input points are identical through all levels, also with repair |

## To decide: the world with landmass scaling and a ladder

Where the flow squeezes borders to nothing, distinct points come within millimeters of each other. `main` rounds them
together, which changes which edges count as coast. The map keeps them apart, as the plan asks. In a single grid this
changes errors by about 1e-6. In a ladder, the later levels can take another path:

| World, ladder of 3, `component_scaling="flow"` | `main`: mean / max error | Branch | Invalid regions `main` / branch |
|---|---|---|---|
| from 64, population | 1.6 / 40 % | 7.8 / 214 % | 20 / 24 |
| from 64, GDP | 30 / 763 % | 31 / 1766 % | 19 / 31 |
| from 96, population | 0.77 / 36 % | 0.77 / 36 % | 7 / 7 |
| from 128, population | 5.9 / 173 % | 5.9 / 173 % | 16 / 16 |

![](world_ladder.png)

Putting the rounding rule (and nothing else) back reproduces `main` to 2e-10. These runs are poor on both: errors of
hundreds of percent at intermediate levels and many invalid regions. The options are to keep point identity
(recommended: one rule, and the coast of the input does not change during a run), or to keep the rounding rule in the
plane until it is replaced.

## Run time and memory

Best of 2 to 7 runs, one process at a time, 2 threads. Traced peak is the Python and NumPy memory of one run.

| Data and option | `main` (s) | Branch (s) | Traced peak `main` / branch (MB) |
|---|---|---|---|
| States | 0.24 | 0.21 | 8.0 / 8.8 |
| States, flow scaling | 0.79 | 0.66 | 11.5 / 11.9 |
| States, repair crossings | 0.26 | 0.23 | 11.7 / 12.6 |
| States, repair quadtree | 0.24 | 0.20 | 8.4 / 10.5 |
| World | 0.29 | 0.25 | 5.1 / 5.6 |
| World, flow scaling | 7.9 | 7.2 | 7.2 / 7.9 |
| Counties | 1.85 | 1.5 | 22.5 / 23.3 |
| Counties, flow scaling | 6.5 | 5.2 | 41 / 38 |
| Counties, repair crossings | 2.5 | 1.9 | 41 / 52 |
| Counties, repair quadtree | 1.9 | 1.6 | 51 / 62 |

The peak resident size of the process is the same within 10 MB.

## What later steps remove or change

- Step 3: `SphereRings`, `SphereLandmarks`, and the coast found by rounding, which only the sphere uses now.
- Step 4: each run and ladder level reads the map from polygons again, so the marks of added points do not carry over.
- Unchanged: landmarks and displacement coordinates are point arrays moved by the same step; landmass labels come from
  `compute_polygon_components`.

## Not measured

Inputs whose neighbors do not share points exactly, beyond those in the bundled data; longitude and latitude computed
as given; grids finer than the automatic choice.

Scripts: `scripts/compare.py` and `diff.py` (comparison), `bench.py` (time and memory), `levels.py` (ladder), `run.py`
and `figure.py` (figures).
