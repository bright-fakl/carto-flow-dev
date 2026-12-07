---
title: "Tiles decoupled from mosaic code, legacy load"
description: TileLayoutResult derives from TiledLayoutResult with allowed_tile_indices and show_allowed; the output builders move to the tiles package; saved grid and mosaic results load as tile results.
kind: pr
pr: 225
url: https://github.com/bright-fakl/carto-flow/pull/225
topic: symbol
project: carto-flow
branch: feat/tiles-decouple
base: main
date: 2026-12-07 14:08
before: main
after: feat/tiles-decouple
inputs: US census states without Alaska and Hawaii (one tile per state; and `tile_count` of about 150 tiles by population), Europe from the bundled world data (EPSG:3035, one tile per country, size pop_est); a 3x3 grid of unit squares with tile counts 4, 5, 3, 6, 4, 5, 3, 4, 6 for the mosaic fixture.
---

## Change

- `_build_geodataframes` and `_build_transforms` move from `layouts/mosaic/__init__.py` to `layouts/tiles/_output.py`. Mosaic imports them from there; `layouts/tiles` no longer imports anything from `layouts/mosaic`.
- `TileLayoutResult` derives from `TiledLayoutResult` and no longer from `MosaicLayoutResult`. It carries `tiles_gdf`, `regions_gdf`, `counts` and `allowed_tile_indices`, which replaces `core_tile_indices` and `pool_tile_indices` (equal for tiles). `GridLayoutResult` and `MosaicLayoutResult` keep their fields and `show_pool` behavior until they are deleted.
- `plot_tiling` of a tile result takes `show_allowed` (bool) and `allowed_edgecolor` in place of `show_pool`, `core_edgecolor`, `ring_edgecolor` and `pool_linewidth`; the line width of the allowed tiles is 1.5. The drawing code is shared with grid and mosaic results through `TiledLayoutResult._draw_tiling`, which takes the sets of marked tiles.
- `LayoutResult.from_serialized` and `SymbolCartogram.load` return a `TileLayoutResult` for `layout_type` "grid", "mosaic" and "tiles", with `layout_type` kept. Plot, restyle and `plot_tiling` work. Metrics, `tiles_gdf` and `allowed_tile_indices` are not stored in a file and are `None` after loading (`show_allowed` then draws nothing extra); nothing is recomputed. The file format is unchanged.
- New fixture `tests/data/saved_cartogram_mosaic.json`, saved by the code before this change, so that the removal of mosaic can keep a legacy-load test.
- `TileLayout` appears only in the Unreleased section of the changelog, so the rename needs no deprecation. Two CHANGELOG bullets.

## Tests

- New `tests/test_symbol_cartogram_legacy_load.py` (11 tests): for the grid fixture and the mosaic fixture, the loaded result is a `TileLayoutResult` with `layout_type` kept, with tiling and assignments and without metrics and `tiles_gdf`; `plot`, `plot_tiling`, `show_allowed=True` (no marked tiles) and `restyle` work; save and load again keeps type, assignments and positions; `from_serialized` maps "grid" and "mosaic" to `TileLayoutResult`. A tile result round-trips through save and load; `show_allowed=True` draws exactly the allowed tiles with `allowed_edgecolor`; the pool fields are gone from tile results.
- Updated tests: baseline round trip (grid, mosaic and tiles all load as `TileLayoutResult`), mosaic serialization test, `core_tile_indices` to `allowed_tile_indices` in the tiles options test, plot vocabulary allowlist.

## Result

No result changes, so there are no figures. Assignments, transform positions and scales, and symbol areas of `TileLayout`, `GridBasedLayout` and `MosaicLayout` with default options are compared with a `git archive` copy of `origin/main` on three inputs:

| input | TileLayout | GridBasedLayout | MosaicLayout |
|---|---|---|---|
| US states without Alaska and Hawaii, one tile per state (49 regions) | identical | identical | assignments and scales identical; positions differ by up to 1.4e-9 (meters) |
| Europe, one tile per country (39 regions) | identical | identical | assignments and scales identical; positions differ by up to 5.6e-9 |
| US states, `tile_count` about 150 (154 tiles) | identical | not run (grid takes no `tile_count`) | assignments and scales identical; positions differ by up to 5.6e-9 |

Two runs of `origin/main` differ from each other by the same amount (up to 1.1e-8 meters) in the mosaic (morph, numba nondeterminism), so this is run-to-run noise, not a change.

## Checks

- `ruff check` and `ruff format --check` on `src` and `tests`: pass.
- mypy on Python 3.10: no issues in 115 files.
- `pytest -k "tiles or mosaic or grid or save or load or plot_tiling or plot_vocabulary or baseline or tilings"`: 959 passed.
- CI on the PR: check-docs, quality, tests-and-type-check (3.10 to 3.13), tests-pandas3, wheel-smoke-test all pass.
- Not done: local `make docs-test` (the gallery step crashed with an `OverflowError` in mkdocs-gallery in a scratch environment; CI check-docs passes); the full test suite locally (CI ran it).
