---
title: "Why compaction memory grows with fine detail"
description: Which inputs make compact_coverage use much memory, where the memory goes, and remedies with measurements.
kind: exploration
status: led-to
topic: compaction
project: carto-flow
date: 2026-12-27
related: sphere-compaction-conic-pole
closed: 2027-01-02 02:20
---
Exploration only; the library is unchanged. It follows PR [512](https://github.com/bright-fakl/carto-flow/pull/512) (issue [510](https://github.com/bright-fakl/carto-flow/issues/510)). All runs were under a 4.5 GB address space limit.

## Short answer

- The compaction keeps every pair of a mesh vertex and a mesh edge closer than two mesh spacings (`2h`, with `h` 1/20 of the square root of the mean region area). Memory follows the number of such pairs.
- Pairs explode where many vertices lie within `2h`: a few large regions (large `h`) with many vertices on short edges.
- Real data does reach this, mostly **not through holes but through detailed coasts**: where one chord of a coast arc would cross another (a fjord or inlet), the mesh halves the spacing of the **whole arc**, up to 12 times. Canada's main coast ends at 1/33 of the spacing it needs.
- Tiny holes matter when they are real (lakes) or are slivers from polygons simplified one by one and then dissolved. Each hole gets at least 24 vertices.
- On the bundled US and world maps the problem does not arise.

## Which inputs

Pairs of the mesh of the input, counted without storing them.

| Input | regions | mesh vertices | pairs |
|---|---|---|---|
| US states | 49 | 3,836 | 46 thousand |
| US congressional districts | 432 | 26,420 | 0.30 million |
| US counties | 3,108 | 177,852 | 1.2 million |
| US counties, each simplified on its own (2 to 30 km, gaps between neighbors) | 3,108 | 216,000 to 239,000 | 1.8 to 2.1 million |
| World countries, bundled | 177 | 18,400 | 0.16 million |
| US or world dissolved to one region | 1 | 222 and 483 | 3 and 5 thousand |
| Flow cartogram of US counties by population | 3,108 | 208,394 | 2.2 million |
| Indonesia, Philippines, Greece (Natural Earth 10 m, one region) | 1 | 379 to 497 | 3 to 5 thousand |
| Finland, lakes removed (10 m) | 1 | 2,601 | 0.89 million |
| Norway (10 m) | 1 | 4,576 | 0.76 million |
| World countries (10 m) | 258 | 72,549 | 5.2 million |
| Canada (10 m) | 1 | 9,798 | 4.8 million |
| Canada, lakes removed (10 m) | 1 | 20,530 | 13 million |
| US counties simplified on their own at 2 km, then dissolved (3,458 sliver holes) | 1 | 86,717 | about 370 million (sampled) |

Gaps between neighboring regions cost little: they lie between regions and are not rings. The same gaps become holes once the regions are dissolved, and the last row would need tens of GB. It was not run.

Islands do not add rings: detached parts below 1 % of their region are kept out of the mesh. Not measured: polygons traced from rasters, and results of nested cartograms or Voronoi cartograms.

## Where the memory goes

**Pair search.** The candidates are built from pairs of edge boxes and expanded to four vertex-edge candidates each. This peaks at 156 to 191 bytes per kept pair, against about 24 bytes that stay. For 121 holes, the search alone adds 1.1 GB of the 1.7 GB peak.

**Solver.** It keeps the pairs, their distances and flags for the whole step (about 40 bytes per pair, plus temporary arrays in each step test). The sparse matrix is not a factor here: only nearly touching pairs enter it (at most 18 thousand in these cases). The pair lists are already sparse; no mostly zero dense array was found.

**Minimum of 24 vertices per ring** (`min_ring_vertices`). Decides the hole cases, has no effect on coasts.

| pairs | 24 (now) | 8 | 4 |
|---|---|---|---|
| 121 holes of 2 km in a 1,000 km square | 8.4 million | 0.94 million | 0.23 million |
| Canada, lakes removed | 13.2 million | 7.1 million | 6.9 million |
| Canada, Norway | unchanged | unchanged | unchanged |

**Mesh spacing and search radius.** At a radius of `h`, `h/2` and `h/4` instead of `2h`, Canada has 2.1, 0.90 and 0.39 million pairs instead of 4.8 million. The radius follows from the largest step a vertex may take, so it cannot be lowered alone.

**Halving of whole arcs.** Splitting only the chords that cross, in a prototype of the mesh step:

| pairs | now | split crossing chords only | and ring minimum 8 |
|---|---|---|---|
| Canada | 4.8 million | 16 thousand | |
| Norway | 0.76 million | 15 thousand | |
| Finland, lakes removed | 0.89 million | 52 thousand | |
| Canada, lakes removed | 13.2 million | 4.2 million | |

The number of vertices also depends by chance on the coordinates: the same Canada in two projections gives meshes of 5,522 to 10,781 vertices, and with lakes removed, EPSG:3978 input ran out of memory while equal-area input ran.

![Canada mesh: now and with only the crossing chords split](mesh.png)

## Full runs

Same data in an equal-area projection; `strength` 0.3.

| Case | now | chunked pair search | split crossing chords, ring minimum 8, chunked |
|---|---|---|---|
| Canada | 238 s, 1.6 GB | not timed | 7 s, 0.47 GB |
| Canada, lakes removed | 274 s, 3.6 GB | not timed | 28 s, 0.60 GB |
| Norway | 15 s, 605 MB | 13 s, 532 MB | 10 s, 436 MB |
| Finland, lakes removed | 28 s, 661 MB | 30 s, 580 MB | 2 s, 402 MB |
| 121 holes | 41 s, 1.7 GB | 38 s, 1.25 GB | 15 s, 0.49 GB |

The prototype changes the result, and for Canada visibly: Hudson Bay stays open now and is closed with the split chords. Which of the two is closer to what the method should give is not settled: the present run uses a mesh about 30 times finer than its spacing on the whole coast, and may stop before it has converged.

![Canada compacted: now and with only the crossing chords split](result.png)

## Remedies

| Remedy | Memory | Run time | Results |
|---|---|---|---|
| 1. Build the pair candidates in chunks of edges | pair search 40 to 65 bytes per pair instead of 156 to 191; whole run 12 to 26 % lower | whole run about the same (search alone: -3 % to +80 %) | identical (same pair lists, same output) |
| 2. Split only the chords that cross, not the whole arc | up to 300 times fewer pairs on detailed coasts | Canada 238 s to 4 s | change where an arc is halved now: large on detailed coasts; on bundled maps 5 arcs (states), 6 (districts), none (counties, world) |
| 3. Keep small holes out of the mesh and move them as rigid shapes, as small islands are | removes the holes' vertices; needed for the sliver case | lower | holes keep their shape instead of being rounded |
| 3b. Fewer vertices for rings much smaller than `h` | 9 times fewer pairs for 121 holes with 8 | 121 holes: 41 s to 15 s | small rings get coarser |
| 4. Search radius per feature size | lower | lower | needs step limits per vertex; changes the safety rule of the solver |

**Recommendation.** Do 2 first: it removes the cause that real data reaches, and leaves maps without crossing chords almost as they are. It needs the Canada figure judged, and a comparison on more coasts. Do 1 with it: it is small and changes no result. Then decide on 3 for lakes and slivers. Do not start on 4.

Issue [327](https://github.com/bright-fakl/carto-flow/issues/327) (compaction of thousands of regions is slow) is a different case: US counties have 1.2 million pairs, so pair memory is not what holds it back.

## Limits of these numbers

- The prototype of remedy 2 changes only the first mesh step, not the resampling after a change of neighbors.
- "Chunked" was measured by replacing the pair search in a run; its effect on the solver arrays was not attempted.
- Natural Earth 10 m data is not bundled with the package.
