---
title: "Map model, step 6: symbol and tile cartograms take results"
description: A cartogram result can be passed to the symbol and tile functions and is continued in its coordinates; the tile pre-morph on the sphere no longer converts to longitude and latitude and back
kind: pr
pr: 440
url: https://github.com/bright-fakl/carto-flow/pull/440
topic: flow
project: carto-flow
branch: feat/map-model-symbols-tiles
base: main
date: 2026-12-24
related: map-model-plan, map-model-step4-pr
before: symbol functions take a GeoDataFrame; the tile pre-morph on the sphere converts its pieces to longitude and latitude and reads them back
after: symbol functions also take a result; the pre-morph hands its pieces over as they are
inputs: bundled world countries and US states
---

## Short answer

- `create_symbol_cartogram` and `create_layout` take the result of another cartogram or a `CartogramWorkflow`.
- With `projection="auto"`, the result is continued in the coordinates it was computed in, from the computed regions. `create_symbol_cartogram` uses the landmarks of the result unless `landmarks` is given. Passing a table is unchanged.
- Results from a GeoDataFrame do not change.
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

## Tile pre-morph on the sphere

**Correction.** The tile layout on the sphere calls the pre-morph without `sphere=True` (a bug on main from [#386](https://github.com/bright-fakl/carto-flow/pull/386)), so it runs a flat flow cartogram and never reaches the sphere branch changed here. The pre-morph statements below are about `morph_pieces(..., sphere=True)` called directly; what users get is unchanged. [PR 446](https://github.com/bright-fakl/carto-flow/pull/446) fixes the call.

![input and tiles with pre_morph](tiles_premorph.png)

| Compared with main | Result |
|---|---|
| Symbol output: US packing, US tiles (two cases, with `pre_morph`), world packing on the sphere; US tiles with `pre_morph` in the plane | identical |
| Pre-morphed shapes, US states and world countries, sphere | at most 4·10⁻⁸ of a region's area different |
| Vertices of the pre-morphed world | 43,874 (main: 43,875) |
| Warning "1 output regions are not valid polygons" in the pre-morph of the world | no longer raised |
| Peak memory, both pre-morphs in one process | 459 MB (main: 691 MB) |
| Run time, US / world (single runs, vary by a factor of 3 with the compile cache) | 0.8 / 1.3 s (main: 1.2 / 2.0 s) |

The world pre-morph stops short of its targets (mean error 33 %) on main and with this change.

## Sphere calculations in the equal-area plane

This pull request removes the conversion in the pre-morph only. The layouts on the sphere still compute areas, neighbors, tile land cover and outline samples in the cylindrical equal-area plane. [PR 446](https://github.com/bright-fakl/carto-flow/pull/446) shows what moving these to the sphere changes ([report](../sphere-symbols-without-plane-pr/)).

## Verified, and not

- Symbol, tile, flow state and flow sphere tests (selected files), 18 new tests, doctests of the changed modules, mypy, pre-commit. The full suite was not run locally.
- Not measured: inputs other than the bundled ones.

## Reproduce

`figures.py` in this folder.

`_input.py` of the symbol cartograms follows the one of the Voronoi cartogram (pull request 441); the two can be joined after both are merged.
