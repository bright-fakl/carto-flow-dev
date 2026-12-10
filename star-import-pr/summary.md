---
title: "Star import of carto_flow.symbol_cartogram"
description: Four names listed in __all__ of symbol_cartogram are now imported, and a test checks every __all__ of the package.
kind: pr
pr: 249
url: https://github.com/bright-fakl/carto-flow/pull/249
topic: symbol
project: carto-flow
branch: fix/star-import
base: main
date: 2026-12-10 13:00
before: main at 6ad12c0
after: fix/star-import (one commit)
inputs: every module of the package.
---

## Change

`from carto_flow.symbol_cartogram import *` raised `AttributeError`. `FlowDensityHistory`, `FlowDensityMetrics`, `PackingHistory` and `PackingMetrics` were in `__all__` but not imported; they are now imported from `layouts`. No computed result changes, so there are no figures.

## Checks

- `tests/test_public_names.py` imports every module and resolves every name of its `__all__`: 112 passed.
- ruff and mypy pass. No other module had an unresolved name.
