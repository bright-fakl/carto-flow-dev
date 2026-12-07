---
title: "Remove the CirclePacking aliases and the topology layout key"
description: The deprecated CirclePacking* class names and the "topology" layout key are removed; the old names raise an error that names the replacement.
kind: pr
pr: 223
url: https://github.com/bright-fakl/carto-flow/pull/223
topic: infra
project: carto-flow
branch: feat/remove-packing-aliases
base: main
date: 2026-12-07 13:38
before: main
after: feat/remove-packing-aliases
inputs: none (no result-changing edit)
---

## Change

- Removed `CirclePackingLayout`, `CirclePackingLayoutOptions` and `CirclePackingAdvancedOptions` (aliases of `PackingLayout`, `PackingLayoutOptions` and `PackingAdvancedOptions`) and the layout key `"topology"` (alias of `"packing"`).
- Importing an old class name raises `ImportError: CirclePackingLayout was removed in carto-flow 3.0.0; use PackingLayout.` (the same form for the other two, from `carto_flow.symbol_cartogram`, `.layouts` and `.layouts.packing`). Any other missing attribute still raises `AttributeError`.
- `layout="topology"` raises the existing `ValueError: Unknown layout 'topology'. Valid layouts: centroid, flow_density, grid, mosaic, packing, tiles`.
- Not touched: the grid option `topology_weight` (it goes with the grid removal) and `docs/migrating-to-2.0.md`, whose line saying that `topology` stays an alias is history; the 3.0 migration guide (C5) lists the renames and the key.

## Files

`CHANGELOG.md` (the unreleased Deprecated entry moved to Breaking changes), `src/carto_flow/symbol_cartogram/__init__.py`, `layouts/__init__.py`, `layouts/packing/__init__.py`, `docs/explanations/symbol-cartogram-circle-packing.md` and `symbol-cartogram-pipeline.md`, `docs/how-to/style-symbols-by-category.ipynb` (used `layout="topology"`), `tests/test_packing_square.py` (the alias tests are replaced by two tests that the old names raise), and the ordinary uses in `tests/test_symbol_cartogram_baseline.py`, `..._group_by_support.py` and `..._mosaic.py`.

## Result

No figures: the edit does not change any result.

## Checks

ruff check, ruff format --check and mypy on Python 3.10 pass; `pytest -k "packing or registry or layout or group_by or baseline"` 207 passed (run before the notebook fix); CI passes on the final commit (quality, tests 3.10 to 3.13, pandas3, wheel smoke test, check-docs). The first CI run failed in check-docs because a notebook still used `layout="topology"`; it was fixed in the second commit. A local docs build was not completed.
