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
- The coordinates stay in the CRS of the cartogram, because a cartogram's areas are proportional to the data only in that projection. The CRS is written as the legacy `crs` member: the EPSG URN where there is one, otherwise the WKT string. GDAL, GeoPandas and GIS software read it and show the undeformed cartogram. Web map libraries ignore the member and assume WGS 84, so they misplace the file.
- `to_wgs84=True` converts to WGS 84, as RFC 7946 requires, and writes no CRS. A web map then draws the areas in its own projection, so they no longer match the data.
- GeoPandas' own `to_json()` writes no CRS for a CRS without an EPSG code (the ESRI Albers of the census data), and a reader then takes the meters as degrees. The WKT in the `crs` member avoids this; it reads back with an identical CRS.

## Result

The figures are read from the GeoJSON text with `geopandas.read_file` and drawn in the CRS they carry, colored by population.

![four cartograms read back from their GeoJSON](fig_geojson.png)

## Checks

- `tests/test_to_geojson.py` (18 tests): feature count and an attribute column equal those of `to_geodataframe` for all five classes and the written file equals the returned text; the CRS reads back equal for EPSG:3857 and ESRI:102008 and stays absent without a CRS, with bounds equal to 1e-9; `to_wgs84=True` gives degrees and no `crs` member; `save` then `load` of a flow cartogram, a workflow and a symbol cartogram keeps the CRS (EPSG:3857, ESRI:102008, none), and `to_geojson` after loading writes it.
- ruff, mypy on Python 3.10.

## Not covered

- Voronoi and noncontiguous cartograms have no `save`/`load`.
- `level="group"` for symbol cartograms with `tile_count` fails as `to_geodataframe` does (no `group_index` in tiles results); see the removal plan.
- Web map libraries (Leaflet, Mapbox, geojson.io) ignore the `crs` member; they need `to_wgs84=True` and then show distorted areas. Planar viewers (d3 `geoIdentity`, Vega, Plotly) draw the default file undeformed.
