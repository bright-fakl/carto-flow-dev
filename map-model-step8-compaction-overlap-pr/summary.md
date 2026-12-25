---
title: "Map model, step 8: covered parts leave the map of a compaction"
description: A following step no longer reads parts that the compaction on the sphere covers, so its regions are valid
kind: pr
pr: 467
url: https://github.com/bright-fakl/carto-flow/pull/467
topic: infra
project: carto-flow
branch: fix/compaction-map-overlaps
base: main
date: 2026-12-25
related: map-model-plan, map-model-step8-compaction-pr, map-model-step8-voronoi-map-pr
before: the table united a region with its parts that it covered, the map kept both
after: the map loses the covered area as the table does
inputs: US states by population, flow cartogram on the sphere at grid 64, then compaction
---

## Cause

A compaction on the sphere leaves a very small island where it is and moves the coast next to it. The coast can
pass over the island. The result table unites the two, but the map that a following step takes held both, so the
region drawn from it had one outline inside another.

## The fix

The compaction already united overlapping parts of a region when it made the result table. The map that is passed on
was not changed. Now, when such an overlap exists:

1. The regions of the map are drawn as polygons.
2. The parts of each invalid region are united, which removes the covered island.
3. The map is read again from those polygons.

Without an overlap the map is left as it was. It is also left as it was if a region of the result is empty.

This repairs the map after the fact. It does not stop the coast from passing over the island.

## Figures

The minimal case, zoomed on the island. The coast of the mainland moves up over the island. The result table is one
outline; before the fix, what was passed on still held the island inside it, which is not a valid polygon. The script is
`make_zoom.py`.

![Zoom on the island](zoom.png)

On US states the covered island is too small to see at map scale:

![Input, before and after for each step](us.png)

## Measures

The table of the compaction is unchanged. Difference in the following steps, share of a region's area:

| Following step | median | largest |
|---|---|---|
| Second compaction | 2 % | 8 % |
| Voronoi | 0.8 % | 3.5 % |
| Symbols | 9 % | 35 % |

The maps before and after differ in region areas by 0.0014 % at most. The symbol layout reacts to small changes of
its input.

## Left out

- Why the coast passes over the island is not changed: the island is left in place as before.
- A second compaction did not warn in this case before either, since it takes the map and does not check it.
