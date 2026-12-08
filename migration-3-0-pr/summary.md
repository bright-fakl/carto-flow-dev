---
title: "Migration guide for 3.0"
description: A guide for moving from 2.x to 3.0, with before and after code for grid and mosaic users; docs only, no result changes.
kind: pr
pr: 228
url: https://github.com/bright-fakl/carto-flow/pull/228
topic: symbol
project: carto-flow
branch: docs/migration-3-0
base: main
date: 2026-12-07 18:00
before: main at 713a4f8
after: docs/migration-3-0
inputs: US states (python blocks of the page); tests/data/saved_cartogram.json and saved_cartogram_mosaic.json for loading old results.
---

## Change

- New page `docs/migrating-to-3.0.md`, next to `migrating-to-2.0.md`; one nav entry in `mkdocs.yml`, one sentence each in the CHANGELOG and README. No source edits.
- Sections: what changes for results (all tile indices differ, no 2.x layout can be reproduced); grid to tiles; mosaic to tiles (`pre_morph` default False first, then `compactness`, `components`, `tile_count` and `group_by` in place of `extra_tile_rings`, `min_overlap_frac`, `min_one_tile_per_region`); result class and fields; symbol order; `plot_tiling` with `show_allowed`; removal of `SymbolShape` and `SymbolOrientation`; loading saved 2.x results; neighbors and their effect on `pre_scale` and packing; `geo_utils` (`find_adjacent_pairs` to `find_bordering_pairs`); packing names and removed deprecated names; tilings; an 11-item checklist.
- A "New in 3.0" section on `to_geojson(path=None, to_wgs84=False, ...)`: return value, CRS member, `to_wgs84` (areas are no longer proportional in a web map's own projection), with a verified snippet for a flow cartogram and a tile `SymbolCartogram`.
- A 2.x `tile_size` has no conversion to `tile_scale` (a factor on the tile area); the page says to start from the default 1.
- The error texts for `layout="grid"` and `"mosaic"` and for the removed imports are the wording of the removal proposal. They need to be aligned with the wording of the removal PR once it exists.

## Tests

No code changed. Checks of the page:
- 12 of 15 python blocks (the 11 that target 3.0 plus the `to_geojson` block; three are marked 2.x and not run) ran in order against main, among them: grid to tiles, `tile_scale=1.5`, mosaic to tiles with `pre_morph=True`, `tile_count`, `tile_size_expansion="shared"`, `group_by`, result fields and metrics, `plot_tiling(show_allowed=True)`, packing with `pre_scale`, `find_bordering_pairs`, loading a 2.x grid file. Three blocks marked 2.x are not run.
- A saved mosaic file loads as `TileLayoutResult` with `layout_type` "mosaic" (checked outside the page).
- On main, removed `TileLayout` options (`extra_tile_rings`, `tile_size`, `morph`, `origin_weight`) raise `TypeError`; `layout="topology"` raises `ValueError`; `CirclePackingLayout` raises `ImportError`.

## Result

Not verifiable yet: the error texts of the removal PR; the page claims `layout="grid"` and the Grid and Mosaic classes raise, while on main they still work.

## Checks

Quality, tests, pandas3, wheel-smoke-test and check-docs (strict mkdocs build) pass; tests 3.10 to 3.13 pass on the later commit 8b1d806 as well.
