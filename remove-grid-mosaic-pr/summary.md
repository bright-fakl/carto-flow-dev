---
title: "Remove the grid and mosaic layouts"
description: The grid and mosaic layouts and their options, result classes and tests are removed; the old keys and names raise errors that name the replacement, and saved results still load as TileLayoutResult.
kind: pr
pr: 229
url: https://github.com/bright-fakl/carto-flow/pull/229
topic: symbol
project: carto-flow
branch: feat/remove-grid-mosaic
base: main
date: 2026-12-07 18:30
before: main at 713a4f8 (tag archive/grid-mosaic-last)
after: feat/remove-grid-mosaic
inputs: tests/data/saved_cartogram.json (grid) and saved_cartogram_mosaic.json (mosaic) for legacy loading; US states and the zero-count inputs of the ported mosaic tests.
---

## Change

- 36 files, 459 insertions, 6669 deletions. Deleted: `layouts/grid/`, `layouts/mosaic/`, the two explanation pages, the grid-or-mosaic how-to, and the grid and mosaic test files and golden data.
- `layout="grid"` or `"mosaic"` raises `ValueError`: "The 'grid' layout was removed in carto-flow 3.0.0; use 'tiles'. See the 3.0 migration guide." (removed-keys table in `get_layout`).
- `GridBasedLayout`, `MosaicLayout`, `GridBasedLayoutOptions`, `MosaicLayoutOptions`, `GridMetrics`, `MosaicMetrics`, `HungarianOptions`, `SymbolShape` and `SymbolOrientation` raise `ImportError` naming the replacement (or saying there is none), from `__getattr__` in `carto_flow`, `symbol_cartogram` and `symbol_cartogram.layouts`. One shared `removed_name` helper in `layouts/base.py` also serves the `CirclePacking*` names. `hasattr` raises for these names too.
- `layouts.grid` and `layouts.mosaic` give a plain `ModuleNotFoundError`.
- Also removed: `GridLayoutResult`, `MosaicLayoutResult`, the base `plot_tiling`, `show_pool`, `core_edgecolor`, `ring_edgecolor`, `pool_linewidth`, `TilingPlotResult.ring_tiles`, `LayoutData.components` and `component_labels`. `TilingPlotResult.core_tiles` is renamed `allowed_tiles`.
- Saved grid and mosaic results load as `TileLayoutResult` with `layout_type` kept.
- Nothing was moved: tiles no longer imported from grid or mosaic after the earlier decoupling. `geo_utils` is untouched.

## Tests

- New `test_symbol_cartogram_removed_layouts.py`: both keys, each of the nine names in both packages (message, `from` form, `hasattr`, not in `__all__`), unknown names, gone modules and classes.
- New `test_symbol_cartogram_tiles_ported.py` (35 tests): zero tile counts, `pre_scale`, no overlap and tile area, ported from the mosaic tests.
- Six existing test files switched to tiles. The "layout that ignores group_by" tests use a small stand-in layout, because every shipped layout supports `group_by`.
- Not ported: ring swap-back, chain repair, calibration, inner sea, `min_one_tile_per_region`, and the golden metrics of grid and mosaic.
- Full suite 2219 passed, 2 skipped, 4 xfailed; ruff, mypy and pre-commit clean.

## Result

No example, notebook or figure depended on the two layouts; none changed. Remaining mentions of mosaic or grid: CHANGELOG history, `migrating-to-2.0.md`, the removed-names tables, the legacy-load path, and the tests of those errors.

Found while porting tests, not fixed here:
- `TileLayout` with one tile per region and `pre_scale=True` raises `IndexError` in `tiles/_single.py:143` (`_outline_points`) when a zero-size island collapses to a point.
- Zero-count tests with `pre_morph=True` emit a divide-by-zero `RuntimeWarning` from `flow_cartogram/workflow.py:205`.

## Checks

All 8 CI checks pass; merged as 858c92a after PR 228 (2026-12-07) (quality, tests 3.10 to 3.13, pandas3, wheel-smoke-test, check-docs). The error text refers to the 3.0 migration guide, which PR 228 adds, so 228 should merge with or before this PR.
