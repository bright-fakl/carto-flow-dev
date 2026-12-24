---
title: "Map model, step 6: symbol and tile cartograms take results"
description: A cartogram result can be passed to the symbol and tile functions and is continued in its coordinates; two bugs of the tile layout on the sphere are fixed
kind: pr
pr: 440
url: https://github.com/bright-fakl/carto-flow/pull/440
topic: flow
project: carto-flow
branch: feat/map-model-symbols-tiles
base: main
date: 2026-12-24
related: map-model-plan, map-model-step4-pr
before: symbol functions take a GeoDataFrame; on the sphere, regions of several polygons have no outline and the tile pre-morph is flat
after: symbol functions also take a result; every region has an outline and the pre-morph runs on the sphere
inputs: bundled world countries and US states
---

## Short answer

- `create_symbol_cartogram` and `create_layout` take the result of another cartogram or a `CartogramWorkflow`.
- With `projection="auto"`, the result is continued in the coordinates it was computed in, from the computed regions. `create_symbol_cartogram` uses the landmarks of the result unless `landmarks` is given. Passing a table is unchanged.
- Two bugs of the tile layout on the sphere are fixed (below). Because of them, **sphere tile results change**. Packing and centroid results from a GeoDataFrame, and results on the plane, do not.
- The sphere layouts still compute in the equal-area plane of the sphere. See "Open for the reviewer".

```python
flow = create_flow_cartogram(gdf, "population")
symbols = create_symbol_cartogram(flow, "population")
tiles = create_symbol_cartogram(flow, tile_count="seats", layout="tiles")
```

## Passing a result

- **`auto` and a result that records its coordinates:** flat or sphere as the result was computed. On the sphere, edges are the shortest paths between the points of the flow cartogram.
- **A sphere result** is not continued on the sphere with a layout or arguments that the sphere does not support (`pre_scale`, tile `offset`, a tiling other than hexagons); `auto` then chooses from its polygons. Regions that cover a small part of the earth can need too many tiles on the sphere; the error says to pass `result.to_geodataframe()`.
- **An explicit `projection`** (or None) applies to the polygons of the result, as to any table. So a flat result can be passed to a sphere computation; input without a coordinate system raises `ValueError` there.

In each figure the lower left takes the result and the lower right its `to_geodataframe()`. The numbers are the median and largest area that differs per symbol.

US states, computed as given by both (no difference):

![input, flow cartogram, symbols of the result, symbols of its polygons](chain_plane.png)

US states in longitude and latitude: the result is continued in the projection of the flow cartogram, while the polygons get a projection centered on the morphed regions (11 % median, 76 % largest):

![input, flow cartogram, symbols of the result, symbols of its polygons](chain_auto.png)

World countries on the sphere: the result uses the shortest paths between its points, the polygons have straight edges in longitude and latitude (25 % median, 209 % largest: small symbols move by more than their size):

![input, flow cartogram, symbols of the result, symbols of its polygons](chain_sphere.png)

## Two fixes in the tile layout on the sphere

"Before" is this pull request without the fixes, which behaves like main for these cases.

**1. Regions of several polygons had no outline** (from [#370](https://github.com/bright-fakl/carto-flow/pull/370)). `shapely.get_rings` returns nothing for a MultiPolygon, 26 of the 49 US states here. Coasts, nearby regions, islands and the order of the tiles were computed without them.

![coast share of the US states](fix_coast_us.png)

![world, one tile per region](fix_world_tiles.png)

![world, tile counts](fix_world_tiles_count.png)

**2. The pre-morph was flat** (from [#386](https://github.com/bright-fakl/carto-flow/pull/386)). The layout called it without `sphere=True`, so it ran a flow cartogram in the flat equal-area view, although the changelog says that it runs on the sphere.

![shapes after the pre-morph](fix_premorph_shapes.png)

![US states with pre-morph](fix_us_tiles_premorph.png)

| case | tiles with the same region as before | before | after |
|---|---|---|---|
| world, one tile per region | 96 of 177 | 226 of 313 real neighbors have touching tiles; 4 land holes | 230 of 313; 0 land holes |
| world, tile counts | 220 of 435 | 182 of 313; 2 stray tiles | 214 of 313; 6 stray tiles |
| US states with pre-morph | 20 of 49 | 93 of 107; median distance of tiles from their region 538 km | 92 of 107; 592 km |
| US states, mean / largest area error after the pre-morph | | 0.4 % / 4.2 % | 1.0 % / 7.1 % |
| point input, regions near the pole and across longitude 180 | all the same | | |

The pre-morph on the sphere ends a little further from its targets than the flat one did at the same number of iterations, and the US tiles lie slightly further from their states. Peak memory of the comparison script falls from 642 to 529 MB: the search for nearby regions now works one region at a time.

## Sphere calculations in the equal-area plane

The layouts on the sphere still compute areas, neighbors, tile land cover and outline samples in the cylindrical equal-area plane. [PR 446](https://github.com/bright-fakl/carto-flow/pull/446) shows what moving these to the sphere changes ([report](../sphere-symbols-without-plane-pr/)).

## Verified, and not

- Symbol, tile, flow state and flow sphere tests (selected files), 20 new tests, doctests of the changed modules, mypy, pre-commit. The full suite was not run locally.
- Not measured: inputs other than the bundled ones.

## Reproduce

`figures.py` for the figures of passing a result. For the two fixes: `run.py`, `coastfig.py` and `morph.py`, each run once before and once after, then `fig440.py`.

`_input.py` of the symbol cartograms follows the one of the Voronoi cartogram (pull request 441); the two can be joined after both are merged.
