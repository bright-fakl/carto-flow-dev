---
title: "to_geojson on every cartogram result"
description: Each cartogram result class gets to_geojson(), the rows of to_geodataframe as GeoJSON in WGS 84; shown read back for four cartograms.
kind: pr
pr: 219
url: https://github.com/bright-fakl/carto-flow/pull/219
topic: infra
project: carto-flow
branch: feat/cartogram-to-geojson
base: main
date: 2026-12-05 23:00
before: main
after: feat/cartogram-to-geojson
inputs: US census states without Alaska and Hawaii (Albers projection), population column; flow, noncontiguous, Voronoi and symbol (hexagon grid) cartograms.
---

## Change

- `to_geojson(path=None, ...)` on `Cartogram`, `CartogramWorkflow`, `SymbolCartogram`, `VoronoiCartogram` and `NoncontiguousCartogram`. It returns the rows of `to_geodataframe` as GeoJSON text, or writes them to `path` and returns None. It takes the arguments of `to_geodataframe`. The proportional module has no result class.
- Coordinates are converted to WGS 84 (EPSG:4326) when the data has a CRS, as GeoJSON requires. Without a CRS they are written unchanged.
- The first version kept the projected coordinates. geopandas then writes a legacy `crs` member, and GDAL could not read the ESRI Albers CRS of the census data back (the file was placed at degrees in the wrong CRS). Writing WGS 84 reads back correctly everywhere.

## Result

The figures below are read from the GeoJSON text with `geopandas.read_file`, colored by population.

![four cartograms read back from their GeoJSON](fig_geojson.png)

## Checks

- `tests/test_to_geojson.py` (6 tests): feature count and an attribute column equal those of `to_geodataframe` for all five classes, the written file equals the returned text, and a projected input gives degrees.
- ruff, mypy on Python 3.10.

## Not covered

- `level="group"` for symbol cartograms with `tile_count` fails as `to_geodataframe` does (no `group_index` in tiles results); see the removal plan.
- Reprojection round trips are exact to about 1e-9 degrees, not bit-identical.
