---
title: "Removing the grid and mosaic layouts"
description: What has to be done to remove the grid and mosaic symbol layouts so that the tiles layout replaces both in carto-flow 3.0.0, with inventory, capability gaps, migration behavior, a PR split and the open decisions.
kind: proposal
topic: symbol
project: carto-flow
date: 2026-12-07 23:00
status: led-to
related: tile-parity, tile-grouped, remove-grid-mosaic-pr
closed: 2026-12-09 02:20
---

## Basis

- Code read and run: branch `feat/tiles-size` (bc3f5f9), the top of the draft stack carto-flow#210, #215, #216, #217. All four are mergeable with passing checks. `main` has no tiles layout. Line numbers refer to bc3f5f9; paths without a prefix are under `src/carto_flow/symbol_cartogram/`.
- "Verified" means read in the code or run. Runs used the 49 states (one tile each, and 1 to 2 or about 150 tiles) and the small fixtures of the tests. "Inferred" is marked as such.
- The symbol order, displacement vector and `tile_count` grouping results below were run a second time by a separate check, with the same numbers.
- Not run: the full test suite, `make docs-test`, mypy, large inputs. Run times of large inputs are quoted from tile-parity and carto-flow#215.

## Main findings

1. Removal is mostly deletion. Source: `layouts/grid/` (1245 lines) and `layouts/mosaic/` (1806 lines). `tiles` depends on mosaic in two places: `layouts/tiles/__init__.py:298` imports `_build_geodataframes` and `_build_transforms`, and `TileLayoutResult` subclasses `MosaicLayoutResult` (`layouts/layout_result.py:651`).
2. Three differences from grid that tile-parity does not list, verified by running: the symbol row order, the missing `group_index` with `tile_count`, and `tile_size_expansion="shared"` having no effect. Mosaic shares all three.
3. The row order makes `SymbolCartogram.get_displacement_vectors()` silently wrong for `tiles` and `mosaic` results; `plot_displacement` uses it.
4. No dependency in `pyproject.toml` is needed only by grid or mosaic.
5. Saved grid and mosaic results can keep loading with a few lines in `from_serialized`; no grid or mosaic class has to survive.

## Verified defects and differences to fix before removal

States, one tile each, `size="Population"`:

| | grid | mosaic | tiles |
|---|---|---|---|
| `result.symbols` row i is input row i | yes | no | no |
| `to_geodataframe()` in input row order | yes | no | no |
| `facecolor=<array in input order>` colors the right regions | yes | no (inferred, same ordering) | no |
| `facecolor="column"` colors the right regions | yes | yes (inferred) | yes |
| `get_displacement_vectors()` mean length / `_displacement` column mean (km) | 313 / 313 | 1786 / 428 | 1689 / 276 |
| `Styling.set_symbol(indices=[0])` changes region 0 | yes | yes | yes |
| `plot_adjacency` edges join true neighbors | 109 of 109 | not run | 109 of 109 |

- Cause of the order: `_build_transforms` emits symbols in tile index order (`layouts/mosaic/__init__.py:1061-1092`, `layouts/tiles/__init__.py:513,524`). Grid emits them in input order (`layouts/grid/__init__.py:342-354`).
- Cause of the displacement error: `result.py:783-799` subtracts region-level `layout_result.positions` from symbol-level coordinates without indexing by `original_index`. `visualization.py:194` uses the same region-level origins for the arrows. With `tile_count`, `get_displacement_vectors` and `plot_displacement` raise `ValueError` (broadcast shapes) for grid and tiles alike.
- A copy of `tests/test_tiling_cartogram.py` and other grid-using test files with `TileLayout` substituted for `GridBasedLayout` gave 195 passed, 8 failed. Five failures are removed options (`symbol_orientation`, `topology_weight`, `origin_weight`, `fill_holes` twice), two are the `"max"` default of grid, and one (`test_mixed_symbol_list_per_symbol_sizing`) is the row order.

With `tile_count`:

| | grid | mosaic | tiles | packing |
|---|---|---|---|---|
| `group_index` column on the symbols | yes | no | no | yes |
| `to_geodataframe(level="group")` | works | `ValueError` | `ValueError` | works |
| `tile_size_expansion="shared"` changes symbol scales | yes | no | no | not run |

- Cause of `group_index`: `layouts/tiles/__init__.py:575` and `layouts/mosaic/__init__.py:943` set `group_ids` only from `group_ids_G` (`group_by`); grid passes `data.group_ids` (`layouts/grid/__init__.py:388`). `docs/reference/symbol_cartogram/index.md` ("Tiled and Grouped Layouts") shows `tile_count` with `set_group_symbol(group_indices=...)`.
- Cause of `shared`: tiles and mosaic size symbols from `data.sizes_G` (`layouts/data_prep.py:477`), which ignores the expansion applied to `data.sizes` (`:432-436`).

## 1. Inventory of what goes

### Source

| item | location | note |
|---|---|---|
| grid package | `layouts/grid/__init__.py` (389), `_placement.py` (856) | delete |
| mosaic package | `layouts/mosaic/__init__.py` (1092), `_assignment.py` (512), `_calibration.py` (202) | delete after moving two functions |
| registry keys | `layouts/__init__.py:67-68` (`"grid"`, `"mosaic"`) | neither has an alias; `"topology"` (`:71`) is a packing alias |
| layouts exports | `layouts/__init__.py:14,16,35-44` | `GridBasedLayout`, `GridBasedLayoutOptions`, `GridMetrics`, `MosaicLayout`, `MosaicLayoutOptions`, `MosaicMetrics`, `HungarianOptions` |
| package exports | `__init__.py:128-137,225-238`; module docstring `:6,19,34-35` | same seven names |
| enums used only by grid options | `options.py` `SymbolShape`, `SymbolOrientation`; exported at `__init__.py:154-155,253,255`; `SymbolShape` also at `src/carto_flow/__init__.py:127,154` | grid stores both and never reads them; no other user in `src` |
| result classes | `layouts/layout_result.py:417-605` (`TiledLayoutResult`), `:616-621` (`GridLayoutResult`), `:623-648` (`MosaicLayoutResult`) | see section 2; none is exported from the package root |
| serialization | `layout_result.py:393-398` | `layout_type` `"grid"`/`"mosaic"` select the result class. Layout results have no `from_dict`; `from_dict` exists only on tilings |
| plot code | `plot_tiling` arguments `show_pool`, `core_edgecolor`, `ring_edgecolor`, `pool_linewidth` and ring buckets (`layout_result.py:439-585`); `TilingPlotResult.core_tiles`, `ring_tiles` (`plot_results.py:163-192`) | for tiles, core and pool are the same set, so ring tiles are always empty |
| plot messages | `result.py:152-161`, `visualization.py:749-800` ("grid or mosaic", "grid-placement") | reword |
| preset | `presets.py:45,374-409` (`tile_map_cartogram` builds `GridBasedLayout`); docstring `:32-35` | switch to `TileLayout` |
| `Layout.default_size_normalization` | `layouts/base.py:178-186`, `api.py:339` | only grid overrides it (`grid/__init__.py:170`) |
| `LayoutData.components`, `component_labels` | `layouts/data_prep.py:94-95,478` | only mosaic reads them (`mosaic/__init__.py:577-581`) |
| docstrings | `api.py:76-77,97,151-155,258-259,278,318`; `data_prep.py:72,270,472`; `layout_result.py:37,169-170,419,470` | reword |

### Tests

| file | tests | action |
|---|---|---|
| `tests/test_symbol_cartogram_mosaic.py` (1517 lines) | 79 | port shared behavior: `TestZeroTileCount`, `TestGroupIdLevels`, `TestGroupBy`, `TestIslands`, `TestPreScale`, `TestCollapsedComponentAcrossLayouts`, `TestAdjacencyPreservation`, `TestPlotting`, `TestSerialization`, `TestSymbolsFillTilesWithoutOverlap`, exact counts. Delete: ring swap-back, chain swap repair, calibration, mosaic metrics, inner sea, morph ladder, `min_one_tile_per_region` |
| `tests/test_tiling_cartogram.py` (591) | 40 | switch tiling and symbol tests to `TileLayout`; delete `TestHungarianWeights`, `TestSymbolOrientation::test_with_tile_orientation`, `TestSparsePlacementHelpers`, `TestFillInternalHoles` |
| `tests/test_tiling_lattice_options.py` (347) | 37 | parametrize `TestOptions` (`:235`) and `TestLayouts` on `TileLayoutOptions` (not covered there today); delete calibration tests |
| `tests/test_tiling_layouts_golden.py` (108), `tests/data/layouts.json` | 1 parametrized | delete, or regenerate for tiles |
| `tests/test_grid_placement_cost.py` (125) | 1 | delete |
| `tests/test_symbol_cartogram_baseline.py` | `:350-460`, `:500-575` | drop grid default and mosaic normalization tests; update `EXPECTED_LAYOUT_TYPES` and the result class mapping |
| `tests/test_symbol_cartogram_group_by_support.py` | `:53,66,85,205` | update lists and the error message test |
| `tests/test_symbol_cartogram_zero_size.py` | `:21-28,157-164` | replace by tiles (the substituted copy passed) |
| `test_integration.py:88-94`, `test_symbol_cartogram_coverage.py:84-104`, `test_symbol_plot_vocabulary.py:16,54`, `test_symbol_style.py:16,56` | | switch to `TileLayout` |
| `tests/test_tilings_golden.py:278-300`, `tests/data/saved_cartogram.json` (`layout_type` grid) | | keep: legacy load test for grid |

`"mosaic"` in `tests/test_flow_validity.py:121` is an invalid value of a flow option and is unaffected.

### Docs, scripts, other

| item | action |
|---|---|
| `docs/explanations/symbol-cartogram-grid-layout.md` (167), `symbol-cartogram-mosaic-layout.md` (502) | delete; `mkdocs.yml:141,144` |
| `docs/how-to/choose-grid-or-mosaic-layout.ipynb` (473 lines) | delete; `mkdocs.yml:37`, `docs/how-to/index.md:42-45` |
| `docs/how-to/tile-count-maps.ipynb` | rewrite for tiles (cells 0, 4-5, 10-13, 15-16, 20-21, links) |
| `docs/how-to/premorph-before-layouts.ipynb` | cells 13 and 17 describe `MosaicLayout(morph=True)` and grid |
| `docs/tutorials/basic-symbol-cartogram.ipynb` | cells 0, 14, 22-23 |
| `docs/examples/plot_symbol_cartogram.py:25`, `docs/examples/symbol_cartogram/plot_symbol_styling.py:21`, `plot_symbol_plot_tiling.py:23` | switch to `TileLayout` |
| `docs/examples/symbol_cartogram/plot_symbol_mosaic_layout.py`, `plot_symbol_mosaic_groups.py` | rewrite as tiles examples, rename |
| `docs/explanations/symbol-cartogram-pipeline.md:72-74,114,137,164-170` | rewrite; the layout table shown at `:160-167` has no `tiles` row |
| `docs/explanations/symbol-cartogram-tile-layout.md:28,205-215` | remove comparisons with grid and mosaic |
| `docs/explanations/tiling-system.md:5,46,154-156` | rewrite |
| `docs/explanations/index.md:32-48` | remove two entries; the tile entry still says "contact descent", which carto-flow#215 removed |
| `docs/reference/symbol_cartogram/index.md:31,153-169` | update; other reference pages are generated from modules |
| `README.md:21,35,73`; `scripts/make_readme_figure.py:44`; `cartogram-example.png` | switch and regenerate |
| `CHANGELOG.md`, Unreleased | add the breaking change; lines 24, 33, 48, 81-84, 101-104, 295, 567-574 describe unreleased grid and mosaic changes: remove or reword. 331 and the 2.0.0 section stay |
| `docs/migrating-to-2.0.md` | historical, keep; no links to the deleted pages found |
| `mkdocs.yml:157` | add "Migrating to 3.0" |
| `benchmarks/` (incl. `comparison/`), `docs/performance/` | no reference to grid or mosaic layouts found |
| `pyproject.toml` | no change |

Old superseded code: `src/carto_flow/mosaic_cartogram/` exists only as an untracked, not ignored directory in the main checkout. Not deleted. Inferred: a wheel built locally from that checkout could include it.

## 2. Shared code

### Must move or stay

| code | users | action |
|---|---|---|
| `_build_geodataframes`, `_build_transforms` (`layouts/mosaic/__init__.py:987-1092`) | mosaic, tiles | move to `layouts/tiles/_output.py` |
| `TiledLayoutResult` and its `plot_tiling` | tile results; `result.py:158-162,632-640,754-758` (plot, save, load) | keep; fold the fields of `MosaicLayoutResult` into `TileLayoutResult(TiledLayoutResult)` |
| `_assigned_color` (`layout_result.py:608`) | `plot_tiling` | keep |
| `Layout`, `_orient_tiling`, `_validate_lattice_options`, `_apply_kwargs_to_options` (`layouts/base.py`) | tiles and others | keep |
| `LayoutData.counts_G`, `sizes_G`, `group_ids_G`, `user_adjacency`; `components_from_adjacency` (also for `pre_scale`, `data_prep.py:392`) | tiles, data preparation | keep |
| `geo_utils.find_adjacent_pairs` | symbol adjacency, prescale, contiguity, voronoi | keep |
| `geo_utils.find_bordering_pairs` | tiles | keep |
| `geo_utils.contiguity.repair_contiguity` and the other `repair_*` | voronoi (`voronoi_cartogram/contiguity.py`, `result.py`); mosaic | keep |
| `tiling.py`: `Tiling`, `TilingResult`, `symbol_size_for_tile_size` | tiles | keep |

No flow or proportional cartogram code imports anything from the grid or mosaic packages.

### Becomes dead

| code | note |
|---|---|
| `layouts/mosaic/_calibration.py`, `_assignment.py`, `_chain_swap_repair`, `_relocate_ring_tiles`, `_count_split_units`, `_enclosed_unassigned` | delete; tiles has `split_groups` and `enclosed_tiles` |
| `layouts/grid/_placement.py` | delete |
| `repair_contiguity(adjacency=, max_candidate_paths=)` | only mosaic passes them. Public parameters: keep |
| `geo_utils.repair_group_assignment` | no caller in `src` today, independent of this removal |
| `Tiling.tile_size_for_symbol_size`, `TilingResult.vertex_adjacency` | grid is the only layout using them. Public tiling API: keep |
| `LayoutData.components`, `component_labels` | recommended: remove |
| `default_size_normalization` | keep: `tiles` and grid-style use `"max"` (D13) |

## 3. Capability gaps

"Port" means before removal.

### Grid options (`layouts/grid/__init__.py:32-139`)

| option (default) | tiles | loss | recommendation |
|---|---|---|---|
| `tiling`, `spacing`, `rotation`, `offset` | same names | none | - |
| `origin_weight`, `neighbor_weight`, `topology_weight` (0.5) | none; fixed weights | control of position against contact and direction | drop |
| `compactness` (0.1, a cost weight) | none for one tile per region. `TileLayout.compactness` is a different quantity, applies only with `tile_count`/`group_by`, warns otherwise (`tiles/__init__.py:431-437`) | small | drop; the guide must say not to copy the value |
| `fill_holes`, `min_hole_fraction`, `fix_islands` | part of the objective, no switch | small | drop |
| `verbose` | none | none | drop |
| `grid_size`, `symbol_shape`, `symbol_orientation` | none | none: stored, never read | drop |
| `size_normalization` default `"max"`; `"total"` enlarges lattice and symbols | ignored (verified: same area and tile size for both) | `"max"`: the largest symbol fills its tile, as in grid. `"total"`: symbol areas sum to the total geometry area and the lattice grows with them (grid: 1.7 times the area on a test map) | port: `tiles` honors the option through the symbol sizes, default `"max"`; the tile does not depend on it: tile area = total area / n times `tile_scale`, for `"max"` and `"total"`, and symbols keep their size relative to the tile. With `tile_count` and `group_by` the same rule applies to the tile-level sizes `prepare_layout_data` already computes (decision D13, tile rule of the master plan decision 9) |

### Mosaic options (`layouts/mosaic/__init__.py:323-505`)

| option (default) | tiles | loss | recommendation |
|---|---|---|---|
| `tiling`, `spacing`, `rotation`, `offset` | same | none | - |
| `tile_size` | `tile_scale` (carto-flow#222, replaces the `tile_size` of carto-flow#217): an area factor on the tile that covers the input; lattice limited to 200,000 tiles for `tile_scale` below 1 | none expected; the default size differs (mosaic calibrates, tiles takes the mean tile area) | - |
| `morph` (True) | `pre_morph` (False) | default changes | keep False; document |
| `morph_options` | same name; default shows no progress, and a failed morph falls back with a warning (`:578-600`) where mosaic raises | none | - |
| `extra_tile_rings` (1), `min_overlap_frac` (0.1) | `compactness` (0.75), not one to one | none that matters | drop |
| `min_one_tile_per_region` (False) | not needed: every region with a nonzero count is placed | the option to leave tiny land parts out | drop |
| `hungarian_options`: `distance_weight`, `outside_penalty`, `interior_bonus`, `max_connectivity_iters`, `penalize_disconnected`, `neighbor_weight`, `neighbor_bfs`, `swap_repair_passes`, `ring_swapback_max_hops` | none | tuning | drop |

### Pipeline arguments

| argument | grid | mosaic | tiles | recommendation |
|---|---|---|---|---|
| `adjacency=`, one tile per region | used | ignored (verified) | used (carto-flow#216) | - |
| `adjacency=` with `tile_count` | used (verified) | ignored (verified) | ignored with a warning (`tiles/__init__.py:326-335`) | defer; the warning covers it |
| `adjacency_mode` | shapes the matrix grid uses | not used for assignment (inferred) | ignored without a warning when no matrix is supplied | document |
| `distance_tolerance` | changes the matrix grid uses | changes the geographic components (`data_prep.py:478`) | no effect: land parts come from the geometry union (`tiles/_allocation.py:63-104`); read, not run | users with gaps between polygons lose a way to join them; document, or defer a land part tolerance |
| `tile_size_expansion="shared"` | honored | no effect | no effect | port (small) |
| null `size` values | aligned (verified, one null row) | not run | aligned (verified) | - |
| `pre_scale` | applies | applies | applies through `prepare_layout_data` (inferred) | port the tests |
| edited `LayoutData.positions` | used | geometry used | geometry used (`tiles/__init__.py:317,384`) | drop; document |
| `show_progress` | not used | prints | not used | print phase messages in tiles (PR 1): runs take tens of seconds on large inputs |
| `group_by` | refused | supported | supported | - |

### Result attributes

| attribute | grid | mosaic | tiles | recommendation |
|---|---|---|---|---|
| `tiling_result`, `assignments` | yes | yes | yes | - |
| symbol order | input order | tile order | tile order | port: order by region, then tile |
| `source_indices` with one tile per region | None | set | set | keep; document |
| `group_ids` with `tile_count` | set | None | None | port |
| `tiles_gdf`, `regions_gdf`, `counts` | no | yes | yes | not restored by load; defer |
| `core_tile_indices`, `pool_tile_indices` | no | yes | both hold the allowed tiles | merge into one |
| `base_size` | mean native symbol size | tile symbol size | tile symbol size | symbol areas are equal at default settings (verified for the preset) |

### Metrics

| old metric | tiles | note |
|---|---|---|
| `GridMetrics.tiling`, `tile_size`, `n_tiles` | same names | for a tiling instance, `tiling` is the class name; grid gave `str()` of the instance |
| `MosaicMetrics.tiling`, `tile_size`, `regions_correct`, `regions_total`, `n_split_groups` | same names | without `group_by`, `n_split_groups` counts split regions |
| `n_components` | `n_parts` | from geometry, not from adjacency |
| `n_noncontiguous_regions` | `n_split_groups` without `group_by` | inferred: pieces made for remote parts of a region are counted separately (`tiles/__init__.py:386-405`), so such a region is not reported as split. Drop; document |
| `repair_passes` | none (`iterations` is always 1) | drop |
| `n_unassigned_core_tiles` | none; `n_pockets` is related | drop |
| `n_enclosed_unassigned_tiles` | `n_holes`, `n_land_holes` | - |
| `AlgorithmMetrics.converged` (grid: always True) | all counts exact and nothing split | document |

### Plot methods

`plot`, `plot_tiling`, `plot_adjacency`, `plot_displacement` and `plot_comparison` are shared; neither layout adds a method. `show_pool` loses its two classes (core, ring). Decided 2026-12-07 (D6): `show_allowed` with one edge color marks the allowed tiles; `core_edgecolor`, `ring_edgecolor` and `pool_linewidth` go.

### Quality and run time (not remeasured)

- tile-parity: with one tile per region, tiles keeps more neighbor pairs than grid and mosaic and splits fewer groups than grid. tile-grouped: tiles is better than mosaic on some `tile_count`/`group_by` inputs; on the US seats and district cases the comparison of shapes is a judgment from figures.
- Run time is the remaining loss against both: 900 regions take 12 s (carto-flow#215) against 4 s grid and 6 s mosaic (tile-parity). 3100 counties did not finish within 300 s in tile-parity; the later speedup was not measured at that size. With `tile_count`/`group_by`, memory grows with the square of the usable tiles.

### Shared by all three, not a blocker

A `tile_count` column of only zeros raises `ZeroDivisionError` in grid, mosaic and tiles (verified), so the message "TileLayout needs at least one tile to place" (`tiles/__init__.py:322`) is not reached by that input. tile-parity reports that point and empty geometries fail without naming the cause.

## 4. Removal strategy

### Remove outright or deprecate first

Recommendation: remove in 3.0.0 without a deprecation release. 3.0.0 already changes the lattice and therefore every grid and mosaic result, and removes the deprecated names (carto-flow#200). A 2.x deprecation release would need a separate branch carrying a young `tiles` layout. An alias from the old keys to `tiles` would return different maps under the old name.

Alternative: ship both in 3.0.0 with `DeprecationWarning` and remove in 4.0.0. This keeps about 3000 lines of source and issues 191 and 198 alive for a major cycle.

### What a user gets

| action | behavior |
|---|---|
| `layout="grid"` or `"mosaic"` | `ValueError`: "The 'grid' layout was removed in carto-flow 3.0.0; use 'tiles'. See the 3.0 migration guide." A table of removed keys in `get_layout` (`layouts/base.py`). No alias |
| `from carto_flow.symbol_cartogram import GridBasedLayout` (any of the seven classes, and the two enums) | `ImportError` with the same kind of message, from a module `__getattr__` in `symbol_cartogram` and `symbol_cartogram.layouts` (both already define one for the packing aliases). Verified with a toy module: an `AttributeError` message is replaced by the generic "cannot import name"; an `ImportError` message survives. Side effect: `hasattr` raises for these names |
| import of `...layouts.grid` or `.mosaic` | plain `ModuleNotFoundError`; no stubs |
| `carto_flow.SymbolShape` | same message from `carto_flow/__init__.py` if removed |
| load a saved grid or mosaic result (`SymbolCartogram.load`, `LayoutResult.from_serialized`) | loads as `TileLayoutResult` with `layout_type` kept as `"grid"`/`"mosaic"`; plot, restyle and `plot_tiling` work. Metrics and `tiles_gdf` are not restored, as today. Nothing is recomputed |

Add a mosaic file saved with the current code to `tests/data/` before mosaic is deleted; only a grid fixture exists.

### Migration mapping (for the guide)

| 2.x | 3.0 |
|---|---|
| `layout="grid"`, `GridBasedLayout(...)` | `layout="tiles"`, `TileLayout(...)` |
| `layout="mosaic"`, `MosaicLayout(...)` | `layout="tiles"`; `TileLayout(pre_morph=True)` to keep a pre-morph |
| `GridBasedLayoutOptions`, `MosaicLayoutOptions` | `TileLayoutOptions` |
| `GridMetrics`, `MosaicMetrics` | `TileMetrics` (metrics table) |
| `tiling`, `spacing`, `rotation`, `offset`, `morph_options` | same names |
| `tile_size` | `tile_scale`, a factor on the tile area (default 1) |
| `morph=True` / `False` | `pre_morph=True` / `False` (default False) |
| `extra_tile_rings`, `min_overlap_frac` | remove; `compactness` controls spare tiles with `tile_count`/`group_by` |
| `min_one_tile_per_region`, `hungarian_options`, `HungarianOptions` | remove |
| grid `origin_weight`, `neighbor_weight`, `topology_weight`, `compactness`, `fill_holes`, `min_hole_fraction`, `fix_islands`, `verbose`, `grid_size`, `symbol_shape`, `symbol_orientation` | remove |
| `size_normalization="total"` with grid | same effect in `tiles` once ported (D13) |
| `SymbolOrientation`, `SymbolShape` | remove; symbols follow the tile orientation as before |
| `show_pool`, `core_edgecolor`, `ring_edgecolor`, `pool_linewidth` | `show_allowed` (one edge color for the allowed tiles) replaces them (D6) |
| code that indexes `result.symbols` by input row | unchanged for grid users if the order is ported; otherwise use `original_index` |
| `tile_map_cartogram` | same call, different tile choice |

All results differ from grid and mosaic results; arrays of tile indices do not carry over.

## 5. PR split

Sizes are estimates of changed lines. Every PR: `make check`; `pytest`; mypy on 3.13 and on 3.10 (`UV_PROJECT_ENVIRONMENT=<scratch dir> uv run --frozen --python 3.10 mypy`, since `make check` covers only 3.13); `make docs-test` (about 9 minutes) when docs, docstring cross-references or public names change; a report page. Result changes need before/after figures.

| # | PR | depends on | size | specific checks |
|---|---|---|---|---|
| 0 | Tag `main` before any removal (for example `v2-grid-mosaic`, which would show the last commit holding both layouts); merge 210, 215, 216, 217 into `main` in order, retargeting each | owner review | - | CI on `main`, which has moved (carto-flow#214) |
| 1 | Result parity in tiles: symbols ordered by region; `group_index` with `tile_count`; displacement vectors and arrows by `original_index` (also fixes `tile_count`); `tile_size_expansion="shared"`; the "contact descent" index entry | 0 (or stacked on 217) | ~100 source, ~150 tests | same tile per region before and after on a set of inputs; new tests for the two tables above; before/after figures for `plot_displacement` and `shared` |
| 2 | Decouple: `_build_*` into `tiles/_output.py`; result class hierarchy; legacy load mapping; mosaic fixture | 1 | ~250, mostly moves | tiles, grid and mosaic outputs identical; both fixtures load, plot, round trip |
| 3 | Switch consumers: `tile_map_cartogram`, README and figure, tutorial, gallery examples, how-tos, pipeline, tiling and tile layout explanations | 1 | ~400 plus notebook diffs | notebooks and gallery run in `make docs-test`; preset before/after figures; prose claims match runs |
| 4 | Remove grid and mosaic: packages, exports, registry, error messages, enums, dead fields, `show_pool`, tests deleted or ported, two explanation pages, one how-to, nav, changelog | 2, 3 | about -3100 source, -2000 tests, -1100 docs; +250 tests | tests for each error message and legacy load; coverage of ported behavior; search for `grid`/`mosaic` in `src`, `docs`, `tests`; delete stale `docs/generated` before the docs build; wheel smoke test in CI |
| 5 | `docs/migrating-to-3.0.md` (also the isotile tilings and carto-flow#200), cleanup of unreleased grid and mosaic changelog entries, nav | 4 | ~300 docs | every snippet in the guide run; strict docs build |
| 6 | Run time of tiles on large inputs (D3 decides whether it blocks the release) | 0 | unknown | quality unchanged on the tile-quality harness; time and memory at 900, 1800, 3100 |
| 7 | Issue 218, load hand-edited tile positions | 2 (final result class and symbol order); format decisions | separate design | round trip of an exported document; metrics recomputed |

PR 5 can be folded into PR 4. PRs 3 and 4 can be one; two keep PR 4 to deletion and error handling.

## 6. Issues and pull requests

| item | state | recommendation |
|---|---|---|
| carto-flow#198 (grid: margin tiles change the assignment) | open | close with PR 4. Whether tiles is sensitive to unused lattice tiles was not tested |
| carto-flow#206 (fix for 198) | closed 2026-12-06 | branch kept as tag `archive/grid-island-fix` |
| carto-flow#207 (grid energy assignment) | closed 2026-12-06 | branch kept as tag `archive/grid-energy` |
| carto-flow#191 (`repair_contiguity` slow, incomplete) | open | measured only through mosaic; close with PR 4 unless D4 keeps part of 205 |
| carto-flow#205 (speedup and fixes in `repair_contiguity`) | open, mergeable | D4. Changes in `geo_utils/contiguity.py` (about 280 added or removed lines) and two test files also affect voronoi (inferred from the shared function). Mosaic edits are obsolete; `retries` is passed only by mosaic |
| carto-flow#204 (mosaic lattice phase search), issue 192 | closed | nothing to do |
| carto-flow#208 (one tile algorithm) | open | implemented by the stack; close after PR 0 and move open points (large inputs, multi-part geometries, compactness 1) to new issues |
| carto-flow#218 (hand-edited positions) | open | applies to tiles; PR 7 |
| carto-flow#209 (nested group cartogram) | open | applies; update its references to 198 and 207 |
| carto-flow#210, #215, #216, #217 | drafts | PR 0; the text of 210 still leaves replacing grid and mosaic as a separate decision |
| carto-flow#113, #80 (benchmarks, comparison) | open | apply; add symbol benchmarks after removal, for tiles only |
| carto-flow#159 (tilings by isotile) | open | unaffected; closes with the release |

## 7. Open decisions

| # | decision | recommendation |
|---|---|---|
| D1 | Remove in 3.0.0 or deprecate first | decided 2026-12-07: remove, with the error messages and legacy loading of section 4 |
| D2 | Symbol order of tile results | decided 2026-12-07: order by region, then tile, so `result.symbols` stays aligned with the input for one tile per region |
| D3 | Large inputs | decided 2026-12-07: do not block the removal; state measured times in docs and guide, improve in a separate PR. Block the release only if county maps with one tile per county must work in 3.0.0: grid and mosaic finish 3100 in about 60 s, tiles did not within 300 s when measured |
| D4 | carto-flow#205 | keep the path pruning and the satellite fix for voronoi, without `retries`, only if voronoi runs with and without it justify the change; otherwise close 205 and 191 |
| D5 | `SymbolShape`, `SymbolOrientation` | decided 2026-12-07: remove both (nothing reads them) |
| D6 | Result classes and fields | decided 2026-12-07: one `TileLayoutResult` on `TiledLayoutResult` (`GridLayoutResult` and `MosaicLayoutResult` deleted); one `allowed_tile_indices` in place of `core_tile_indices` and `pool_tile_indices` (equal for tiles); `show_allowed` with one edge color replaces `show_pool`, `core_edgecolor`, `ring_edgecolor` and `pool_linewidth` (the allowed tiles can still be drawn); remove `LayoutData.components` and `component_labels` (only mosaic reads them; tiles finds land parts from the geometries); keep `default_size_normalization` (D13) |
| D7 | `tile_size_expansion="shared"` | decided 2026-12-07: support it in tiles (implemented in PR 222) |
| D8 | `distance_tolerance`, `adjacency_mode` in tiles | decided 2026-12-07: no warning and only a minimal note on `TileLayout`. Generic pipeline arguments: they build the adjacency used by `pre_scale` and stored on the result; the tiles placement does not read them. Document that on `TileLayout`; no warning (corrected 2026-12-06) |
| D9 | `pre_morph` default | decided 2026-12-07: keep False; mention it first in the mosaic migration |
| D10 | `tile_map_cartogram` | decided 2026-12-07: keep name and signature, build on `TileLayout` |
| D11 | `CirclePacking*` aliases (`layouts/packing/__init__.py:34-44` warns they go "in the next major release") and the `"topology"` key | decided 2026-12-07: remove in 3.0.0 (PR C8). Outside this removal, but 3.0.0 is that release: remove the aliases in a small PR, or change the warning |
| D12 | Untracked `src/carto_flow/mosaic_cartogram/`, branch of 204 (206 and 207 are archive tags) | decided 2026-12-07: tag the branch of 204 as `archive/mosaic-lattice-phase`, delete the branch; tar the untracked directory into the home directory, then delete it (done at C9) |
| D13 | `size_normalization` in `tiles` | honor it as in grid, default `"max"`; with `tile_count` and `group_by` apply it to tile-level sizes (with `"max"` the largest tile symbol fills its tile; with `"total"` the tile symbol areas sum to the geometry area and the largest symbols can exceed their tiles). The tile does not depend on it: tile area = total area / n times `tile_scale` (default 1, an area factor; replaces `tile_size`), and symbols keep their size relative to the tile (updated 2026-12-06, master plan decision 9) |

## Parity check, 2026-12-08

Checked on `main` at 5bc7802 (PR 222 and PR 213 merged; tiles is on `main`). Paths are under `src/carto_flow/symbol_cartogram/`. "Run" means a script on a 12-region grid of unit squares (4 by 3; `size` a column of 1 to 16; `tile_count` of 1, 2, 3 repeated; a `group_by` column of 0, 0, 1, 1 repeated), run with `create_symbol_cartogram(..., layout=TileLayout(), show_progress=False)`; the scripts are not kept. Not run: the full test suite, mypy, `make docs-test`, real maps, large inputs, and the metrics table of section 3 (not re-checked).

Result: since PR 222 the first table of "Verified defects" (symbol order, `group_index`, displacement vectors, `shared`) and the `size_normalization` gap of section 3 are closed. What PR 1 still has to do is small: progress messages, two error messages, one docstring note, tests.

### Items

| item | status on `main` | evidence |
|---|---|---|
| Symbol order, one tile per region | done | run: `source_indices` is 0..11 and `to_geodataframe()["name"]` equals the input order, also after shuffling the rows; test `test_symbols_follow_the_input_rows` (`tests/test_symbol_cartogram_tiles_options.py:139`) |
| Symbol order with `tile_count` (D2: region, then tile) | done | run: `original_index` is non-decreasing and each region has its count of symbols (24 symbols for counts 1, 2, 3 repeated); same test; documented at `layouts/tiles/__init__.py:332-333` |
| Symbol order with `group_by` | done | same test (`original_index` = 0..n-1) |
| Row order of `tiles_gdf` | done | `geometry_id` follows the symbols (asserted in the same test) |
| `group_index` with `tile_count` (the region) | done | run: `group_index` equals `original_index`; code `layouts/tiles/__init__.py:706-710`; test `test_group_index_with_tile_count_is_the_region` (`:167`) |
| `group_index` with `group_by` | done | run: 0, 0, 1, 1, ...; test at `:172`; none without grouping, test at `:178` |
| `to_geodataframe(level="group")` | done | run: 12 rows with `tile_count`, 2 rows with `group_by` (the page recorded a `ValueError` for `tile_count`) |
| `get_displacement_vectors()` | done | `result.py:826-831` indexes the region origins with `source_indices`; run: vectors equal symbol position minus the centroid of the symbol's region, for one tile per region (12 by 2) and `tile_count` (24 by 2); test `test_displacement_vectors_belong_to_the_symbols` (`:156`, three inputs) |
| `plot_displacement` | done | `visualization.py:194-199` indexes the same way. It is a function (`from carto_flow.symbol_cartogram import plot_displacement`), not a method; run: returns a `DisplacementPlotResult` for one tile per region, `tile_count`, a NaN `size` row, and NaN `size` with `tile_count`. No test calls it on a tiles result |
| `tile_size_expansion="shared"` | done | `data_prep.py:432`; run: with `tile_count`, symbols of regions with several tiles get smaller scales; tests at `:115` and `:123` |
| `size_normalization` `"max"` / `"total"` | done | run: same tile size and `base_size` (0.62 length units) for both; largest symbol scale (a length factor) 0.95 for `"max"` and 1.31 for `"total"`, sum of squared scales (area) 5.8 and 10.9; tests at `:64`, `:70`, `:266` |
| `tile_scale` replaces `tile_size` | done | tests at `:82`, `:96` |
| `compactness`, `components` with one tile per region | done | tests `:194-251` |
| `adjacency=` with one tile per region and with `tile_count` | done | `tests/test_symbol_cartogram_tiles_adjacency.py:182-208` (a matrix with one row per region is accepted with `tile_count`; the page says "ignored with a warning" and is out of date for that case) |
| `pre_scale` | done | run: `pre_scale=True` gives 12 symbols. No test on tiles (the page said "port the tests") |
| `group_by`, and `tile_count` with `group_by` | done | run; `tests/test_symbol_cartogram_group_by_support.py`; both together raise "Cannot set both tile_count and group_by." |
| Zero values in `tile_count` | done | run: counts 0, 2, 3 repeated give 20 symbols and none for the zero regions. No test on tiles (mosaic has `test_zero_count_region_gets_no_tiles_and_no_warnings`, `tests/test_symbol_cartogram_mosaic.py:583`) |
| All-zero `tile_count` column | missing | run: `ZeroDivisionError: float division by zero`; the message "TileLayout needs at least one tile to place" (`layouts/tiles/__init__.py:322`) is not reached |
| NaN in `size` | done | run: warning "Skipping 1 rows with null values", 11 symbols, `valid_mask` False at the NaN row; `get_displacement_vectors`, `plot_displacement`, `to_geodataframe` all give 11 rows; with `tile_count` too (23 symbols). No test on tiles |
| NaN in `tile_count` | wrong message | run: `ValueError: Column 'n' contains negative values.` after `RuntimeWarning: invalid value encountered in cast` (`layouts/data_prep.py:425`, `counts_raw.astype(np.int32)`); the cause is the NaN. Shared by every layout |
| Progress messages | missing | run: `show_progress=True` prints nothing for `TileLayout`, also with `pre_morph=True`. `_compute` takes `show_progress` (`layouts/tiles/__init__.py:361`) and never reads it; the default `MorphOptions(n_iter=100, show_progress=False)` (`:749`) hides the morph progress. Mosaic prints `[mosaic] ...` lines (`layouts/mosaic/__init__.py:252-320`) and passes the flag to `MorphOptions` (`:592`). Grid prints nothing |
| `show_pool` and its three style arguments (D6) | not done, C2 | `layouts/layout_result.py:436-477,514-521` still has `show_pool`, `core_edgecolor`, `ring_edgecolor`, `pool_linewidth` |
| `allowed_tile_indices` (D6) | not done, C2 | `layouts/tiles/__init__.py:726-727` sets `core_tile_indices` and `pool_tile_indices` to the same array (run: equal) |
| One `TileLayoutResult` (D6) | not done, C2 | `layouts/layout_result.py:652` `TileLayoutResult(MosaicLayoutResult)`; `from_serialized` maps `"grid"` and `"mosaic"` to their own classes (`:393-396`) |
| Decoupling from mosaic code | not done, C2 | `layouts/tiles/__init__.py:392` imports `_build_geodataframes` and `_build_transforms` from `..mosaic`; called at `:657` and `:666` |
| Legacy load of grid and mosaic files as tiles | not done, C2 | one fixture, `tests/data/saved_cartogram.json`; no mosaic fixture. Save and load of a tiles result gives `TileLayoutResult` (run) |
| `adjacency_mode`, `distance_tolerance` note (D8) | missing | no mention in `layouts/tiles/__init__.py`; run: `distance_tolerance=0.1` is accepted without a warning |
| `pre_morph` default False (D9) | done | run: no morph with the default |
| `tile_map_cartogram` on `TileLayout` (D10), preset, README | not done, C3 | outside C1 |
| Entry "contact descent" in the explanation index | not identified | `grep -i "contact descent"` over `docs` finds nothing; `docs/explanations/index.md` lists "Grid Layout", "Mosaic Layout" (which mentions "sqrt gradient descent") and "Tile Layout". Ask the owner which entry is meant, or drop it from PR 1 |

### What the page says is missing but is done

- Symbol order, `group_index` with `tile_count`, `to_geodataframe(level="group")`, displacement vectors and arrows (also with `tile_count` and NaN rows), `tile_size_expansion="shared"`, `size_normalization`, all by PR 222. The first tables of "Verified defects", the "Pipeline arguments" row for `shared`, the "Result attributes" rows for symbol order and `group_ids`, and the `size_normalization` row of "Grid options" still describe them as open; PR 1 in section 5 lists them as work.
- `adjacency=` with `tile_count` is accepted when the matrix has one row per region.

### Still missing for parity

1. Progress messages for `show_progress=True`. Proposal: one line per phase of `_compute` (lattice, assignment or allocation, repair), and pass `show_progress` to the default `MorphOptions` of `pre_morph`.
2. A clear `ValueError` for an all-zero `tile_count` column and for NaN in `tile_count`. The second is in `data_prep.py` and applies to every layout.
3. The D8 note on `TileLayout`: `adjacency_mode` and `distance_tolerance` build the adjacency used by `pre_scale` and stored on the result; the placement does not read them.
4. Tests on tiles for what was only run here: zero counts, NaN `size` row (with and without `tile_count`), `plot_displacement` (one tile per region, `tile_count`), `pre_scale`, `to_geodataframe(level="group")`.

The rest of the removal list (class fold, `allowed_tile_indices`, `show_allowed`, `LayoutData.components`, legacy load, `tile_map_cartogram`, preset) belongs to C2, C3 and C4.

### Proposed scope of PR 1 (C1)

- Source, about 50 lines: phase messages and the `MorphOptions` flag in `layouts/tiles/__init__.py` (`_compute`); the two error messages in `layouts/data_prep.py` and `layouts/tiles/__init__.py:322`; the D8 sentence in the `TileLayout` docstring.
- Tests, about 120 lines, in `tests/test_symbol_cartogram_tiles_options.py` or a new `tests/test_symbol_cartogram_tiles_inputs.py`: the five items of gap 4, the two messages, and a `capsys` test that `show_progress=True` prints and `False` does not.
- No result change: tile choice, symbol scales and order stay as on `main`, so no before/after figures. The report page (every PR gets one) states that and lists the run output of the items above.
- About 170 changed lines in total.

### Order with C2

C1 first, then C2. C1 edits `_compute` (progress), the zero-count message near `layouts/tiles/__init__.py:322`, the `TileLayout` docstring, `data_prep.py` and tests. C2 edits the import at `:392`, the calls at `:657` and `:666`, the return at `:726-727`, `layouts/layout_result.py`, `layouts/mosaic/__init__.py` (moves) and the loading in `result.py`. These are different hunks; rebasing C2 over C1 should conflict at most in line numbers. C1 must not move or rename `_build_*` or the result classes, and must not add uses of `core_tile_indices`, `pool_tile_indices` or `show_pool`. C1 is small enough to merge into C2 if the owner prefers fewer PRs; the progress messages are its only new behavior.
