---
title: position_colors, a color per region by where it is
description: Colors blended from four corner colors; stored as a column, they show where each region went in a cartogram.
kind: pr
pr: 338
url: https://github.com/bright-fakl/carto-flow/pull/338
topic: plotting
project: carto-flow
branch: feat/position-colors
base: main
date: 2026-12-18
before: Colors come from data values or categories only
after: One color per region by its position on the input map, per group if wanted
inputs: 49 US states, 3,108 US counties
---

## Use

```python
states["color"] = position_colors(states)          # from the input map
cartogram = create_symbol_cartogram(states, "Population").to_geodataframe()
cartogram.plot(color=cartogram["color"])           # the column travels with the rows

position_colors(counties, by="State Name")         # every state gets the full range of colors
position_colors(states, corners=[southwest, southeast, northwest, northeast])
```

## Color schemes

C is the default. The last column simulates red-green color blindness (deuteranopia).

![Three corner color schemes on states, a circle cartogram, counties by state and as seen with deuteranopia](schemes.png)

| Scheme | Southwest | Southeast | Northwest | Northeast |
|---|---|---|---|---|
| A | `#2b59c3` | `#c8362b` | `#17b8a6` | `#f4c542` |
| B | `#1f3b73` | `#8c3b00` | `#9fd4ff` | `#ffd08a` |
| C (default) | `#3a0ca3` | `#d00000` | `#00b4d8` | `#ffba08` |

## Note

`create_symbol_cartogram(...).to_geodataframe()` numbers its rows from 0 instead of keeping the index of the
input. Colors kept as a column are not affected; colors matched to the result by index are.
