---
pr: 211
title: "Tiles layout: hole limit and anchors"
description: Draft. Two options of TileLayout, off by default. max_hole_tiles fills holes; anchors sets the position of selected regions or groups. Compared with the options off on US states, districts by state, Europe and Africa.
kind: pr
topic: symbol
project: carto-flow
url: https://github.com/bright-fakl/carto-flow/pull/211
branch: feat/tiles-constraints
base: feat/tiles-layout
related: tile-layout-pr
date: 2026-12-02 12:00
before: TileLayout without the options (feat/tiles-layout)
after: TileLayout with max_hole_tiles or anchors
inputs: 49 contiguous US states, all 52 states and territories (inset example), 432 congressional districts grouped by state, Europe without Russia, Africa.
---
## Change

- `max_hole_tiles=N`: holes (unused tiles enclosed by used tiles) of more than `N` tiles are filled. Tile counts are unchanged. The tiles of a hole become usable and get a cost on being left unused, the assignment is solved again, and the contact descent rejects moves that create a larger hole.
- `anchors={label: (x, y) | {"relative_to": label, "offset": (dx, dy)}}`: a region of one tile is fixed to the nearest lattice tile; a region or group of more tiles has its geometry moved to the position. The lattice window grows on opposite sides to hold outside anchors, so the original tiles keep their positions. `compactness` refers to the original window.
- `TileMetrics.n_holes` and `n_hole_tiles`.

With both options at their default, tile positions and source regions are identical to the base branch in 24 of 24 cases (states, districts, Europe, Africa; compactness 0.25, 0.75, 1; with and without pre-morph).

## Hole limit

`max_hole_tiles=0` over hexagon and square lattices, three `components` modes, compactness 0, 0.25 and 0.5, with and without pre-morph: 36 configurations per input, 144 in total.

| input | configurations with holes before | with holes after |
|---|---|---|
| States | 18 | 0 |
| Districts by state | 6 | 0 |
| Europe | 2 | 0 |
| Africa | 10 | 0 |

Change over the 36 configurations that had holes (after minus before). All keep exact tile counts and have no split group.

| measure | mean | range |
|---|---|---|
| mean displacement (tile steps) | +0.004 | -0.05 to +0.05 |
| max displacement (tile steps) | +0.03 | 0 to +0.30 |
| share of true neighbors touching | -0.002 | -0.019 to +0.014 |
| false contacts | +1.7 | 0 to +4 |
| runtime (s), 0.93 before | +0.11 | -0.18 to +0.68 |

Figures, up to three configurations per input with the most hole tiles; holes are outlined in red.

![States](fig_holes_states.png)
![Districts by state](fig_holes_districts.png)
![Europe](fig_holes_europe.png)
![Africa](fig_holes_africa.png)

## Anchors

Hexagon lattice, compactness 0.5. Anchored regions are outlined in red. Mean displacement is measured from the input geometries, so it includes the requested move.

![Insets](fig_anchors_states.png)
![Other examples](fig_anchors_other.png)

| example | mean displacement | touching | false contacts | split groups | hole tiles |
|---|---|---|---|---|---|
| Alaska and Hawaii insets | 0.69 to 1.25 | .79 to .80 | 26 to 25 | 0 to 0 | 1 to 1 |
| the same, pre-morph | 0.96 to 1.25 | .81 to .79 | 24 to 31 | 0 to 0 | 0 to 0 |
| Africa, Madagascar 2 steps east | 0.59 to 0.64 | .72 to .74 | 31 to 31 | 0 to 0 | 1 to 2 |
| Europe, Iceland 3 steps east, 1 south | 0.67 to 0.84 | .77 to .68 | 18 to 19 | 0 to 0 | 0 to 0 |
| States, Florida 2 steps east | 0.71 to 0.66 | .77 to .71 | 33 to 35 | 0 to 0 | 0 to 0 |
| Districts, Florida group 4 steps east | 1.64 to 1.75 | .79 to .79 | 24 to 25 | 0 to 1 | 0 to 3 |
| the same, pre-morph | 2.36 to 2.37 | .84 to .84 | 25 to 26 | 0 to 0 | 0 to 0 |

## Limits

- An anchor changes the placement of other regions, also far from it. In the Europe example Spain and Portugal separate from France, and the share of touching neighbors falls from .77 to .68.
- Moving a group far from its neighbors can split a group. Districts with the Florida group moved east, without pre-morph: one split group at 4 and 6 steps at compactness 0.5, none at 1 to 3 steps, and none at 4 and 6 steps at compactness 0.25 or 0.75. The layout warns.
- `max_hole_tiles=0` fills the holes of those runs but does not remove the split.
- A region anchored away from its neighbors leaves unused tiles between them. The anchor takes precedence over contact.

## Checks

Tiles tests: 55 passed. ruff and mypy (tiles package) clean.

Reproduce with `compare.py` (`holes`, `anchors`, `defaults OUT.json`); tables in `holes.csv` and `anchors.csv`.
