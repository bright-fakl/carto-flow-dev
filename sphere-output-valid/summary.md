---
title: "Results on the sphere are valid polygons"
description: Why a world flow cartogram on the sphere returned an invalid Antarctica (issue 498), the fix, figures and timings.
kind: pr
pr: 501
url: https://github.com/bright-fakl/carto-flow/pull/501
topic: flow
project: carto-flow
date: 2026-12-26
---
Issue [498](https://github.com/bright-fakl/carto-flow/issues/498), PR [501](https://github.com/bright-fakl/carto-flow/pull/501). Each figure shows the input outline, `main` and the PR; the Antarctica zooms add a reference with every edge drawn along its shortest path.

**Cause.** Two things make a returned polygon invalid on the sphere:

1. *Straight lines.* A returned edge is straight in longitude and latitude (or in the projection of the input), the computed edge is the shortest path. Where outlines are very close, the straight lines cross although the paths do not. This is the case named in the issue: also with `validity="repair-crossings"`, where the computation has no crossing, Antarctica was returned invalid. `line_tolerance` did not help, since the outlines are closer than any sensible tolerance.
2. *Folds in the computation.* The flow makes some outlines cross as shortest paths (`invalid_regions`). Each outline was made valid on its own, so parts of one region could still overlap.

**Fix.** Both are in the two places where results of the sphere become polygons, so they hold for every method that uses them:

- `_map/view.py` runs the routine of #483 (`untangle`) on the borders as drawn in longitude and latitude: only borders that cross there, and not as paths, get points. No drawing-only crossing was left in any case tried.
- `Resolution.backward` does the same for a sphere result returned in a projected input system.
- Outlines that cross in the computation are returned as everything inside them (`make_valid(method="structure")`), and overlapping parts of one region are joined. Where regions cross each other in the computation, the returned polygons still overlap.

**What changes.** A few vertices are added (world by population: 36 on borders). They exist only in the returned polygons: the result and its states keep their vertices and marks, so animations, which blend states, are unaffected. Returned polygons of two states can differ in vertex count where points were needed (they already did at longitude 180). `line_tolerance` keeps its equal numbers for its own points; the points against crossings come on top, per state. Because the returned shapes follow the paths more closely, a thin sliver filled by the straight lines before can be open now; it matches a reference with every edge drawn in 32 pieces.

**Time** (ms, best of repeated calls, `main` → this PR; "total" is the cartogram call without export):

| Input | `to_geodataframe` | with `line_tolerance=1000` | total |
|---|---|---|---|
| world, population | 112 → 158 | 121 → 174 | 833 → 873 |
| world, GDP | 126 → 173 | 136 → 187 | 898 → 902 |
| world, repair-crossings | 126 → 161 | 141 → 174 | 1231 → 1236 |
| world, grid 512 | 146 → 186 | 155 → 197 | 1182 → 1170 |
| world, densified input | 114 → 157 | 125 → 170 | 852 → 994 |
| US states, densified input | 23 → 30 | 25 → 30 | 128 → 134 |
| US states, EPSG:5070 input | 28 → 48 | 31 → 51 | 216 → 208 |
| world without Antarctica, EPSG:8857 input | 146 → 326 | 142 → 328 | 1889 → 1948 |

The added export time is the crossing test over all borders. The "total" column does not run the changed code, so its differences are noise of a shared machine.

**Checked.** Sphere flow (population, GDP, grid 512, repair-crossings, saved and loaded, intermediate states), Voronoi with and without premorph, symbol, tiles, noncontiguous, and projected input (EPSG:8857, 5070, 3857) give valid polygons on the world or the US states.


## Figures

![Antarctica, population](antarctica-population.png)

![Antarctica, computation without crossings](antarctica-repair-crossings.png)

![Antarctica, GDP](antarctica-gdp.png)

![Russia, Equal Earth input](russia-equal-earth.png)
