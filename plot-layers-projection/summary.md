---
title: "plot_adjacency and plot_displacement: every layer follows projection"
description: Links, nodes, arrows and original geometries are drawn in the coordinates of the symbols.
kind: pr
pr: 398
url: https://github.com/bright-fakl/carto-flow/pull/398
topic: symbol
project: carto-flow
branch: fix/plot-layers-projection
base: main
date: 2026-12-22
before: projection moved only the symbols; links, nodes, arrows and original geometries stayed in other coordinates
after: all layers use the view of plot()
inputs: US census states without Alaska and Hawaii in longitude and latitude, sized by population (packing layout); Natural Earth world countries, centroid layout on the sphere. The input outlines are gray in every panel.
---

## Figures

figure: fig_before_after.png — Before (left) and after (right), with the input outlines in gray. Rows: plot_adjacency and plot_displacement on the US states with "EPSG:3857"; plot_adjacency on the world on the sphere with the default "auto".

## Behavior

- Nodes, arrow ends and `original_gdf` outlines are converted as `plot()` converts the symbols, for `"auto"`, `None` and a CRS, also with `show_symbols=False`.
- Links become densified curves and are cut at the edge of the map. The parts stay one segment.
- On the sphere, an arrow across the edge of the map leaves it instead of running across the whole map.
- Nothing is drawn for a position behind an orthographic horizon; `ValueError` is raised when nothing has a position.
- Data without a coordinate system is drawn unchanged.

## Not changed

- `plot()`: in a view centered away from longitude 0 (for example `+proj=eqearth +lon_0=150`), a symbol of a sphere result that straddles the edge of the view is drawn across the whole map.
- `plot_comparison` draws the original geometries in their own coordinates on separate axes.
- `plot_tiling` has the same kind of defect and is fixed in [PR 397](https://github.com/bright-fakl/carto-flow/pull/397).
