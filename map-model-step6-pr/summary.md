---
title: "Map model, step 6: symbol and tile cartograms take results"
description: A cartogram result can be passed to the symbol and tile functions; the tile pre-morph on the sphere no longer converts to longitude and latitude and back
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

- `create_symbol_cartogram` and `create_layout` take the result of another cartogram. The result stands for its `to_geodataframe()`.
- Results from a GeoDataFrame do not change.
- The sphere layouts still compute in the equal-area plane of the sphere. See "Open for the reviewer".

```python
flow = create_flow_cartogram(gdf, "population")
symbols = create_symbol_cartogram(flow, "population")
tiles = create_symbol_cartogram(flow, tile_count="seats", layout="tiles")
```

## Passing a result

Both chains give identical symbols from the result and from its polygons (largest difference of a symbol center: 0).

In the plane, US states by population:

![input, flow cartogram, symbols of the result, symbols of its polygons](chain_plane.png)

On the sphere, world countries by population (drawn in Equal Earth):

![input, flow cartogram, symbols of the result, symbols of its polygons](chain_sphere.png)

- **Projection:** `projection` of the symbol function applies to the table of the result, in the coordinate system of the input. With `"auto"`, the projection is chosen for the morphed regions, which can differ from the one the flow cartogram computed in.
- **Plane result, computation on the sphere** (not covered by the plan): no special handling. The table is in the input coordinate system and is read on the sphere like any table: longitude and latitude edges as shortest paths, edges of projected input with a point every 25 km along the straight line. Input without a coordinate system raises `ValueError`, as for a table.
- **Landmarks** of a flow result are not carried over; pass `landmarks=` to the symbol function.

## Tile pre-morph on the sphere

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

## Open for the reviewer

The plan says step 6 removes "conversion to and from the flat plane". This pull request removes the one in the pre-morph. The layouts on the sphere still compute region areas, neighbors, tile land cover and outline samples in the cylindrical equal-area plane, and convert to longitude and latitude from there. Computing these on the sphere would change results and is more than a change of input, so it is not done here.

- **Recommended:** accept the plane as a calculation step for these layouts, as decided for compaction.
- **Alternative:** move these calculations to the sphere in a separate pull request, with figures.

## Verified, and not

- Symbol, tile, flow state and flow sphere tests (selected files), 11 new tests, doctests of the changed modules, mypy, pre-commit. The full suite was not run locally.
- Not measured: inputs other than the bundled ones.

## Reproduce

`figures.py` in this folder.
