---
title: "Tiles layout: supplied adjacency matrix"
description: On top of 215. The tiles layout uses a user-supplied adjacency matrix with one tile per region, and arranges the members of group_by groups by it; effect on touching pairs, side effects and figures.
kind: pr
pr: 216
url: https://github.com/bright-fakl/carto-flow/pull/216
topic: symbol
project: carto-flow
branch: feat/tiles-adjacency
base: feat/tiles-single-assignment
related: tile-single-assignment-pr
date: 2026-12-05 18:00
before: feat/tiles-single-assignment (215, draft), f39f64a; the adjacency argument has no effect on the tiles layout
after: feat/tiles-adjacency, 148fc94
inputs: US states, Washington and South Carolina counties, Europe (one tile per region, with and without edited links); US states by division and by region, New England, Mid-Atlantic and Southwest counties by state (group_by); 38 to 150 regions, hexagon lattice.
---
## Change

- `create_layout` marks a supplied matrix (`LayoutData.user_adjacency`). Without one, tiles and warnings are identical to 215 on the 47 harness inputs with at most 250 regions (`identity.py`). The numbers and figures are from 8723a1a.
- One tile per region: the nonzero pairs (either direction) replace the geometry-derived neighbors and border weights. Bridges, graph steps, false contacts and the moves next to a neighbor follow from them. The linear assignment, directions, coasts and land masses still come from the geometry.
- `group_by`: groups are placed as before. The members of each group then exchange tiles by the same annealing kernel, with the lost-border weights plus the squared distance in tile steps from the matched tile. Every group keeps its tiles.
- `tile_count` other than 1 everywhere: warning, matrix ignored. With `tile_count`, `create_layout` accepts a matrix with one row per region (expanded to one per tile, the tiles of a region being neighbors) or one per tile.
- A wrong shape, NaN and values outside 0 to 1 (off the diagonal) raise `ValueError`. `compute_adjacency` now caps its border-share values at 1 (a border measured along one region can exceed the other's outline by rounding).

Weight of a pair: `1 + 3 * min(value / 0.25, 1)`, value = larger of the two entries, the rule of shared borders; 10 for a pair that alone connects two groups of regions.

## Weight rule

216 first used `value / median` over all pairs, for matrices of any scale. It is replaced: values must lie between 0 and 1, and one pair's weight no longer depends on the others. Counts or flows have to be scaled first.

Borders touching (and false contacts), totals over states, Europe, Africa, Washington, South Carolina, New York and California counties (`checks.txt`):

| matrix | full from 0.25 (used) | median | linear up to 1 |
|---|---|---|---|
| none | 525 (140) | | |
| binary | 543 (126) | | |
| geometric weighted | 523 (147) | 526 (143) | 508 (159) |
| geometric area-weighted | 533 (136) | 529 (136) | 517 (148) |

- Full from 0.25 and median are equal within seed noise in total and differ per map: Europe weighted 54 against 57, states area-weighted 95 against 92, Africa area-weighted 86 against 89.
- Linear up to 1 is worse than both.
- With the weighted matrix and full from 0.25 the layout is identical to the one without a matrix on Africa, Washington, New York and California, and 98 % the same on South Carolina: that matrix holds the shares of the geometric borders.

![Europe, weighted matrix](fig_europe__rule.png)
![states, area-weighted matrix](fig_states__rule.png)
![Africa, area-weighted matrix](fig_africa__rule.png)

## One tile per region, matrix equal to the geography

Bordering pairs that touch; false = touching pairs that do not border.

| input | no matrix | binary matrix of the bordering pairs | geometric binary | geometric weighted |
|---|---|---|---|---|
| states | 91/107, false 18 | 91, false 22 | 95, false 19 | 90, false 24 |
| Washington counties | 65/78, false 18 | 66, false 17 | 66, false 17 | 65, false 18 |
| South Carolina counties | 91/107, false 18 | 93, false 16 | 95, false 15 | 91, false 18 |
| Europe | 55/71, false 16 | 57, false 13 | 57, false 13 | 54, false 16 |

A binary matrix gives all pairs the weight 4 and keeps zero to four more borders. The weighted matrix keeps one fewer to none more. Over six sets of annealing seeds the states keep 89 to 91 without a matrix and 91 to 95 with the binary one.

On the 11 reference maps (`refs.txt`):

| | no matrix | binary | weighted |
|---|---|---|---|
| boxed-in coasts / wrong side open / peninsula tips lost | 6 / 12 / 11 | 5 / 8 / 10 | 9 / 13 / 13 |
| neighbor pairs touching (mean share) | .829 | .835 | .826 |
| false contacts | 169 | 165 | 177 |
| within one tile of the 10 references (mean) | .937 | .936 | .948 |
| contact overlap with the references (mean) | .61 | .59 | .62 |

Totals are close, single maps differ: on US states the weighted matrix gave worse coasts (boxed / wrong side / tips 2 / 3 / 1 without, 4 / 4 / 3 weighted).

## One tile per region, edited links

Random edits: k added pairs of regions two borders apart and k removed borders (k = 10 for states, 8 for counties), means of five seeds. The second column compares the same supplied pairs without and with the matrix; the last three isolate the edits, against the unedited binary matrix.

| input, edit | supplied pairs touching, no matrix → matrix | added touching | removed touching | unchanged borders touching |
|---|---|---|---|---|
| states +10 −10 | 84.2 → 86.6 of 107 | 1.6 → 3.6 of 10 | 8.2 → 7.2 of 10 | 82.8 → 83.0 of 97 |
| states +10 | 92.2 → 95.8 of 117 | 1.6 → 3.2 | | 91.0 → 92.6 of 107 |
| states −10 | 83.0 → 83.8 of 97 | | 8.2 → 6.6 | 82.8 → 83.8 of 97 |
| Washington +8 −8 | 59.0 → 64.8 of 78 | 0.8 → 3.8 of 8 | 7.2 → 5.0 of 8 | 58.8 → 61.0 of 70 |
| Washington +8 | 66.0 → 68.8 of 86 | 0.8 → 2.6 | | 66.0 → 66.2 of 78 |
| Washington −8 | 58.0 → 59.4 of 70 | | 7.2 → 6.0 | 58.8 → 59.4 of 70 |
| South Carolina +8 −8 | 86.0 → 89.8 of 107 | 1.2 → 2.6 of 8 | 6.4 → 4.8 of 8 | 86.6 → 87.2 of 99 |
| South Carolina +8 | 92.0 → 95.2 of 115 | 1.2 → 2.8 | | 93.0 → 92.4 of 107 |
| South Carolina −8 | 85.0 → 87.6 of 99 | | 6.4 → 5.6 | 86.6 → 87.6 of 99 |

- Most added pairs stay apart: 2 to 4 of 8 or 10 touch.
- Most removed pairs still touch: geography keeps them together and touching costs nothing.
- Seed noise: over six sets of annealing seeds the borders touching were 89 to 91 (states, no matrix), 91 to 95 (states, binary), 63 to 65 and 66 to 67 (Washington), 89 to 91 and 93 to 95 (South Carolina). Differences of 2 to 4 pairs are within it.

Named edits on states (6 added, 5 removed): supplied pairs 89 → 92 of 108; added 1 → 2 of 6 and removed 3 → 1 of 5 touching.

![states, named edits](fig_states__hand-edits.png)
![states, random edits](fig_states__random-edits.png)
![states, geometric matrices](fig_states__geometric.png)
![Washington counties](fig_co-Washington__random-edits.png)
![South Carolina counties](fig_co-SouthCarolina__random-edits.png)

### Distant pairs

California to New York, Washington to Florida and Texas to Maine, singly or together: none touch. Regions move at most three tiles from the linear assignment, which does not see the matrix. The extra pair still changes the sequence of annealing moves, so about half of the regions change tile; the borders kept (92 to 95) stay within the seed range.

### Links between separate land masses (Europe)

| added link | tile steps between the two, without → with | regions that change tile |
|---|---|---|
| United Kingdom to France | 3 → 3 | 0 |
| Denmark to Sweden | 2 → 1 (touch) | 3 |
| Iceland to Norway | 4 → 1 (touch) | 24 |
| Iceland to United Kingdom | 4 → 1 (touch) | 21 |

A link does not merge land masses. Each is still placed by its own position and kept in one piece; the linked regions may touch without the penalty between land masses, and the link weighs 10 here because it is the only connection. Whether they touch depends on the other terms: United Kingdom and France do not, although the three-tile range allows it. With all three links, two touch and a region moves up to 2.6 tile steps.

![Europe](fig_europe__sea-links.png)

## group_by

Matrix = geometric matrix of the input. Every group keeps exactly the same tiles; no group splits and no holes appear.

| input (regions, groups) | supplied pairs touching, binary | weighted | bordering pairs touching: none / binary of bordering pairs | false contacts, none → geometric binary | regions moved (binary) | largest move, tile steps |
|---|---|---|---|---|---|---|
| states by division (49, 9) | 80 → 85 of 109 | 80 → 84 | 79 / 84 of 107 | 38 → 33 | 9 | 1.0 |
| states by region (49, 4) | 81 → 87 of 109 | 81 → 87 | 80 / 86 of 107 | 38 → 32 | 12 | 1.0 |
| New England counties (67, 6) | 108 → 114 of 151 | 108 → 111 | 106 / 110 of 149 | 60 → 54 | 10 | 1.7 |
| Mid-Atlantic counties (150, 3) | 263 → 286 of 393 | 263 → 281 | 259 / 284 of 384 | 143 → 121 | 44 | 2.6 |
| Southwest counties (141, 4) | 262 → 282 of 386 | 262 → 279 | 253 / 277 of 369 | 125 → 101 | 43 | 1.7 |

Within and across groups, geometric binary: division 53 → 54 of 63 and 27 → 31 of 46; region 70 → 72 of 86 and 11 → 15 of 23; New England 90 → 93 of 114 and 18 → 21 of 37; Mid-Atlantic 259 → 280 of 355 and 4 → 6 of 38; Southwest 242 → 258 of 347 and 20 → 24 of 39.

- Cross-group pairs gain little where the groups' tiles do not touch (Mid-Atlantic 6 of 38).
- Totals are net: borders that touched before are also lost (regions: 10 gained, 4 lost; Mid-Atlantic binary: 40 gained, 18 lost). In the region grouping DC stops touching Virginia.
- Regions move away from their matched tile, up to 2.6 tile steps.
- Eight pairs added within divisions (regions two borders apart): 3 touch before and after, layout unchanged.

![divisions](fig_divisions.png)
![regions](fig_regions.png)
![New England](fig_group-newengland.png)
![Mid-Atlantic](fig_group-midatlantic.png)
![Southwest](fig_group-southwest.png)

## Run time

One tile per region: as without a matrix (states 2 to 3 s, counties about 1 s). `group_by`: the arrangement adds up to about 1.4 s (Mid-Atlantic 0.2 s to 1.2-1.5 s).

## Limits

- Distant pairs have no effect.
- A removed pair is not pushed apart.
- Values must lie between 0 and 1.
- Every nonzero entry is a pair. Dense matrices were not tested.
- The weighted geometric matrix reproduces the layout without a matrix on some maps only; the binary one changes it.
- Annealing settings and other weights are those of 215.
- `group_by`: false contacts are not penalized in the arrangement.

## Checks

`make check` clean; 2177 tests passed, 2 skipped, 4 xfailed; mypy clean on Python 3.10. Without a supplied matrix the 47 compared inputs give the same tiles as 215. The first CI docs check failed on a cross-reference to `compute_adjacency`, removed in 148fc94; the strict docs build then passed locally.

Scripts: `lib.py`, `measure.py` (`measures.txt`, `measures.json`, `runs.pkl`), `figs.py`, `checks.py` (`checks.txt`), `identity.py`, `refrun.py` (`refs.txt`). PR description draft: `pr_body.md`.
