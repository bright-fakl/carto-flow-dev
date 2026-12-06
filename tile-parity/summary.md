---
title: "Tiles layout against grid and mosaic: features and options"
description: What users would lose if the tiles layout replaced the grid and mosaic layouts in carto-flow 3.0.0, with quality and run time measurements and the work that removal needs.
kind: exploration
topic: symbol
project: carto-flow
related: tile-single-assignment-pr, tile-grouped, tile-quality
date: 2026-12-05 23:55
before: grid and mosaic layouts (carto-flow 2.x)
after: tiles layout as of carto-flow#215 (draft)
inputs: 33 single-tile maps, 8 tile_count inputs, 8 group_by inputs (hexagons); 16 unit squares and small edge cases for behavior; US counties and states for run time.
status: led-to
closed: 2026-12-06 00:32
---
## Gaps in tiles

| gap | detail | suggestion |
|---|---|---|
| Large one-tile-per-region inputs | 900 regions 50 s (grid 4 s, mosaic 6 s); 3100 counties did not finish within 300 s (grid and mosaic about 60 s) | fix before removal |
| `adjacency`, `adjacency_mode`, `distance_tolerance` | grid follows a given adjacency matrix; tiles derives borders from the geometries and ignores them without a warning (mosaic ignores a given matrix too) | support a given matrix, or warn |
| Explicit `tile_size` | mosaic has it; tiles derives the size from the mean geometry area | add |
| Enclosed hole count in the metrics | mosaic reports enclosed unused tiles; tiles reports pockets (more than half of the neighbors used) | add |

## Options with no counterpart

| layout | option | in tiles |
|---|---|---|
| grid | `origin_weight`, `neighbor_weight`, `topology_weight`, `compactness` | fixed internal weights; the tiles `compactness` is a different quantity and applies only with `tile_count` or `group_by` |
| grid | `fill_holes`, `min_hole_fraction`, `fix_islands`, `verbose` | built into the objective; no switch (a hole limit is in carto-flow#211) |
| grid | `grid_size`, `symbol_shape`, `symbol_orientation` | nothing to lose: grid accepts and never reads them |
| mosaic | `morph` (default True), `morph_options` | `pre_morph` (default False), `morph_options` |
| mosaic | `extra_tile_rings`, `min_overlap_frac` | replaced by `compactness` |
| mosaic | `min_one_tile_per_region` | not needed: every region is placed |
| mosaic | `hungarian_options` (9 settings) | none |
| mosaic | metrics `repair_passes`, `n_unassigned_core_tiles`, `n_noncontiguous_regions` | `n_split_groups`, `n_stray_tiles`, `n_pockets` |

`tiling`, `spacing`, `rotation` and `offset` exist in all three.

## Same or better in tiles

- `tile_count` and `group_by` (grid has no `group_by`).
- Sizing by a column: symbol sizes equal grid's at default settings. `size_normalization="total"` enlarges the grid lattice and symbols; tiles and mosaic ignore it.
- Zero values and zero tile counts. With all sizes zero, grid draws nothing; mosaic and tiles draw full tiles.
- Square, hexagon, triangle and quadrilateral tilings, rotation and offset ran in all three.
- Plotting the tiling and saving and loading results (`tiles_gdf` is not restored for mosaic or tiles).
- Result does not depend on row order.

## Quality (hexagons)

| inputs | layout | groups or land masses split | tiles disconnected | unplaced | lone regions | neighbor pairs kept | false contacts per region | holes (on land) | total time |
|---|---|---|---|---|---|---|---|---|---|
| 33 single-tile maps, 756 regions | grid | 3/53 | 3 | 0 | 12 (1.6%) | 77.4% | 0.35 | 0 | 2 s |
| | mosaic | 0/53 | 0 | 4 | 28 (3.8%) | 64.5% | 0.84 | 0 | 14 s |
| | tiles | 1/53 | 1 | 0 | 1 (0.14%) | 82.2% | 0.38 | 0 | 33 s |
| 8 tile_count inputs, 243 regions | grid | 69/243 | 114 (9.7%) | 0 | 3 (1.3%) | 78.7% | 1.38 | 2 (2) | 1 s |
| | mosaic | 0/243 | 0 | 0 | 6 (2.5%) | 69.0% | 0.68 | 3 (0) | 6 s |
| | tiles | 0/243 | 0 | 0 | 7 (3.0%) | 72.8% | 0.60 | 1 (1) | 2 s |
| 8 group_by inputs, 1320 regions, 83 groups | mosaic | 0/83 | 0 | 3 | 63 (4.9%) | 54.8% | 1.27 | 14 (0) | 15 s |
| | tiles | 0/83 | 0 | 0 | 21 (1.6%) | 63.5% | 1.12 | 0 | 4 s |

## Run time

| input | grid | mosaic | tiles |
|---|---|---|---|
| 250 counties, one tile each | 0.9 s | 1.7 s | 14 s |
| 900 counties | 4 s | 6 s | 50 s |
| 3100 counties | 59 s (2.3 GB) | 57 s (1.0 GB) | over 300 s |
| 49 states, about 500 tiles | 0.7 s | 3.5 s | 1.2 s |

16 cores, 7 GB memory.

## Behavior shared by all three

Point geometries, empty geometries and a `tile_count` column of only zeros fail with errors that do not name the cause.

## Work to remove grid and mosaic

- `tiles` imports `_build_geodataframes` and `_build_transforms` from the mosaic module, and `TileLayoutResult` subclasses `MosaicLayoutResult`.
- The preset `tile_map_cartogram` uses `GridBasedLayout`.
- Saved files with `layout_type` "grid" or "mosaic" need to keep loading.
- Exports, README, the tutorial, two explanation pages and two overview pages, examples, how-to notebooks.
- About 15 test files refer to grid or mosaic, among them 1500 lines of mosaic tests to port or drop.
- A migration table of the options above in the 3.0 migration guide.
- The `TileLayout` class docstring in carto-flow#215 still describes an integer program.

Scripts: `probe.py`, `probe2.py`, `probe3.py`, `parity_q.py`, `scale.py`; values in `q_grid.json`, `q_mosaic.json` and `../tile-quality/graded.json`.

## Outcome (2026-12-06)

The comparison is part of the basis of the removal plan.
