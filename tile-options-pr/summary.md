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
after: feat/tiles-options (draft; see the update sections below)
inputs: US states (one tile per region, grouped by region, as tile_count with House seats), Europe, Africa, Asia, South America, North America, counties of Massachusetts and Maryland, districts of Illinois, Michigan and Virginia; hexagon lattice.
---

## Change

Three commits on `main`, in this order.

1. Tile-level sizes. `TileLayout` draws the symbols from `data.sizes` (sizes of the tiles), not from the region sizes. The default `size_normalization` of the layout is `"max"` (largest symbol fills its tile); `tile_size_expansion="shared"` with `tile_count` makes the symbols of a region with k tiles `1 / sqrt(k)` times as large. The tile size rule was changed in the last commit: see "Tile size independent of size_normalization".
2. Symbols in input row order, `group_index` with `tile_count`, `get_displacement_vectors()` and `plot_displacement` by `source_indices` (also fixes `tile_count`, and `MosaicLayout` with a tile count).
3. `compactness` and `components` for one tile per region. `compactness=None` is the default of the input: 0.75 with `tile_count` or `group_by`, 0 with one tile per region. With one tile per region, 0 and `"separate"` restrict nothing (the previous layout); a larger value, or `"connected"` or `"spaced"`, uses the allocation of the tile-count path and limits each region to the usable tiles of its own land part. The warning that both are ignored is removed.

Not changed: neighbor tests (decision 8), `distance_tolerance`, `adjacency_mode`.

## Default options give the same tiles as `main`

`same_tiles.py` saves the tile of every region on `main` and compares it with the branch. 33 single-tile inputs of the tile-quality harness (11 maps: US states, five continents, five single states; 12 district sets; 10 county sets) and 16 grouped and tile-count inputs (districts, divisions, regions, world, four state groups, seats, three population tile counts, four county tile counts): identical on all 49, after each of the three commits. The test inputs use no size column; the sized cases are in the figures below and change by design.

## 1. Sizes

This section shows the state of the first commit, in which the tile followed the largest symbol (replaced later, see "Tile size independent of size_normalization"). Before: any `size_normalization`, and `copied`, give the left panel (the options had no effect). After: right panel. Tile size is `TileMetrics.tile_size`. Tiles drawn are the tiles used.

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

- With `size_normalization="total"` and a skewed size column the largest symbols exceed their tiles (the states with Population: California about 3 times the tile radius) and overlap neighbors. The owner accepted this.
- No warning for `"total"`: the tile no longer depends on `size_normalization`, so there is nothing to warn about.
- The default `compactness=None` is 0 on the single path, and 0 given explicitly equals it. A value just above 0 restricts regions to the tiles of their land part and differs a little from 0 (Asia, North America); the step at 0 is small in the measures.
- `get_displacement_vectors()` now follows `source_indices` for all layouts, which changes `MosaicLayout` results with a tile count from an error to a result.

## Checks

`ruff check` and `ruff format --check` clean; the tiles tests and the 27 new tests pass, tests with `symbol`, `displacement` or `tiling` in their name pass (1146); mypy clean on Python 3.10. Docs build (`make docs-test`) passes locally and in CI; all CI checks pass.

Scripts: `same_tiles.py`, `compactness_measure.py`, `figures.py`.

## Update after PR 221

PR 221 (explanations of the tile layout) was merged into `main`; this branch merged `main` (a83bce3). The behavior changes were re-applied in the style of the new docstrings, comments and page: the lattice, one-tile-per-region and allocation sections of the page, the module and class docstrings, and the comments in `_compute` and `_single.py`. Checks repeated after the merge: tiles tests (114), default-options tiles identical on all 49 inputs, mypy on Python 3.10, `make docs-test`, CI.

## Tile size against compactness (analysis, no code change)

Question: does `tile_size` change the assignment, and does a tile-size factor reproduce a compactness setting? `tilesize_vs_compactness.py` runs six inputs (states, Europe, Illinois districts and Maryland counties with one tile per region; states grouped by region with `group_by`; House seats with `tile_count`) at `tile_size` 0.7 to 2.0 times the default, and at `compactness` 0, 0.25, 0.5, 0.75, 1 with the default tile size. Same seed. The full table is `tilesize_vs_compactness.txt`.

![tile size and compactness series](fig_tilesize_compactness.png)

figure: fig_tilesize_compactness.png — Blue: `tile_size` factor (bottom axis); red: `compactness` (top axis). Rows: displacement from the region centroid in default tile steps, neighbor pairs kept, contacts the input does not have.

Selected numbers (displacement in default tile steps, kept of pairs, false contacts):

| input | tile_size x0.7 | x1.0 | x1.4 | x2.0 | compactness 0 | 0.5 | 0.75 | 1 |
|---|---|---|---|---|---|---|---|---|
| states | 0.55, 85/107, 11 | 0.64, 91, 18 | 1.26, 93, 22 | 2.51, 91, 28 | 0.64, 91, 18 | 0.72, 88, 28 | 0.80, 87, 28 | 1.46, 80, 35 |
| Europe | 0.50, 52/71, 9 | 0.62, 55, 16 | 1.30, 57, 17 | 2.58, 57, 18 | 0.62, 55, 16 | 0.62, 55, 16 | 0.56, 52, 24 | 1.06, 49, 34 |
| Illinois | 0.68, 28/36, 5 | 0.99, 29, 5 | 1.38, 30, 6 | 2.11, 29, 8 | 0.99, 29, 5 | 0.99, 29, 5 | 1.13, 28, 10 | 1.74, 29, 9 |
| Maryland | 0.52, 26/35, 2 | 0.49, 33, 5 | 0.68, 32, 14 | 1.79, 33, 14 | 0.49, 33, 5 | 0.49, 33, 5 | 0.48, 33, 7 | 1.16, 24, 22 |
| regions (group_by) | 1.28, 81/107, 36 | 1.10, 80, 38 | 1.58, 83, 37 | 2.82, 75, 46 | 0.96, 78, 40 | 0.97, 81, 37 | 1.10, 80, 38 | 1.48, 63, 52 |
| seats (tile_count) | 2.94, 72/107, 22 | 2.65, 87, 23 | 4.00, 92, 31 | 7.67, 87, 40 | 2.16, 85, 23 | 2.21, 85, 25 | 2.65, 87, 23 | 4.77, 89, 32 |

Findings:

- `tile_size` changes the assignment completely. At factor 0.85 already 13 to 41 of 18 to 49 regions move by more than half a default tile step; at 1.4, 14 to 48. It changes the lattice (another set of positions and another window) and the scale of the position cost, which is counted in tile steps, so a larger tile makes the same map distance cheaper against the contact terms. Part of the movement is the new lattice, not the cost scale; the two are not separated here.
- A larger tile does not give a more compact layout. The displacement in default tile steps grows with the factor on every input (states 0.64 to 2.51 at 2.0), because the needed tiles cover a larger area than the land and the layout spreads past the outline. In its own tile steps the displacement is lowest near factor 1 for states and Europe. Between factors 1.2 and 1.4 more neighbor pairs are kept (states 91 to 93, Europe 55 to 57, Illinois 29 to 30) and contacts that the input does not have increase (states 18 to 22, Maryland 5 to 14); factor 0.7 keeps fewer pairs (85, 52, 28, 26) and has fewer false contacts.
- Compactness on the one-tile-per-region path: on `main` it had no effect (the option was ignored with a warning). On this branch it applies when above 0. On Europe, Illinois and Maryland values up to 0.5 give the same tiles as the default (the allowed set does not bind), and 0.75 changes 19 of 38, 10 of 18 and 1 of 24 regions. On the states every value above 0 changes 28 to 47 of 49 regions. With `group_by` and `tile_count` the default is 0.75, so 0.75 equals the default and lower values change 22 to 46 regions.
- No tile-size factor reproduces a compactness setting. The best factor places at most 21 of 49 regions (states, compactness 0.25 to 0.75) within half a default tile step of the compactness run, and 3 of 49, 8 of 38, 1 of 18 and 6 of 24 at compactness 1 (factors 1.4, 0.7, 1.7, 0.85). Compactness lowers the kept pairs and raises the false contacts step by step (states 91, 90, 88, 87, 80 and 18, 24, 28, 28, 35) while the layout stays on the land; tile size at 1.2 or more keeps the pairs and spreads the layout over a larger area.

Recommendation: the data do not call for a tile-size factor as a substitute for compactness, and do not call for a change of compactness. They are separate controls: `tile_size` sets the size of the drawn tiles, and changing it gives another layout rather than a tighter or looser version of the same one. The docstring of `tile_size` could say that the assignment changes with it. Compactness has a flat range on the single path (no change up to 0.5 on three of the four inputs), so its useful range there is 0.5 to 1; this does not need a code change.

### Shape (correction of the comparison above)

The comparison above measured tiles, displacement and contacts, not the shape of the layout. `shapes_vs_tilesize.py` (`shapes_vs_tilesize.txt`) adds, for the same runs: Polsby-Popper (4 pi area / length squared, the length includes hole boundaries) and convex hull solidity of the union of the used tiles, holes and detached pieces, and for `group_by` and `tile_count` the same per group (groups of at least 3 tiles; mean and worst).

![shape against tile size and compactness](fig_shape.png)

figure: fig_shape.png — Blue: `tile_size` factor (bottom axis); red: `compactness` (top axis). Rows: Polsby-Popper and solidity of the whole layout, detached pieces plus holes, mean Polsby-Popper per group. The dotted line is the union of the input geometries.

Whole layout (Polsby-Popper / solidity):

| input | x0.7 | x1.0 | x1.4 | x2.0 | compactness 0 | 0.5 | 0.75 | 1 |
|---|---|---|---|---|---|---|---|---|
| states | 0.15 / 0.57 | 0.28 / 0.67 | 0.39 / 0.80 | 0.51 / 0.85 | 0.28 / 0.67 | 0.42 / 0.81 | 0.39 / 0.81 | 0.39 / 0.79 |
| Europe | 0.11 / 0.36 | 0.17 / 0.53 | 0.19 / 0.64 | 0.20 / 0.67 | 0.17 / 0.53 | 0.17 / 0.53 | 0.22 / 0.59 | 0.32 / 0.61 |
| Illinois | 0.33 / 0.73 | 0.37 / 0.81 | 0.45 / 0.80 | 0.51 / 0.81 | 0.37 / 0.81 | 0.37 / 0.81 | 0.57 / 0.89 | 0.57 / 0.89 |
| Maryland | 0.10 / 0.44 | 0.17 / 0.62 | 0.29 / 0.65 | 0.31 / 0.75 | 0.17 / 0.62 | 0.17 / 0.62 | 0.19 / 0.64 | 0.29 / 0.65 |
| regions (group_by) | 0.44 / 0.85 | 0.48 / 0.88 | 0.55 / 0.89 | 0.59 / 0.90 | 0.48 / 0.86 | 0.48 / 0.85 | 0.48 / 0.88 | 0.39 / 0.79 |
| seats (tile_count) | 0.14 / 0.57 | 0.25 / 0.74 | 0.42 / 0.85 | 0.53 / 0.92 | 0.26 / 0.75 | 0.30 / 0.76 | 0.25 / 0.74 | 0.35 / 0.78 |

Per group (mean / worst Polsby-Popper, then worst solidity): states by region, x1.0 0.57 / 0.53 and 0.84, x2.0 0.57 / 0.53 and 0.86, compactness 1 0.51 / 0.32 and 0.66. House seats, x1.0 0.47 / 0.27 and 0.59, x1.7 0.43 / 0.20 and 0.49, compactness 1 0.44 / 0.19 and 0.40.

Findings:

- A larger tile makes the whole layout rounder and more solid, in the direction of compactness: Polsby-Popper and solidity rise with the factor on all six inputs (states 0.28 to 0.51 and 0.67 to 0.85 from 1.0 to 2.0). The observation holds for shape. The tile count is fixed, so the number of tiles does not change; the tile area grows with the square of the factor, and so does the area the layout covers. The positions stay those of the input, so in tile steps they move closer together, and the layout gathers into a blob around the middle of the map. This is an explanation from the numbers, not a separate test.
- Compactness changes shape less than tile size does when the tile count is fixed, and not at all up to 0.5 on Europe, Illinois and Maryland (the allowed set does not bind). On Illinois (0.57 / 0.89) and Europe (0.32 at compactness 1) it reaches values that no factor up to 2.0 reaches (Illinois 0.51 / 0.81, Europe 0.20 / 0.67). On the states and Maryland some factors match: states compactness 0.25 to 1 is within 0.03 of factor 1.2 to 1.4; Maryland compactness 1 equals factor 1.4 in both measures.
- On groups the two act in different directions. With `group_by`, tile size leaves the shape of the groups about as it is (mean 0.54 to 0.57, worst 0.48 to 0.53), while compactness 1 worsens it (worst 0.32, solidity 0.66) and breaks contiguity. With `tile_count`, both lower the worst group (tile size 1.7: 0.20, compactness 1: 0.19), tile size by less.
- No hole appears with tile size above 1 except Maryland at 1.7 and 2.0 (one); factor 0.7 gives one on the states. Detached pieces: the same as at factor 1.0 for all factors from 0.85 up (Europe 4, seats 1), more at 0.7 (seats 4).
- The closest factor by whole-layout shape to each compactness run is within 0.03 (Polsby-Popper and solidity) for states, Maryland at 0.75 and 1, regions at 0 to 0.75 and seats at 0, 0.75 and 1; it is 0.05 off for seats at 0.25 and 0.5, 0.07 off for Illinois at 0.75 and 1, 0.12 for Europe at 1 and 0.06 for regions at 1.

Conclusion: part of the earlier recommendation changes. Tile size does move the shape of the whole map toward rounder, so a tile factor between 1.2 and 1.4 gives states and Maryland the whole-layout shape of a compactness value of 0.25 to 1. It is still no substitute for compactness: it also enlarges the drawn tiles and the area covered by a factor of 1.4 squared or more, multiplies the displacement in map units (states 0.64 to 1.26 default steps at 1.4), moves 14 to 48 regions to other places, and does not act on the groups, where compactness is the control (and where compactness 1 is the cost). Compactness reaches rounder shapes than any factor on Illinois and Europe. No change to compactness is needed; no tile-size factor is needed as an option. A note in the `tile_size` docstring that a larger size makes a rounder, more spread-out layout would state this.

## Tile size independent of size_normalization, and tile_scale

Decisions of the owner: the tile size does not depend on `size_normalization`, and the option `tile_size` is replaced by `tile_scale`. Last two commits of the PR.

- The default tile has the area `sum of the geometry areas / n` (coverage) for `"max"` and `"total"`, and for one tile per region, `tile_count` (copied and shared) and `group_by`. This is the tile of the previous default, so every default layout is unchanged.
- `tile_scale` (float, default 1.0, finite and above 0) is an area factor on that tile: tile area = `tile_scale` times the coverage area. 1.5 gives a tile with 50 percent more area. The tiling still takes a length: `tile_size = sqrt(tile_area / unit_area)` is computed inside, and `TileMetrics.tile_size` reports it as a length (documented in its docstring). `tile_size` is no longer an option; TileLayout is in the unreleased section of the CHANGELOG, so there is nothing to deprecate.
- A symbol is drawn at `data.sizes` (radii in input units, from the pipeline) divided by the radius of the coverage tile, times `1 / (1 + spacing)`. `data.sizes` already carries the normalization: `"max"` gives the largest symbol the area of a tile, `"total"` makes the symbol areas sum to the geometry area. No new `LayoutData` field was needed. The tile gets larger with `tile_scale`, and the symbol with it, so a symbol keeps its size relative to its tile (the drawn symbol area grows by `tile_scale`); `spacing` still acts relative to the tile.
- The lattice guard (`_MAX_LATTICE`, 200,000 tiles) applies for `tile_scale` below 1 and its message names `tile_scale`.
- No warning for `"total"`, and the grid layout is unchanged (`_build_transforms` has a new optional `reference_size`; mosaic and grid do not pass it).

Layouts that change: only `size_normalization="total"` with a size column. The tiles go back to the coverage size (before the first of these commits they were 2.4 times larger in size for the states with Population) and the largest symbols are larger than their tiles. Nothing else changes: default options (`"max"`, `tile_scale=1`) give identical tiles on all 49 inputs after both commits, and symbol scales whose maximum is 1/(1+spacing) to nine digits on the states, Europe, Washington counties, Illinois districts, seats and regions, with and without a size column. Equal sizes give the same drawing for `"max"` and `"total"`.

![tile size rule before and after](fig_sizerule.png)

figure: fig_sizerule.png — Left before (tile = largest symbol; for the rows with a scale, `tile_size` of sqrt(1.5) times the default, the same area), right after (tile = coverage; `tile_scale` 1.5). Row 1: states, size = Population, `"total"`: the tiles shrink to the coverage size and the large symbols exceed them. Row 2: `"max"` with `tile_scale` 1.5: unchanged. Row 3: `"total"` with `tile_scale` 1.5: the symbols grow with the tile and exceed it.

Tests: tile size equal for `"max"` and `"total"` on one tile per region, `group_by` and `tile_count`; the largest symbol fills its tile with `"max"`; the symbol areas sum to the geometry area with `"total"`; `tile_scale` 2.25 multiplies the tile area by 2.25 and the drawn symbol size by 1.5, for both normalizations and all three paths; `spacing=0` with `tile_scale`; `tile_count` with `copied` and `shared` and both normalizations; `tile_scale` 1 equals the default; validation of 0, negative, NaN and infinite values; a very small `tile_scale` raises.

The series on this page that are labeled with `tile_size` factors (x0.7 to x2.0 of the tile length) were run with `tile_size` before it was replaced; the scripts now run them as `tile_scale` of the factor squared, which gives the same tiles (a length factor f is an area factor f squared). In `tile_scale` terms x0.7 is 0.49, x1.4 is 1.96 and x2.0 is 4.

Checks: ruff clean, mypy clean on Python 3.10, tiles tests pass, default-options tiles identical on 49 inputs, `make docs-test` and CI: see the PR.
