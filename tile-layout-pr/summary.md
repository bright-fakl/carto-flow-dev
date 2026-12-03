---
pr: 210
title: "Tiles layout: shared allocation and optimal transport assignment"
description: Draft. A new symbol cartogram layout "tiles" for one tile per region, tile_count and group_by, compared with the grid and mosaic layouts on US states, districts by state, Europe and Africa.
kind: pr
topic: symbol
project: carto-flow
url: https://github.com/bright-fakl/carto-flow/pull/210
branch: feat/tiles-layout
base: main
related: tile-layout-unification
date: 2026-12-03 12:00
before: main; grid (one tile per region, energy-based) and mosaic (tile_count and group_by, morph then Hungarian and repair) are separate algorithms
after: feat/tiles-layout (draft); "tiles" is a third layout, grid and mosaic unchanged
inputs: US states (49), 432 congressional districts grouped by state, Europe without Russia and overseas territories (38 regions), Africa; hexagon lattice; tiles at compactness 0.25 and 1, with and without pre-morph; grid and mosaic at their defaults.
---
## Change

A new layout `"tiles"` (`TileLayout`) next to `"grid"` and `"mosaic"`. It covers one tile per region, `tile_count` and `group_by` with one allocation and one assignment:
- Allocation: silhouette per land part, compactness on a geometric scale, components `separate | connected | spaced`, part membership enforced from the original geometries.
- Assignment: capacitated optimal transport with a hull reserve sink (capacity 1 for one tile per region), contiguity-guarded swaps and chain moves for groups, contact descent for single tiles, optional `protect_contacts`, optional pre-morph (off by default).
- Neighbors by shared border length: `geo_utils.find_bordering_pairs`.
- Results do not depend on input row order.

## Comparison

Mean/max displacement in tile steps; touching of truly adjacent pairs (plain/border-weighted); false contacts. Districts: groups split / stray tiles are given where nonzero. Truth for all layouts is `find_bordering_pairs` on the same geometries.

| case | grid | mosaic | tiles c=.25 | tiles c=1 | tiles c=1 pre-morph |
|---|---|---|---|---|---|
| States | 0.73/1.8, 0.83/0.88, 14 | 0.86/1.8, 0.65/0.74, 45 | 0.61/1.2, 0.75/0.82, 36 | 1.48/3.2, 0.73/0.79, 37 | 0.93/2.2, 0.80/0.85, 32 |
| Districts by state | 3.90/9.7, 0.72/0.73, 122, split 37/77 | 2.54/5.0, 0.83/0.87, 25 | 1.56/3.8, 0.81/0.88, 21 | 4.23/7.5, 0.81/0.87, 33, split 1/5 | 2.55/4.6, 0.83/0.90, 25 |
| Europe | 1.14/2.1, 0.72/0.76, 18 | 0.94/3.5, 0.52/0.57, 47 | 0.62/1.5, 0.72/0.77, 21 | 1.04/2.4, 0.66/0.75, 36 | 0.80/2.5, 0.73/0.76, 31 |
| Africa | 0.59/1.8, 0.72/0.74, 29 | 0.82/2.2, 0.51/0.54, 63 | 0.58/1.5, 0.72/0.75, 37 | 0.85/1.9, 0.67/0.69, 50 | 0.78/2.0, 0.69/0.69, 47 |

Runtime: 0.2 to 1.2 s for tiles on ungrouped input, 1.8 to 2.8 s on districts; mosaic on districts 6.8 s.

Figures (one per use case, one panel per layout and variant, fixed colors per region):
- ![States](fig_states.png)
- ![Districts by state](fig_districts.png)
- ![Europe](fig_europe.png)
- ![Africa](fig_africa.png)

## Findings

- On grouped input tiles beats grid (grid splits 37 of 49 states; tiles splits 0, or 1 at c = 1) and matches mosaic at c = .25 and with pre-morph at c = 1 (2.55 against 2.54 mean displacement).
- On ungrouped input tiles beats mosaic on touching and false contacts.
- Against grid on ungrouped input: on Europe tiles at c = .25 has lower displacement (.62 against 1.14), equal touching (.72) and 21 against 18 false contacts. On states grid has more touching (.83 against .75) and fewer false contacts (14 against 36). On Africa touching is equal (.72) with 37 against 29 false contacts.
- At c = 1 mosaic is better on districts without pre-morph (2.54 against 4.23).

## Fixes after the first version

![Before and after](fig_fixes.png)

- Contact descent: pockets are compared on the same tiles before and after a move. Before, leaving a pocket behind scored as an improvement, which detached regions (Tunisia). On states at c = .25 false contacts rise from 30 to 36 and touching drops from .78 to .75; on Africa at c = .25 false contacts rise from 32 to 37.
- `connected` and `spaced`: land parts are placed against the tiles the earlier parts need, and all parts take spare tiles in turn. Europe, `connected`, c = 0: max displacement 15.8 to 2.8 tile steps.
- Europe input no longer contains overseas territories (French Guiana shifted France by about 1.9 tiles and widened the window). The Europe column is not comparable with the first version of this page; the "before" Europe panels above use the old input. The layout now warns about such geometries.
- A false-contact weight of 1.0 improves the mean scores (false contacts 29.6 against 33.4) but detaches Tunisia, Gambia and Lesotho and misorders Maine, so the weight stays at .5. At .6 and .75 the changes are marginal.
- Remaining: Spain and Portugal do not touch France at c = .25; Maine and Denmark touch no true neighbor in some settings.

## Review

A separate critic agent reviewed the first version: full suite, adversarial checks and a rerun of the states comparison. No blockers. Should-fix items addressed afterwards: row-order invariance, repeated repair rounds with a warning when groups remain split, `protect_contacts` result check, allocation order for small parts, size guard, docs scope. The critic could not run the docs build.

## Checks

Full suite 2124 passed, 2 skipped, 4 xfailed; ruff check, ruff format and mypy clean; 34 new tests. Scaling on synthetic grids (before the last fixes): 100 regions 0.5 s, 289 regions 1.0 s, 576 regions 2.8 s, 1024 regions 8.1 s at 450 MB.

## What was not verified

- The critic review ran before the fixes. After them the tiles and adjacency tests and CI cover the change; the scaling numbers were not rerun.

- Docs build (the gallery plugin fails on this machine's clock; nav and links checked by reading).
- Counties and other sizes above about 1000 regions; contiguity at c = 1 is not guaranteed (0 to 2 split groups on some lattice offsets).
- Africa figure was not inspected by the developer; the author did not inspect the figures before the PR was opened.
- Layouts build their own lattice (mosaic calibrates tile size to its tile budget; grid and tiles use the area of one needed tile), so tile steps and pockets differ slightly across layouts. In the districts case grid runs on the 49 states with `tile_count`, mosaic and tiles on the 432 districts with `group_by`; all three are scored per state.
- Pre-morph and numba kernels give small run-to-run differences (critic: some rows differ in the third decimal on rerun).
- Italy's boot, the Nordic row and Iberia's shape are not reproduced in general; the unified layout is untested on South America and Asia.
