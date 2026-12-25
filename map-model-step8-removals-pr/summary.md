---
title: "Map model, step 8: removals"
description: Uncalled functions removed and the two readers of a cartogram result merged; results unchanged
kind: pr
pr: 455
url: https://github.com/bright-fakl/carto-flow/pull/455
topic: infra
project: carto-flow
branch: refactor/map-model-leftovers
base: main
date: 2026-12-24
related: map-model-plan
before: two modules that read a cartogram result, functions without a caller
after: one module
inputs: none; checked with the affected tests
---

## The change

No call changes. Passing a result on works as before:

```python
cells = create_voronoi_cartogram(flow)
dots = create_symbol_cartogram(flow, "population")
```

- Private functions without any caller are removed: two cell extraction paths of the Voronoi raster field and a helper
  only they used, a partial overlap separation of the packing simulator, an initial placement of the centroid layout,
  and three small helpers.
- The Voronoi and symbol cartograms read a result in one module, `carto_flow/_result_input.py`.

The old modules that the [plan](../map-model-plan/) lists were already removed by steps 1 to 7.
`geo_utils/plane.py` is still used and stays, as do the public `unpack_geometries` and `reconstruct_geometries`.

## Checked

Voronoi, sphere Voronoi, result input, landmark, packing, centroid, symbol, flow state, animation and public name tests
pass, as do mypy and pre-commit. Results are not changed, so there are no figures. Public names without a caller are
kept. Compaction is not touched.
