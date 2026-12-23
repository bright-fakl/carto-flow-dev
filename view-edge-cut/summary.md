---
title: Shapes are cut at the edge of a view centered away from longitude 0
description: With a projection such as Equal Earth centered on longitude 150 or -90, symbols, tiles and regions that crossed the edge of the map were drawn as bars across it; they are now cut there.
kind: pr
pr: 400
url: https://github.com/bright-fakl/carto-flow/pull/400
topic: symbol
project: carto-flow
branch: fix/view-edge-cut
base: main
date: 2026-12-22
before: origin/main @ 9384261
after: fix/view-edge-cut @ 9ab3097
inputs: world countries (bundled), without Antarctica
---

# Shapes are cut at the edge of a view

Equal Earth centered on longitude 150 and -90. In each row: the input outlines in the same view (converted with the
fix), the result before and after. The default view (longitude 0) does not change.

`view_geometries`, which every plot function uses for `projection=`, now splits polygons and lines along the meridian
at the left and right edge of the map before the conversion. This applies to world projections and conic ones.

## Symbols (packing layout, `plot()`)

![symbols](fig_symbols.png)

## Tile grid (`plot_tiling`)

![tile grid](fig_tiling.png)

## Noncontiguous cartogram, regions over their outlines

![noncontiguous](fig_noncontiguous.png)

## Where the defect occurred

Counted as drawn paths with a step of more than 1900 km between two vertices, before the fix: symbol `plot()` (packing,
tiles and centroid layouts), `plot_displacement`, `plot_adjacency`, `plot_comparison` and `plot_tiling`; flow and
Voronoi `plot()` and `plot_comparison`; noncontiguous, partitions, dot density and compaction. It occurred for results
on the sphere and for planar results viewed in a rotated projection. After the fix none of these has such a step.

## Not changed

- **Animations** keep one drawn vertex per computed vertex, so shapes are not split, and with a rotated `projection`
  a shape across the edge is still drawn across the map.
- **Azimuthal views** have a different defect. In `laea` or `aeqd`, a region that contains the point opposite the center
  (Brazil for a view centered on 10 N 120 E) fills the whole disk. In `ortho`, shapes that reach behind the horizon
  have no position there and are drawn with straight edges or gaps.
- Interrupted and transverse or oblique projections are not cut.
- A Voronoi label at the centroid of a cell that was cut can lie between the two parts. The same holds in the default
  view for cells across longitude 180.
