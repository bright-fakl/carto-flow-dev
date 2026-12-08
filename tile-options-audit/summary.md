---
title: "Tiles layout: options by input type, and compactness and components for single tiles"
description: Which TileLayout and pipeline options apply with one tile per region, group_by and tile_count, and a prototype that applies compactness and components to one tile per region, measured on six maps.
kind: exploration
topic: symbol
project: carto-flow
related: tile-single-assignment-pr, tile-parity, tile-options-pr, one-neighbor-test-pr
date: 2026-12-06 14:00
before: feat/tiles-size, bc3f5f9 (the stack of carto-flow#215 to #217)
after: prototype patch on bc3f5f9 (not a branch, `prototype.patch`)
inputs: US states, Europe, Africa, Asia, South America, North America (one tile per region); hexagon lattice; Asia with `tile_count` for the check of components. Numbers are counts, no figures were judged.
status: led-to
closed: 2026-12-07 21:03
---

## Pipelines

Current pipeline: the pipeline computes tile sizes and an adjacency matrix with its own neighbor test; `TileLayout` finds neighbors by the border rule and draws from the region sizes.

![fig_pipeline_current.svg](fig_pipeline_current.svg)

figure: fig_pipeline_current.svg — Current pipeline: the pipeline's neighbor test and tile sizes against the border rule and region sizes of TileLayout. Amber marks an unused input or two definitions of neighbors.

Current paths inside `TileLayout`:

![fig_tiles_current.svg](fig_tiles_current.svg)

figure: fig_tiles_current.svg — Current paths inside TileLayout after the shared setup, with the options each path ignores.

Proposed: the allocation step (compactness, components) runs for every input, both solvers use only the allowed tiles, the adjacency matrix uses the border rule, and symbols are drawn from tile-level sizes.

![fig_tiles_proposed.svg](fig_tiles_proposed.svg)

figure: fig_tiles_proposed.svg — Proposed: allocation for every input, allowed tiles for both solvers, tile-level sizes, one neighbor test. Teal marks what changes.

Not in the proposal: the supplied adjacency stays ignored with `tile_count`, and the default of `compactness` still has to be settled for one tile per region (decision 7 of the master plan).

## Options by input type (bc3f5f9)

| option | one tile per region | `group_by` | `tile_count` |
|---|---|---|---|
| `tiling`, `rotation`, `offset`, `spacing`, `tile_size` | applies | applies | applies |
| `pre_morph`, `morph_options` | applies | applies | applies |
| `compactness` | ignored, with a warning | applies | applies |
| `components` | ignored, with a warning | applies | applies |
| supplied `adjacency` | applies | arranges the members of each group only | ignored, with a warning |
| `tile_size_expansion="shared"` | not relevant | not relevant | no effect (defect) |
| `size_normalization` | no effect (gap, D13 of the removal plan) | no effect | no effect |
| `distance_tolerance`, `adjacency_mode` (pipeline arguments) | not used by the placement; they still set `pre_scale` components and the adjacency stored on the result | same | same |

Behavior that has no option and exists on one path only: the shape-aware annealing (kept borders, open coasts, direction, one piece per land mass) runs with one tile per region; transport, swap and chain repair run with `group_by` and `tile_count`.

The path follows from the options: `group_by`, or any count above one, takes the allocation path. A `tile_count` column that is 1 everywhere takes the single path.

## Check of `components` (210 against the stack)

`components_check.py` on Asia with one tile per region and with `tile_count`:

| | 210 (2528f49) | stack (bc3f5f9) |
|---|---|---|
| one tile per region | the three values give different tile sets | identical tile sets, warning |
| `tile_count` | different | different |

## Prototype: compactness and components for one tile per region

`prototype.patch` runs the allocation of the grouped path first (the usable tiles by compactness, and the land mass each tile belongs to), then restricts the annealing and its start to those tiles and lets each region use tiles of its own land mass only. `proto_run.py` measures it. Counts of neighbor pairs kept of those in the input, contacts the input does not have, and regions touching no true neighbor.

| map | current | c = 0 | c = 0.5 | c = 0.75 | c = 1 |
|---|---|---|---|---|---|
| states, kept / false | 91 of 107 / 18 | 91 / 18 | 88 / 28 | 87 / 28 | 80 / 35 |
| Europe | 55 of 71 / 16 | 55 / 17 | 55 / 16 | 52 / 24 | 49 / 34 |
| Africa | 84 of 109 / 32 | 84 / 32 | 84 / 31 | 81 / 37 | 79 / 44 |
| Asia | 57 of 76 / 24 | 52 / 20 | 55 / 32 | 56 / 32 | 53 / 44 |
| South America | 18 of 23 / 2 | 18 / 2 | 16 / 5 | 16 / 5 | 15 / 7 |
| North America | 12 of 12 / 13 | 12 / 5 | 11 / 11 | 10 / 20 | 9 / 26 |

No enclosed unused tiles in any run except North America at 0.75 with `connected` (2). Compactness 0 gives the current results, within the noise of Asia and North America. Compactness costs neighbor pairs and adds contacts the input does not have, step by step.

Components at compactness 0.5 (kept / false): Europe separate 55 / 16, connected 56 / 16, spaced 55 / 16; Asia 55 / 32, 55 / 30, 60 / 26; North America 11 / 11, 10 / 11, 10 / 6; Africa the same for all three.

## What this shows

- Applying both options to one tile per region is a small change: the allocation of the grouped path gives the allowed tiles, and a mask on the cost and the annealing's reach enforces them. It runs as fast as the current path.
- The default of `compactness` cannot be the same for all paths without a loss: 0.75 loses 4 pairs and adds 10 contacts on the states; the grouped paths need spare-tile limits to stay contiguous. A default that follows the path, or a lower common default measured on the grouped inputs, is needed.
- `components` changes the placement of islands a little on these maps; the effect on kept pairs is between minus 2 and plus 5 and not consistent. No figures were judged.
- The contact cost between land masses (the `FOREIGN` term of the annealing) and `connected` pull in opposite directions: `connected` puts islands against the main block and the energy counts those contacts as false.

## Connected and the contact cost between land masses

The annealing charges a contact between regions of different land masses (`_FOREIGN`, 4.0) unless they belong to one group of nearby islands. `foreign_check.py` runs `connected` at compactness 0.5 with and without that charge (kept pairs of the input / contacts the input does not have):

| map | connected with the charge | connected without | separate |
|---|---|---|---|
| Europe | 56 of 71 / 16 | 55 / 20 | 55 / 16 |
| Asia | 55 of 76 / 30 | 56 / 34 | 55 / 32 |
| North America | 10 of 12 / 11 | 10 / 12 | 11 / 11 |
| States (one land mass) | 88 of 107 / 28 | 88 / 28 | 88 / 28 |

The charge makes no difference in kept pairs (one pair at most) and removing it adds 1 to 4 contacts the input does not have. With the allocation mask the contacts between land masses are mostly fixed by the allocation, so the earlier concern that the charge opposes `connected` does not show in these numbers.

## `tile_count` and the sizes (cause of the `shared` and `size_normalization` gaps)

`TileLayout` draws each symbol with `_build_transforms(..., sizes_G, ...)`, the sizes of the regions before the tile expansion. `prepare_layout_data` applies `tile_size_expansion` and `size_normalization` to the sizes of the tiles (`data.sizes`), which the tiles layout does not use for drawing. So `"shared"` and `"total"` cannot have an effect for `tile_count`.

## Neighbor tests: pipeline adjacency and tiles

| | pipeline (`find_adjacent_pairs`, behind `compute_adjacency`) | tiles (`find_bordering_pairs`) |
|---|---|---|
| Buffer | half of `distance_tolerance` around each geometry; default 0.1 % of the mean region diameter | 1 % of the mean region diameter around each boundary |
| A pair is neighbors when | the overlap of the two buffers has an outline longer than `distance_tolerance` (default 0.1 % of the diameter) | the shared border exceeds 5 % of the mean region diameter |
| Shared length | boundary of one region inside the buffer of the other | mean of both directions |
| Weights | `adjacency_mode`: binary, shared length over perimeter, or neighbor area share | strength from the shared length over the shorter outline, full from 0.25 |

The pipeline test accepts any contact longer than a thousandth of a diameter, so it counts corner touches; the tiles test needs a border of a twentieth of a diameter. Pairs found by one test only (`neighbor_tests.py`, default settings):

| map | pipeline | tiles | pipeline only |
|---|---|---|---|
| states | 109 | 107 | Utah-New Mexico, Arizona-Colorado (Four Corners) |
| Africa | 110 | 109 | Botswana-Zambia |
| Asia | 77 | 76 | Turkey-Azerbaijan (a short real border) |
| Illinois districts | 37 | 36 | one pair of districts |
| Europe, South America, North America | equal | equal | none |

The tiles test never finds a pair that the pipeline test misses. The adjacency plots and anything built from `result.adjacency` therefore show a few contacts that the tiles placement did not try to keep.

## Duplication

`find_adjacent_pairs` has other users that need its exact-cell behavior or its `min_shared_length` filter: Voronoi contiguity and extraction (cells that share edges exactly), `repair_contiguity`, and `prescale`. `compute_adjacency` (symbol pipeline) is the only user that corresponds to the tiles test. Making `compute_adjacency` use `find_bordering_pairs` gives one definition of neighbors for symbol cartograms; `distance_tolerance` would then set the buffer width. It changes the neighbor sets of packing and centroid by 0 to 2 pairs per map on the maps above, and `pre_scale` components where a corner touch joined two components; none of that is measured on those layouts yet.

## Not checked

- Grouped inputs with a lower common compactness default.
- Figures of the prototype layouts.
- Counties and districts as one tile per region with these options.


## Correction (2026-12-06)

`distance_tolerance` and `adjacency_mode` are arguments of `create_symbol_cartogram`/`prepare_layout_data` for every layout: they build the adjacency matrix that grid, packing and centroid use for placement, that `pre_scale` uses to find connected components, and that the result stores for the adjacency plots. The tiles placement takes its neighbors from the shared border length and does not read them, but they are not without effect with `tiles`. Recommendation: document that on `TileLayout`; no warning.

## One implementation of the neighbor test (2026-12-07)

`find_adjacent_pairs` and `find_bordering_pairs` differ in four ways: what is buffered (each polygon against each boundary line), how the shared length is measured (one direction against the mean of both), how many parameters set the buffer and the minimum length (one tolerance for both against two), and the reference length (square root of the mean area against the diameter of the circle with the mean area).

Two checks on seven maps (US states, Europe, Africa, Asia, South America, North America, Illinois districts), scripts `neighbor_min_length.py` and `neighbor_one_function.py`:

- `find_adjacent_pairs` with `min_shared_length` at 2 %, 5 % and 10 % of the tile size gets within 0 to 2 pairs of `find_bordering_pairs` at 5 % (states 105 against 107, Asia 74 against 76, Europe 70 against 71, Illinois equal at 36), never exactly: its one-direction measure gives shorter lengths for the same border.
- `find_bordering_pairs` with a minimum length of 0.1 % of the tile size gives exactly the pair sets of `find_adjacent_pairs` on all seven maps, with buffer widths of 0.1 %, 0.2 %, 0.5 % and 1 %.

Not checked: Voronoi cells and the contiguity code (cells that share edges exactly, absolute minimum lengths such as `adj_min_shared_length`), and run time.

Decision 8 (2026-12-07): one implementation. `find_bordering_pairs` takes the minimum length as an absolute value as well as a fraction, `find_adjacent_pairs` becomes a wrapper with its signature, `compute_adjacency` uses the tiles defaults. The PR compares Voronoi and contiguity results before and after; if they differ, `compute_adjacency` uses `find_bordering_pairs` and the wrapper stays unchanged.

