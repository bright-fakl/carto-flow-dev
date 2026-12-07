---
title: "Tile map preset, README, docs and examples use the tiles layout"
description: tile_map_cartogram, the README, the tutorial, the how-to guides, the explanations and the gallery move from the grid and mosaic layouts to the tiles layout, so that the removal PR does not touch consumers.
kind: pr
pr: 226
url: https://github.com/bright-fakl/carto-flow/pull/226
topic: symbol
project: carto-flow
branch: feat/tiles-consumers
base: main
date: 2026-12-07 15:07
before: main at 8eedddc
after: 1b07461
inputs: US states (load_us_census), US congressional districts, House seats by the Hamilton method, world population (load_world)
---

## Change

- `tile_map_cartogram` keeps its name and signature (`gdf, spacing, rotation, show_progress`) and is built on `TileLayout(tiling="hexagon", spacing=..., rotation=...)` with the hexagon styling as before.
- README, `scripts/make_readme_figure.py` and `cartogram-example.png`, the tutorial, the tile-count and pre-morph how-tos, the pipeline, tile layout and tiling system explanations, the reference index and three gallery examples use `layout="tiles"`. The two mosaic gallery examples are renamed `plot_symbol_tile_count.py` and `plot_symbol_tile_groups.py`.
- The `create_symbol_cartogram` and `create_layout` docstring examples use "tiles".
- The tile-count how-to section on small land masses is rewritten: tiles drops no region (177 of 177 countries at their count, 304 tiles with the floor of one tile).
- Left for the removal PR: the grid and mosaic explanation pages and their entries, `choose-grid-or-mosaic-layout.ipynb` and its entries, the grid and mosaic tests, registry and exports, docstring mentions in `data_prep.py`, `layout_result.py`, `plot_results.py`, and the grid sentence on `default_size_normalization` in `api.py`.
- CHANGELOG: two bullets under Changed.

## Tests

- Switched to `TileLayout` where grid was only a convenience: `test_integration`, `test_symbol_cartogram_coverage`, `test_symbol_plot_vocabulary`, `test_symbol_style`, `test_symbol_cartogram_baseline`. New test `test_tile_map_cartogram_uses_tiles_layout`.
- Left for PR 4 because they test grid or mosaic themselves: `test_symbol_cartogram_mosaic`, `test_tiling_cartogram`, `test_tiling_lattice_options`, `test_tiling_layouts_golden`, `test_symbol_cartogram_zero_size`, `test_symbol_cartogram_group_by_support`, the grid and mosaic cases of `test_symbol_cartogram_baseline`, the legacy-load test.
- Changed notebooks (tutorial, tile-count-maps) were executed cell by cell before and after: no errors. The changed and renamed gallery examples ran as scripts: no new warnings (the runs on `main` warn about the mosaic pre-morph polygons).

## Result

Left of each figure: `main` (grid or mosaic). Right: this branch (tiles). Same data and size. Tile choices differ, as expected, since the layout changes.

![tile_map_cartogram on the US states](preset_side_by_side.png)

figure: preset_side_by_side.png — `tile_map_cartogram(states)`.

![README figure](readme_figure_side_by_side.png)

figure: readme_figure_side_by_side.png — `cartogram-example.png`: the symbol panel changes with the layout; the dot density panel differs only by its random dots.

![Gallery Symbol Cartogram](gal_cartogram_side_by_side.png)

figure: gal_cartogram_side_by_side.png — gallery "Symbol Cartogram" (same code as the README symbol example).

![Gallery Symbol Styling](gal_styling_side_by_side.png)

figure: gal_styling_side_by_side.png — gallery "Symbol Styling".

![Gallery Visualize Tiling Grid](gal_plottiling_side_by_side.png)

figure: gal_plottiling_side_by_side.png — gallery "Visualize Tiling Grid".

![Gallery tilegram with tile_count](gal_tilecount_side_by_side.png)

figure: gal_tilecount_side_by_side.png — tilegram with `tile_count` (MosaicLayout before, TileLayout after). Some Pacific states look interleaved (a CA tile in the WA row).

![Gallery tilegram of grouped districts](gal_tilegroups_side_by_side.png)

figure: gal_tilegroups_side_by_side.png — tilegram of grouped districts (MosaicLayout before, TileLayout after).

![How-to tile counts, House seats](howto_tile_count_seats_side_by_side.png)

figure: howto_tile_count_seats_side_by_side.png — how-to "tile count maps", House seats.

![How-to tile counts, world](howto_tile_count_world_side_by_side.png)

figure: howto_tile_count_world_side_by_side.png — how-to "tile count maps", world population. Before: red marks cells seeded by `min_one_tile_per_region`. After: red marks one-tile countries.

![How-to tile counts, districts](howto_tile_count_districts_side_by_side.png)

figure: howto_tile_count_districts_side_by_side.png — how-to "tile count maps", districts.

![Tutorial, symbols on tiles](tutorial_symbols_on_tiles_side_by_side.png)

figure: tutorial_symbols_on_tiles_side_by_side.png — tutorial, symbols on tiles.

![Tutorial, several tiles per region](tutorial_several_tiles_side_by_side.png)

figure: tutorial_several_tiles_side_by_side.png — tutorial, several tiles per region.

Viewed by the agent: preset, README, tile_count and tile groups gallery, tiling plot gallery. The other seven were made by the same script and not opened.

With the default `show_progress=True`, `TileLayout` prints `[tiles] ...` lines; the gallery example `plot_symbol_cartogram.py` now passes `show_progress=False`. `size_normalization` is not passed in any consumer: the tiles default `"max"` matches the grid default.

## Checks

- ruff check and format --check on src, tests, scripts and docs/examples: pass.
- mypy on Python 3.10: no issues in 114 files.
- `pytest -k "preset or tile_map or styling or plot or baseline or tiles"`: 468 passed.
- Strict mkdocs build of the whole site: exit 0, no warning or error lines.
- CI on the PR: all 8 checks pass, including check-docs.
- Not verified: unchanged notebooks and examples (the docs build executed them, but their output was not reviewed).
