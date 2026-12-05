feat: tiles layout uses a supplied adjacency matrix

Base: `feat/tiles-single-assignment` (#215).

The `adjacency` argument of `create_layout` and `create_symbol_cartogram` had no effect on the tiles layout. It now applies with one tile per region.

## Behavior

- Without grouping, the nonzero pairs of the matrix (either direction) replace the neighbors and border weights derived from the geometries. Bridges, graph steps and false contacts follow from the supplied pairs; directions, coasts, land masses and the linear assignment still come from the geometries.
- Values lie between 0 and 1, which all modes of `compute_adjacency` give. A pair weighs `1 + 3 * min(value / 0.25, 1)`, the rule of shared borders, where the value is the larger of its two entries, and 10 when it alone connects two groups of regions. A binary matrix gives every other pair the weight 4.
- With `group_by`, groups are placed as before and keep their tiles. The members of each group then exchange tiles, seeded, to keep supplied pairs in contact within and across groups while staying near their matched tiles.
- With `tile_count` other than 1 everywhere, the matrix is ignored with a warning.
- With `tile_count`, `create_layout` accepts a matrix with one row per region, expanded to one per tile with the tiles of a region as neighbors, or one with one row per tile (as before). This applies to every layout.
- NaN, values outside 0 to 1 and a wrong shape raise `ValueError`. `compute_adjacency` caps its border-share values at 1.
- `LayoutData` gains `user_adjacency`, set by `create_layout`.
- Without a supplied matrix, the layouts are identical to the base branch (47 inputs compared).

`_single.py` is refactored so that both annealing uses share the lattice and pair arrays; the new code is in `_links.py`.

## Effect

| input | supplied pairs touching, without → with matrix |
|---|---|
| US states, 10 links added and 10 removed (mean of 5) | 84.2 → 86.6 of 107 |
| Washington counties, 8 added and 8 removed (mean of 5) | 59.0 → 64.8 of 78 |
| South Carolina counties, 8 added and 8 removed (mean of 5) | 86.0 → 89.8 of 107 |
| US states by division, geometric matrix | 80 → 85 of 109 |
| US states by region, geometric matrix | 81 → 87 of 109 |
| Mid-Atlantic counties by state, geometric matrix | 263 → 286 of 393 |
| Southwest counties by state, geometric matrix | 262 → 282 of 386 |

## Limits

- Pairs far apart in the input stay apart: regions move at most three tiles from the linear assignment, which does not see the matrix.
- Only some added pairs end up touching (2 to 4 of 8 or 10 in the random edits), and many removed pairs still touch, since a removed pair is not pushed apart.
- A link between separate land masses does not merge them; the two regions may or may not be brought into contact.
- The binary matrix of the geography changes the layout and keeps zero to four more borders on four maps. The weighted geometric matrix often reproduces the layout without a matrix, but not always: on US states and Europe it keeps one border fewer.
- Counts or flows have to be scaled to 0 to 1 before they are supplied. On seven maps, full weight from 0.25 and full weight from the median value gave similar totals and differed per map; weights linear up to 1 did worse.
- With `group_by`, some borders that touched before are lost while more are gained, and regions move up to 2.6 tile steps from their matched tile.

## Checks

`make check` clean; 2177 tests passed, 2 skipped, 4 xfailed; mypy clean on Python 3.10. The strict docs build passes locally.

🤖 Generated with [Claude Code](https://claude.com/claude-code)
