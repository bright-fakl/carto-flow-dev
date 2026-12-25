---
title: "Compaction: Tennessee is no longer returned empty"
description: A ring that runs twice along a line was repaired to a collection, and its polygons were left out; they are kept now, and an empty region raises a warning
kind: pr
pr: 454
url: https://github.com/bright-fakl/carto-flow/pull/454
issue: 453
topic: infra
project: carto-flow
branch: fix/compact-empty-region
base: main
date: 2026-12-24
before: compact_coverage(load_us_states(), 0.3) returns an empty geometry for Tennessee
after: Tennessee keeps its area; all other rows are unchanged
inputs: US states (several strengths, projections and options), census states, counties of six states, world countries and continents, synthetic needle and specks
---

## The call (unchanged)

```python
compacted = compact_coverage(data.load_us_states(), 0.3).to_geodataframe()
```

## Cause

1. The input of Tennessee has a needle about 0.1 m wide. Points are joined when they fall in the same cell of a grid
   with cells of 0.8 m, so some points of the two walls are joined and others are not. The mesh ring then runs twice
   along a line.
2. The area of the ring stays correct through the run. The output assembly repairs the ring with
   `shapely.make_valid`, gets a collection that holds a multipolygon and a line, and kept only direct polygons.

## Change

All polygons of the collection are kept. A region returned with an empty geometry raises a warning with its row label.

## Figures

Input, main and this PR. Blue dashed: the input outline.

![US states at strength 0.3 and 0.8](states.png)

![Around Tennessee at strength 0.3](tennessee.png)

World countries on the sphere: the output is identical to main.

![Africa, Europe and Asia at strength 0.3](world.png)

## What changes

Output geometries compared as WKB with main.

| input | rows that differ |
|---|---|
| US states, `"auto"`: strength 0.1, 0.3, 0.8, 1.0; coast floor with adhesion; adhesion -1 with `allow_split` | Tennessee only |
| US states: EPSG:5070 (0.3, 0.8), sphere (0.3, 0.8), `projection=None` | none |
| census states; counties of Tennessee, Kentucky, Virginia, Florida, Michigan, California | none |
| world; Africa, Asia, Europe, North America, South America | none |

The empty region reproduces on main before #442 and #450. On `load_us_states()` it first shows with #267
(`projection="auto"`) among the commits tested.

## Rejected: join the points across grid cells

Joining all points closer than the snap distance removes the doubled line. It also joins two pairs of points about
1.1 m apart on the world map, after which Africa, Europe and Asia change about half as much as on main: 710 solver
iterations instead of 1513, without a warning. The median change of a country (symmetric difference relative to its
area, whole world) falls from 0.27 to 0.14. For comparison, changing the strength by 1e-9 on main changes the output by
a median of 0.001. The change was reverted. The solver behavior behind this is not examined.

![Africa, Europe and Asia with the point join](world-point-merge.png)

With the join, US states change in all rows (median difference 0.05 of the region area at strength 0.3).

## Not covered

- A region smaller than 1e-7 of the map extent (0.01 m on a map of 3000 km in a synthetic test) is still returned
  empty. It now warns.
- In the states output Tennessee is a MultiPolygon with a second part of 1e-8 of its area.
- One region of the compacted Europe (Russia) is invalid on main and on this branch.
