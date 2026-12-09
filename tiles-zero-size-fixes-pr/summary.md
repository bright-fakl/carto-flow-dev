---
title: "TileLayout: zero-size islands and pre_morph"
description: Two fixes for regions that pre_scale collapses to zero area: the coast computation of the tiles layout no longer raises IndexError, and pre_morph is skipped instead of dividing by zero in the flow cartogram.
kind: pr
pr: 237
url: https://github.com/bright-fakl/carto-flow/pull/237
topic: symbol
project: carto-flow
branch: fix/zero-size-tiles-230-231
base: main
date: 2026-12-09 14:00
before: main at 245a7b5
after: fix/zero-size-tiles-230-231 (two commits)
inputs: a 2 x 2 grid of squares plus a disconnected fifth region with size 0, size sizing with pre_scale=True, TileLayout with pre_morph False and True.
---

## Change

- **#230, `IndexError` in `_outline_points`.** `pre_scale` collapses a zero-value island to zero area. `_coasts` in `layouts/tiles/_single.py` samples the outline of every region, and a collapsed region has no outline. A region without an outline now gets coast share 0 and a zero coast direction, and keeps its tile. Reproduced with `size` sizing and `pre_scale=True` on a disconnected map; not reproduced with `tile_count`, where a zero-count region gets no tiles.
- **#231, divide by zero with `pre_morph=True`.** `TileLayout._working_geometries` passed the collapsed piece to the flow cartogram, which divides the value by the area (`workflow.py`). The layout caught the exception and reported `pre_morph failed` as a `UserWarning`. When any piece has zero area, `pre_morph` is now skipped and the unmorphed pieces are used, the same fallback as for fewer than two pieces. `flow_cartogram/workflow.py` is unchanged: a direct flow call with a zero-area geometry still divides by zero.
- Zero values are treated as valid elsewhere in the library (a zero-size symbol keeps its row), so a `ValueError` was not chosen.

## Verification

- Tests that fail before and pass after (confirmed by reverting the source change): `test_region_without_outline_has_no_coast[collapsed0/collapsed1]`, `test_pre_scale_with_collapsed_island_assigns_every_region`, `TestCollapsedComponent::test_tiles_handles_collapsed_component[False/True]`. The `True` case fails before the fix with the `pre_morph failed (divide by zero encountered in divide)` warning.
- Full suite: 2239 passed, 2 skipped, 4 xfailed. ruff check, ruff format and mypy are clean.

## Open points

- Issue #231 names zero or all-zero `tile_count` or sizing values. The agent could not reproduce a warning for those on `main` without a zero-area piece: an all-zero `size` returns the geometries unchanged from `pre_scale`, and an all-zero `tile_count` raises `ValueError` in `prepare_layout_data` before the layout runs. The PR fixes the cause that it could reproduce, the zero-area piece. If the issue came from a state that no longer exists on `main`, "Fixes #231" is accurate for the code path found, not for the wording of the issue.
- A flow cartogram called directly with a zero-area geometry still divides by zero.
