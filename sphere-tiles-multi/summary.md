---
title: "PR 379: tile_count, group_by and compactness for the tile layout on the sphere"
description: "The multi-tile cases of the tile layout on the sphere use the planar solver through small hooks; planar results are bit-identical."
kind: pr
pr: 379
url: https://github.com/bright-fakl/carto-flow/pull/379
topic: sphere tiles
project: carto-flow
branch: feat/sphere-tiles-multi
base: main
date: 2026-12-21
before: "tile_count above 1, group_by and compactness raised on the sphere"
after: "they work; far parts of a region get tiles near each part"
inputs: "world without Antarctica, US states, synthetic belts and island groups"
---

# PR 379: tile_count, group_by and compactness on the sphere

## Design

The planar functions are reused; the surface enters through hooks:

```python
label = assign_groups(cost, capacity, allowed, lattice, step)       # transport + swap/chain repair (shared)
allocate_tiles(outlines, need, centers, adjacency, size, "separate", rank=_tile_order(...))
_split_into_pieces(unit_geom, unit_cap, order, step, close=_close_parts(step))
hand_to_members(label, piece_unit, unit_of_geom, geom_rank, fit=_fit_members(...))
```

Sphere side: cost of a tile = squared great-circle distance (steps) to the piece plus 0.1 times to its middle; tiles of a land mass ordered by signed distance to its outline; `Lattice.edge_distance` replaces the convex-hull cost of an unused tile. Regions are unions of tile outlines in longitude and latitude (grid 1e-3 degree, because adjacent tiles are drawn in different local projections and differ by up to about 100 m along shared edges). One tile per region without `compactness` runs the PR 370 code.

An ordering by the planar silhouette (scaled copy) in the azimuthal projection around the land mass was tried first: fewer enclosed tiles with one tile per region and compactness 0.5 (2 against 11), but a belt of regions around the earth put tiles up to 5 steps from their regions; signed distance keeps them within 0.8 steps.

## Planar results are bit-identical

33 planar cases (`cases.py` of the PR 369 report) hash identically before and after: 33 of 33. Sphere cases with one tile per region (world, world without Antarctica, Europe, US states, world rotated 20 degrees): 5 of 5.

## Results

World without Antarctica, tile counts of `round(population / d)` at least 1; US states, tile count 1 or 2 (by area) or 1 or 3. Tile area is relative to the mean of the grid.

| input | tiles needed | grid tiles | correct counts | split groups | tile area | seconds |
|---|---|---|---|---|---|---|
| world, d = 80 million | 223 | 912 | 176/176 | 0 | 0.81 to 1.03 | 8.0 |
| world, d = 40 million | 293 | 1112 | 176/176 | 0 | 0.80 to 1.03 | 11.3 |
| world, d = 20 million | 459 | 1752 | 176/176 | 2 | 0.79 to 1.02 | 10.4 |
| world, group_by continent | 176 | 672 | 176/176 | 0 | 0.82 to 1.03 | 5.9 |
| US, counts 1 or 2 | 76 | 4092 | 51/51 | 0 | 0.75 to 1.04 | 9.2 |
| US, counts 1 or 3 | 77 | 4172 | 51/51 | 0 | 0.74 to 1.04 | 4.9 |
| US, group_by region | 51 | 2772 | 51/51 | 0 | 0.77 to 1.03 | 4.9 |

Compactness on the world, 40 million: 0 gives 7 holes (3 over land), 1 gives 3 split groups, default 0.75 none. One tile per region: compactness 0.5 gives 11 enclosed tiles (planar 3), 0.8 gives 5 (planar 0).

![world tile_count](fig_world-count.png)
![world tile_count 20 million](fig_world-count20.png)
![world group_by continent](fig_world-group.png)
![US counts](fig_us-count.png)
![US group_by](fig_us-group.png)

Left: input; middle: tiles with the input outline (red); right: globe. Colors are regions (or groups).

## Not covered

`components` other than "separate", the coast term, orientation (PR 4); sphere tilegram document (PR 5); `pre_morph`, `offset`; enclosed tiles with one tile per region and a compactness between 0 and 1.
