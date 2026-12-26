---
title: "Symbol sizes and gap after creation"
description: from_tilegram and restyle take the size and gap settings of create_symbol_cartogram for tile cartograms
kind: pr
pr: 496
url: https://github.com/bright-fakl/carto-flow/pull/496
topic: symbol
project: carto-flow
branch: feat/495-load-restyle-sizing
base: main
date: 2026-12-26
before: a loaded tilegram draws every symbol as its full tile; sizes are set only at creation
after: from_tilegram and restyle take size, size_scale, size_reference, size_clip and spacing
inputs: US states, one tile per region, tile_count, group_by, plane, sphere, point input
---

## API

```python
loaded = SymbolCartogram.from_tilegram("map.tilegram.json", size="Population", spacing=0.05)
restyled = loaded.restyle(size_scale="linear", spacing=0.2)
```

A given setting replaces the earlier one and the others stay. The tiles of every region stay. Other layouts than tile layouts reject these arguments.

## Computed, loaded and restyled

![Computed, loaded without settings, loaded with settings, restyled](restyle_sizing.png)

## Checks

Restyled and loaded symbols equal newly created ones to rounding (below 1e-6 of a symbol width).

With `pre_scale=True`, or `point_shapes="disk"`, the sizes also shaped the arrangement at creation. `restyle` keeps that arrangement, and creating again may place tiles differently.

## Choices to check

- `from_tilegram` has `spacing=0` by default, so loading is unchanged; `TileLayout` has 0.05.
- A region without a value in the `size` column raises `ValueError`.
- `size` cannot be unset with `restyle`.
