---
title: "PR 384: components, the coast term and the orientation of the tile layout on the sphere"
description: "components connected and spaced, the coast term with a tangent direction per tile, and the documented orientation; planar results are bit-identical."
kind: pr
pr: 384
url: https://github.com/bright-fakl/carto-flow/pull/384
topic: sphere tiles
project: carto-flow
branch: feat/sphere-tiles-pr4
base: main
date: 2026-12-21
before: "components connected and spaced raised on the sphere; no coast term"
after: "both work with great-circle attachment; the coast term acts with a direction at each tile"
inputs: "world without Antarctica, US states, Europe, Oceania with Russia and Japan across longitude 180"
---

# PR 384

Figures (same directory): fig_coast.png (before/after of the coast term, input outline in red), fig_components.png
(separate | connected | spaced, default compactness and 0.6), fig_oceania.png (across longitude 180).

## Design

```python
allocate_tiles(outlines, need, grid.centers, adjacency, size, options.components,
               rank=_tile_order(outlines, grid, step),   # rank(part, free, single, anchor)
               positions=_centers_of(outlines), sphere=True)
# a land mass placed at `anchor` is ranked as its outline rotated along the great circle from its position to the anchor
tiles = grid.centers[free] @ _turn(centers[part], anchor)

# surface-specific direction at a tile, no branch in the solver
cosine = lattice.tangent(self.coast_direction, t) @ lattice.tangent(offset, t).T
```

## Results

World, kept neighbor pairs and holes (before | after the coast term): 0.74 / 0 holes | 0.74 / 4 holes; US 0.86 | 0.85;
Europe 0.74 | 0.73. Over 10 world runs the means are 0.737 | 0.744 kept, 0.70 | 1.10 holes. The coast term is neutral in
this measure. The holes come from the Mediterranean countries displaced into the Sahel in a crowded world grid.

Straight push (plane, 6 runs per dataset): kept pairs equal with and without it.

## Checks

33 planar runs bit-identical to main; 7 sphere runs with `tile_count`, `group_by` and compactness bit-identical; `pre_morph`
planar runs identical in assignments and positions.
