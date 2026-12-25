---
title: "Map model, step 8: Voronoi cartograms keep a map"
description: A Voronoi cartogram on the sphere passes the points and borders of its cells on
kind: pr
pr: 466
url: https://github.com/bright-fakl/carto-flow/pull/466
topic: voronoi
project: carto-flow
branch: feat/voronoi-keeps-map
base: fix/compaction-join-borders
date: 2026-12-25
related: map-model-plan, map-model-step8-compaction-pr, map-model-step8-pass-map-pr
before: a following step read the cell polygons, with a point every 0.1 degrees along the cell borders
after: a following step takes the points and borders of the cells
inputs: US states and world countries by population, projection="sphere", default options
---

## The change

On the sphere, a Voronoi cartogram passes on the points and borders of its cells, also when the following call gives
`projection="sphere"`. In the plane nothing changes. "Before" in the figures is the base branch (#470).

```python
cells = create_voronoi_cartogram(states, "Population", projection="sphere")
compacted = compact_coverage(cells)
```

## The failure found on the way: cause and fix

A second Voronoi cartogram of the world by population, from the map of the first, ended at a mean area error of
2410 %.

**Cause.** Two tiny cells, French Southern Territories (weight 2e-8, red) and Antarctica (blue), start on
Kerguelen. They share no border on land with other cells, so together they hold the whole island until the boundary
of another cell reaches it across water. While that boundary crosses water, the mean error does not change. The
solve stops after 20 iterations without 1 % progress, and stopped there. Whether a run reaches this state depends on
where the generators start, which depends on the spacing of the input points: the base branch fails in the same way
for the cells passed as a table with a point every 0.5 degrees.

**Fix.** Iterations are not counted while a group of cells without a shared border to the others holds too much or
too little. Runs that succeeded before give the same result.

![Kerguelen: input, base branch, map with the old solve, map with the fixed solve](kerguelen.png)

In the two good results the island goes to a large cell (light orange) that reaches it across water, and the two tiny
cells keep slivers at the coast.

A test builds the case from boxes: two tiny regions on a detached island reach their areas with input points every
0.2 degrees, every 2 degrees and at the corners only.

## US states, northwest, enlarged

The differences of a following step are small. Dashed or doubled borders in "before" are copies of a border that two
neighbors do not share.

![Northwest of the US: input, before and after for compaction and Voronoi with pre-morph](us_zoom.png)

## US states

![Input, before and after for each following step](us.png)

## World

![Input, before and after for each following step](world.png)

## Measures

Difference between before and after, share of a region's area.

| Following step | US median / largest | World median / largest |
|---|---|---|
| Compaction | 1 % / 7 % | 0.3 % / 35 % |
| Voronoi | stopped before | 28 % / far above 100 % |
| Voronoi with pre-morph | 0.8 % / 6 % | 9 % / far above 100 % |
| Symbols | 0.002 % / 0.02 % | 3 % / 155 % |
| Tiles | none | none in the median, over 100 % for single tiles |

| Case | Before | After |
|---|---|---|
| Compaction, US | warns that 39 rows do not match, 40 s | no warning, 44 s |
| Compaction, world | warns that 140 rows do not match, 95 s | no warning, 105 s |
| Compaction, world, largest area error | 1.55 % | 0.99 % |
| Second Voronoi, US | `GEOSException` | mean area error 0.012 % |
| Second Voronoi, world, mean / largest area error | 0.0016 % / 0.14 % | 0.0014 % / 0.24 % |
| Second Voronoi with pre-morph, US | 0.014 % / 0.15 % | 0.012 % / 0.09 % |
| Second Voronoi with pre-morph, world | 0.012 % / 0.24 % | 0.004 % / 0.23 % |

With pre-morph for the world, the run now also warns that one region of the morphed outlines (row 95) crosses
itself. The morph grid cannot resolve 22 of the 177 regions, before and after.

## Left out

- A result of the plane keeps no map: no following step would use it.
- A second Voronoi cartogram of the table of the cells (`to_geodataframe()`) still stops with a `GEOSException`
  (#469): the union of the cell polygons has holes of rounding size.
- Two equal tiny regions on a small detached island can miss their areas by up to 16 %, with or without this change.
- The map is read from the cell polygons without their drawing points, not built from the corners of the cells. The
  cut of a cell to the land is made in longitude and latitude and needs the drawn edges; building from corners would
  need a polygon clipper on the sphere.
