---
title: "Tiles layout: options for every input"
description: Tile-level sizes (size_normalization, tile_size_expansion), symbols in input order with group_index and correct displacement vectors, and compactness and components for one tile per region.
kind: pr
pr: 222
url: https://github.com/bright-fakl/carto-flow/pull/222
topic: symbol
project: carto-flow
branch: feat/tiles-options
base: main
related: tile-options-audit, tile-size-pr
date: 2026-12-06 17:15
before: main, 320d51b
after: feat/tiles-options, 7e8d9f5 (draft)
inputs: US states (one tile per region, grouped by region, as tile_count with House seats), Europe, Africa, Asia, South America, North America, counties of Massachusetts and Maryland, districts of Illinois, Michigan and Virginia; hexagon lattice.
---

## Change

Three commits on `main`, in this order.

1. Tile-level sizes. `TileLayout` draws the symbols from `data.sizes` (sizes of the tiles), not from the region sizes. The tile has the area of the largest symbol. The default `size_normalization` of the layout is `"max"` (largest symbol = mean area of a needed tile, the previous tile size); `"total"` gives larger tiles when the sizes differ; `tile_size_expansion="shared"` with `tile_count` makes the symbols of a region with k tiles `1 / sqrt(k)` times as large. A given `tile_size` replaces `size_normalization`. Same behavior with one tile per region, `tile_count` and `group_by`.
2. Symbols in input row order, `group_index` with `tile_count`, `get_displacement_vectors()` and `plot_displacement` by `source_indices` (also fixes `tile_count`, and `MosaicLayout` with a tile count).
3. `compactness` and `components` for one tile per region. `compactness=None` is the default of the input: 0.75 with `tile_count` or `group_by`, 0 with one tile per region. With one tile per region, 0 and `"separate"` restrict nothing (the previous layout); a larger value, or `"connected"` or `"spaced"`, uses the allocation of the tile-count path and limits each region to the usable tiles of its own land part. The warning that both are ignored is removed.

Not changed: neighbor tests (decision 8), `distance_tolerance`, `adjacency_mode`.

## Default options give the same tiles as `main`

`same_tiles.py` saves the tile of every region on `main` and compares it with the branch. 33 single-tile inputs of the tile-quality harness (11 maps: US states, five continents, five single states; 12 district sets; 10 county sets) and 16 grouped and tile-count inputs (districts, divisions, regions, world, four state groups, seats, three population tile counts, four county tile counts): identical on all 49, after each of the three commits. The test inputs use no size column; the sized cases are in the figures below and change by design.

## 1. Sizes

Before: any `size_normalization`, and `copied`, give the left panel (the options had no effect). After: right panel. Tile size is `TileMetrics.tile_size`. Tiles drawn are the tiles used.

![size options](fig_size.png)

figure: fig_size.png — Left before, right after. Rows 1 and 2: states with size = Population, one tile per region and grouped by region, `size_normalization` max against total (the tile size is 2.4 times larger, the tile area 5.9 times; the layout covers far more than the land). Rows 3 and 4: House seats, `tile_size_expansion` copied against shared, without and with a size column (with Population, the shared symbols are about equal because the population follows the seats).

## 2. Symbol order and displacement

`plot_displacement` with the states (size = Population) and the House seats (`tile_count`), before and after.

![displacement before](fig_displacement_before.png)
![displacement after](fig_displacement_after.png)

figure: fig_displacement_before.png — Before: arrows join symbols to the wrong regions; `tile_count` raises `ValueError`.
figure: fig_displacement_after.png — After: each arrow starts at the centroid of the region of its symbol.

Tests check, for one tile per region, `group_by` and `tile_count`: `symbols["original_index"]` is non-decreasing (the identity without `tile_count`), `tiles_gdf` has the same order, `get_displacement_vectors()` equals symbol position minus the centroid of the region and matches the `_displacement` column, `group_index` is the group (`group_by`), the region (`tile_count`), and absent otherwise.

## 3. Compactness and components for one tile per region

Before: the options were ignored (the left panel is the default, which is unchanged). `compactness_measure.py` (`compactness.txt`) measures 11 inputs at default, 0.25, 0.5, 0.75, 1 and, at 0.5, `connected` and `spaced`: neighbor pairs of the input kept, contacts the input does not have, regions touching no true neighbor, enclosed unused tiles, split land masses.

![compactness](fig_compactness.png)

figure: fig_compactness.png — States, Europe and North America at the default (the layout of earlier versions) and compactness 0.5, 0.75 and 1.

![components](fig_components.png)

figure: fig_components.png — Asia, North America and Europe at the default and at compactness 0.5 with `separate`, `connected` and `spaced`.

Measures over the 11 inputs (kept neighbor pairs of the input in total, false contacts in total):

| config | kept / pairs | false contacts |
|---|---|---|
| default | 437 / 536 | 126 |
| 0.25 | 430 / 536 | 127 |
| 0.5 | 429 / 536 | 144 |
| 0.75 | 418 / 536 | 177 |
| 1 | 387 / 536 | 241 |
| 0.5 connected | 430 / 536 | 139 |
| 0.5 spaced | 434 / 536 | 130 |

- The counts of the options audit hold on the branch: compactness costs neighbor pairs and adds contacts the input does not have, step by step. At 1, the counties of Maryland keep 24 of 35 pairs (33 at the default) with 22 false contacts (5).
- No enclosed unused tile over land in any run; one land mass is split at compactness 1 on North America and in `connected` at 0.5, and in Asia at all settings including the default (one of 6).
- `components` changes few tiles: the kept pairs differ by at most 5 between `separate`, `connected` and `spaced`. `spaced` leaves the island regions one tile apart and has the fewest false contacts on North America (6 against 11).
- Run time is the same as the default (0.1 to 2.4 seconds on these inputs).

## Open points for the owner

- `size_normalization="total"` with a skewed size column enlarges the tiles by the ratio of the largest symbol to the one that `"max"` gives: the states with Population give 5.9 times the tile area, and the layout is far larger than the map. This follows D13 (the grid layout does the same); the default stays `"max"`.
- `size_normalization="total"` with an explicit `tile_size`: the given size wins and there is no warning (D13 asked for one). The layout cannot tell whether `"total"` was passed or is the default of another layout; a warning needs a new field on `LayoutData`.
- The default `compactness=None` is 0 on the single path, and 0 given explicitly equals it. A value just above 0 restricts regions to the tiles of their land part and differs a little from 0 (Asia, North America); the step at 0 is small in the measures.
- `get_displacement_vectors()` now follows `source_indices` for all layouts, which changes `MosaicLayout` results with a tile count from an error to a result.

## Checks

`ruff check` and `ruff format --check` clean; the tiles tests and the 27 new tests pass, tests with `symbol`, `displacement` or `tiling` in their name pass (1146); mypy clean on Python 3.10. Docs build (`make docs-test`) passes locally and in CI; all CI checks pass.

Scripts: `same_tiles.py`, `compactness_measure.py`, `figures.py`.

## Update after PR 221

PR 221 (explanations of the tile layout) was merged into `main`; this branch merged `main` (a83bce3). The behavior changes were re-applied in the style of the new docstrings, comments and page: the lattice, one-tile-per-region and allocation sections of the page, the module and class docstrings, and the comments in `_compute` and `_single.py`. Checks repeated after the merge: tiles tests (114), default-options tiles identical on all 49 inputs, mypy on Python 3.10, `make docs-test`, CI.
