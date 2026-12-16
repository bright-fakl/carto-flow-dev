---
title: "Save and load for Voronoi and noncontiguous cartograms"
description: VoronoiCartogram and NoncontiguousCartogram get save and load.
kind: pr
pr: 316
url: https://github.com/bright-fakl/carto-flow/pull/316
topic: serialization
project: carto-flow
branch: feat/save-voronoi-noncontiguous
base: main
date: 2026-12-15
before: Voronoi and noncontiguous results can only be exported as tables or GeoJSON.
after: Both classes have save(path) and load(path).
inputs: Six squares with a value column, with an EPSG code, an ESRI system without one, no CRS, and on the sphere.
---

No cartogram results change, so there are no figures.

| | Voronoi | noncontiguous |
|---|---|---|
| geometries and source table, with index and CRS | saved | saved |
| area errors, metrics, options | saved | not applicable |
| scale factors, capped regions, reference density | not applicable | saved |
| landmarks | saved | not applicable |
| recorded history, with cells | saved | not applicable |
| premorph (flow cartogram) | saved, as `Cartogram.save` stores it | not applicable |
| solver diagnostics (`boundary_debug`, `geodesic_debug`) | not saved | not applicable |

Loading a file saved by another class raises a `ValueError` that names the class. The PR also fixes `Cartogram.load` dropping the name of the index. Closes issue 220.
