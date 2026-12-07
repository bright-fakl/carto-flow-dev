---
title: "Tiles parity: progress messages and clear errors"
description: TileLayout prints progress with show_progress, an all-zero or NaN tile_count raises a clear error, and the remaining parity behaviors get tiles tests; no result changes.
kind: pr
pr: 224
url: https://github.com/bright-fakl/carto-flow/pull/224
topic: symbol
project: carto-flow
branch: feat/tiles-parity
base: main
date: 2026-12-07 13:40
before: main
after: feat/tiles-parity
inputs: US states without Alaska and Hawaii (49), 39 European countries, US states with tile_count (97 symbols) and with group_by (49).
---

## Change

- **Progress.** With `show_progress=True`, `TileLayout` prints `[tiles]` lines, like the `[mosaic]` lines: `[tiles] lattice: N tiles for M needed`, `[tiles] assigning M tile(s) to G region(s)` and `[tiles] building the result`. With `pre_morph=True` it also prints `[tiles] pre-morph` before the assignment line, and the default pre-morph options take `show_progress` from the layout, so the morph prints its own progress. With `show_progress=False` nothing is printed.
- **All-zero `tile_count`.** The `ZeroDivisionError` came from `layouts/data_prep.py` (`effective_ucr` divides by the total tile count). A check for every layout now raises `Column 'n' is zero in every row; at least one tile is needed.` The tiles message `TileLayout needs at least one tile to place` stays as a guard in `_compute`.
- **NaN in `tile_count`.** Every layout raises `Column 'n' contains 1 NaN value(s); tile counts must be finite integers.` It was `contains negative values`, after a cast warning.
- **Documentation.** The `TileLayout` notes say that `distance_tolerance` and `adjacency_mode` are arguments of the pipeline for every layout, build the adjacency matrix that is stored on the result and used by `pre_scale`, and do not change where the layout places symbols. One CHANGELOG bullet under Unreleased, Fixed.

## Tests

New file `tests/test_symbol_cartogram_tiles_inputs.py`, 11 tests: zero counts get no tiles; the all-zero and NaN `tile_count` errors; a NaN `size` row with and without `tile_count` (warning, `valid_mask`, symbol count, displacement vectors, `to_geodataframe` row count); `plot_displacement` and `get_displacement_vectors` with one tile per region and with `tile_count`; `pre_scale`; `to_geodataframe(level="group")` with `group_by` and `tile_count`; the progress lines with and without `pre_morph`, and silence with `show_progress=False`. No mosaic test was touched.

## Result

No figures: no result changes. `TileLayout()` on `main` and on the branch gives identical assignments and symbol scales, element by element, on the four inputs above.

## Checks

ruff check and format clean; mypy on Python 3.10 clean (114 files); `pytest -k "symbol_cartogram or data_prep"` 445 passed; CI passes (quality, tests 3.10 to 3.13, pandas3, wheel smoke test, check-docs). The agent's local docs build did not finish (it stopped at the gallery step); the CI docs check is the one that counts.
