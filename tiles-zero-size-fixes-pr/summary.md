---
title: "TileLayout: zero-size islands and pre_morph"
description: Two fixes for regions that pre_scale collapses to zero area: the coast computation of the tiles layout no longer raises IndexError, and the flow cartogram accepts a region collapsed to a point with value zero, so pre_morph no longer divides by zero.
kind: pr
pr: 237
url: https://github.com/bright-fakl/carto-flow/pull/237
topic: symbol
project: carto-flow
branch: fix/zero-size-tiles-230-231
base: main
date: 2026-12-09 14:00
before: main at 245a7b5
after: fix/zero-size-tiles-230-231 (three commits)
inputs: a 2 x 2 grid of squares plus a disconnected fifth region with size 0, size sizing with pre_scale=True, TileLayout with pre_morph False and True.
---

## Change

- **#230, `IndexError` in `_outline_points`.** `pre_scale` collapses a zero-value island to zero area. `_coasts` in `layouts/tiles/_single.py` samples the outline of every region, and a collapsed region has no outline. A region without an outline now gets coast share 0 and a zero coast direction, and keeps its tile. Reproduced with `size` sizing and `pre_scale=True` on a disconnected map; not reproduced with `tile_count`, where a zero-count region gets no tiles.
- **#231, divide by zero with `pre_morph=True`.** The collapsed piece went into the flow cartogram, which divides the value by the area. The flow cartogram now accepts a region collapsed to a point (zero area) when its value is zero: the input check skips it, it enters the flow as a one-point polygon that the flow moves, it keeps area 0 and density 0, and the result is not reported as invalid. With a nonzero value `create_flow_cartogram` raises a `ValueError`, because a region without area cannot grow. `TileLayout(pre_morph=True)` passes a collapsed piece with count 0, so the other regions are still morphed. No public signature changed; other cartograms still treat a collapsed polygon as invalid.
- Zero values are treated as valid elsewhere in the library (a zero-size symbol keeps its row), so a `ValueError` for the layout was not chosen.

## Verification

- A collapsed region at (1.2, 1.2) next to a large-value region ends at (1.134, 1.134): it moves with the flow. Area stays exactly 0.
- Tests: `test_region_without_outline_has_no_coast`, `test_pre_scale_with_collapsed_island_assigns_every_region`, `TestCollapsedComponent` (no `RuntimeWarning`, no `pre_morph` warning, `pre_morphed` stays true), and in `test_validate_geometries.py` the flow cases for value 0 (area 0, density 0, finite errors), movement with the flow, a nonzero value (error), and other checks still reporting a collapsed polygon as invalid.
- Full suite: 2156 passed, 2 skipped, 4 xfailed (the removed-layout module test is deselected locally because of leftover `__pycache__` folders; CI is clean). ruff and mypy are clean.

## Open points

- Issue #231 names zero or all-zero `tile_count` or sizing values. These do not reproduce a warning on `main` without a zero-area piece: an all-zero `size` leaves the geometries unchanged in `pre_scale`, and an all-zero `tile_count` raises `ValueError` before the layout runs. The PR fixes the cause that could be reproduced, the zero-area piece.
- A flow cartogram called directly with a `Point` geometry is still rejected (polygons only).
