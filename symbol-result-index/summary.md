---
title: The symbol cartogram result keeps the input index
description: to_geodataframe of a symbol cartogram numbered its rows from 0; it now keeps the index, like the other results.
kind: pr
pr: 339
url: https://github.com/bright-fakl/carto-flow/pull/339
topic: symbol cartogram
project: carto-flow
branch: fix/symbol-result-index
base: main
date: 2026-12-18
before: Rows numbered from 0
after: The index of the input
inputs: Synthetic squares with a text index; US states for the check of the other results
---

No figures: the shapes do not change.

## Index of each result before the change

For 12 states indexed `a` to `l`:

| Result | Index of `to_geodataframe()` |
|---|---|
| flow, Voronoi, non-contiguous, compaction | the input index |
| symbol (circles, tiles) | 0 to 11 |

## Behavior now

```python
states.index = states["State Abbreviation"]
result = create_symbol_cartogram(states, "Population").to_geodataframe()
result.index.equals(states.index)        # True

# several tiles per region: the label is on every tile
tiles = create_symbol_cartogram(states, tile_count="t", layout="tiles").to_geodataframe()
# level="group": a group has the label of its first row
groups = cartogram.to_geodataframe(level="group")

result.reset_index(drop=True)            # the numbering of 2.x
```
