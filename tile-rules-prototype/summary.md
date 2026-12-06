---
title: "Tiles layout: rule-enforcing prototype"
description: Prototype, not part of carto-flow. A search after the tiles layout enforces essential borders, one piece per landmass and separation of landmasses. Five development maps and North America as an unseen map.
kind: exploration
topic: symbol
project: carto-flow
related: tile-layout-review, tile-single-assignment-pr
date: 2026-12-03 23:30
inputs: US states, Europe, Africa, South America, Asia; North America run once with the code frozen. Hexagon lattice, default settings.
status: superseded
closed: 2026-12-06 00:32
---
## Prototype

Rules, derived from the input map without parameters: borders whose removal separates the neighbor graph must touch; the tiles of one landmass form one piece; tiles of different landmasses do not touch. The search starts from the default result of the tiles layout and uses swaps, relocations and rigid shifts of region blocks. It accepts a move when 100 times the graded rule violation plus the current contact energy drops. Allocation limits are ignored in this step. Contact weights are unchanged.

Broken: essential borders / extra landmass pieces / touching pairs of different landmasses.

| map | layout | broken | touching | false contacts | wrong direction | mean displacement |
|---|---|---|---|---|---|---|
| States | tiles | 0/0/0 | .79 | 30 | .02 | .79 |
| States | tiles + rules | 0/0/0 | .82 | 26 | .02 | .77 |
| States | grid | 0/0/0 | .83 | 14 | .00 | .73 |
| Europe | tiles | 1/1/3 | .77 | 20 | .03 | .60 |
| Europe | tiles + rules | 0/0/0 | .79 | 16 | .04 | .68 |
| Europe | grid | 1/1/1 | .72 | 18 | .11 | 1.14 |
| Africa | tiles | 0/0/1 | .73 | 37 | .05 | .65 |
| Africa | tiles + rules | 0/0/0 | .73 | 36 | .05 | .65 |
| Africa | grid | 0/0/0 | .72 | 29 | .02 | .59 |
| South America | tiles | 0/0/0 | .70 | 7 | .04 | .47 |
| South America | tiles + rules | 0/0/0 | .78 | 4 | .04 | .51 |
| South America | grid | 0/0/0 | .78 | 3 | .04 | .75 |
| Asia | tiles | 2/2/6 | .72 | 35 | .08 | .97 |
| Asia | tiles + rules | 0/0/0 | .75 | 35 | .04 | 1.09 |
| Asia | grid | 5/1/1 | .63 | 28 | .14 | 1.35 |
| North America (unseen) | tiles | 2/2/15 | .75 | 18 | .25 | 1.25 |
| North America (unseen) | tiles + rules | 0/0/0 | .92 | 3 | .42 | 1.84 |
| North America (unseen) | grid | 2/1/9 | .67 | 15 | .25 | 1.44 |

Search time 0 to 4 s.

## Development maps

Rule violations are outlined in red.

![Development maps](fig_dev.png)

## Unseen map

![North America](fig_n-america.png)

All rules hold and the contact scores improve, but the placement is wrong: Panama lies northwest of Costa Rica, Belize and El Salvador lie east of the United States, and the Caribbean islands are scattered, Cuba far to the south. No rule protects direction or limits how far a landmass is pushed. In Asia, Cyprus is pushed far to the northwest for the same reason.

## Not verified

Squares, other compactness values, grouped input, larger maps and run time above about 50 regions.

## Second round: direction rule and push limit

Added rule: neighbors do not point more than 90 degrees away from their true direction. No region may move more than 2 tile steps farther from its centroid than in the starting layout; separation yields when it would need more. Variant "replace": the search starts from the tiles layout without the contact descent. Unseen maps, fixed before the run: congressional districts of New York and California, one tile each. Both are a single landmass.

Broken: borders / landmass pieces / touching foreign pairs / opposite neighbors. Order error: share of all region pairs, neighbors or not, that point more than 90 degrees away from their true direction.

| map | layout | broken | touching | false contacts | order error | mean displacement |
|---|---|---|---|---|---|---|
| New York (unseen) | tiles | 0/0/0/4 | .60 | 28 | .014 | 1.66 |
| New York (unseen) | replace | 0/0/0/0 | .84 | 14 | .000 | 1.70 |
| New York (unseen) | grid | 1/0/0/3 | .84 | 8 | .011 | 1.23 |
| California (unseen) | tiles | 1/0/0/7 | .70 | 36 | .006 | 1.35 |
| California (unseen) | replace | 0/0/0/0 | .69 | 35 | .000 | 1.35 |
| California (unseen) | grid | 0/0/0/6 | .73 | 28 | .007 | 1.24 |
| States | replace | 0/0/0/0 | .80 (.79) | 24 (30) | .000 (.002) | .77 (.79) |
| Europe | replace | 0/0/0/0 | .75 (.77) | 21 (20) | .000 (.003) | .68 (.60) |
| Africa | replace | 0/0/0/0 | .69 (.73) | 37 (37) | .000 (.004) | .57 (.65) |
| South America | replace | 0/0/0/0 | .65 (.70) | 4 (7) | .000 (.013) | .52 (.47) |
| Asia | replace | 0/0/0/0 | .64 (.72) | 39 (35) | .005 (.006) | 1.17 (.97) |
| North America | replace | 0/0/1/0 | 1.00 (.75) | 6 (18) | .072 (.111) | 1.52 (1.25) |

Values in parentheses: tiles layout today. Script `rules2.py`.

![Unseen maps](fig2_unseen.png)
![Development maps](fig2_dev.png)

Remaining: in North America the Caribbean islands are still scattered, and Cyprus (Asia) is still far northwest. Neither unseen map contains islands, so this case has not passed on new data.

## Round 3: chain moves for holes, edge-and-side score

Changes (`rules3.py`, `fill_last.py`):

- Holes count as broken rules. A hole is an enclosed set of empty tiles surrounded by one landmass and not at a large water body of the input.
- Chain move: up to four regions shift one after another into a hole until the vacated tile borders the outside.
- Edge-and-side score (measured, not used by the search): for each region on the input coast or outer border, whether it is on the outside of the layout and faces roughly the same direction. Lower is better.

Two variants: holes as a rule during the whole search (`fig3_1.png`, `fig3_2.png`), and filling holes only after the round-2 search (`fig3_fill_last.png`).

| Map | Holes before/after | Touching, round 2 / filled last | False contacts | Edge-and-side error |
|---|---|---|---|---|
| US states | 1 / 0 | .80 / .80 | 24 / 28 | .27 / .28 |
| Africa | 2 / 0 | .69 / .69 | 37 / 39 | .26 / .29 |
| South America | 1 / 0 | .65 / .65 | 4 / 8 | .12 / .16 |
| Asia | 1 / 0 | .64 / .66 | 39 / 41 | .43 / .44 |

Observations:

- Both variants remove every hole without breaking the other rules.
- As a rule during the whole search, New York and California get worse although they had no holes.
- Filling afterwards leaves them unchanged, but the fills move coastal regions inward: Florida ends up between Alabama and South Carolina, Libya leaves the coast and a notch opens beside Tunisia, Venezuela moves inland. The unfilled maps keep the outline better.
- The edge-and-side error rises for every filled map, so it registers these losses. A fill chosen or rejected by this score has not been tried.
- The score agrees with the visual judgments on Europe, Asia, Florida and China. It does not capture the overall shape of the New York districts.
- The large-water exemption is wrong: it accepts a tile that merely lies near any water body found in the input. In Asia it hides the empty tile between China, Myanmar, Thailand, Laos and the Koreas, next to which Laos and Vietnam touch South Korea.
- New York and California change under the hole rule although their round-2 results have no holes: the round-2 search passes through intermediate states with holes, which the rule rejects (8 and 4 districts end on other tiles).

## Round 4: false-contact cost grows with the input distance

`rules4.py`: cost `0.5 * min(gap, 4)`, gap in tile steps (flat 0.5 before). `rules4b.py`: cost `0.5 * clip(gap, 1, 4)`. Holes are not a rule in either. Figures `fig4_*.png`, `fig4b_*.png`, `fig4_asia_ny.png`.

- First version: near contacts become cheaper, and the search compacts. Asia and North America improve; US states, Africa, South America and New York get worse (South Carolina, Egypt, Venezuela move inland; New York loses touching borders, .84 to .71).
- With the 0.5 minimum: only Asia and New York change. Asia 39 to 31 false contacts, 15 to 10 between regions over one tile apart; New York 14 to 9 and 4 to 1, touching unchanged, edge-and-side error .17 to .28.
- Laos and Vietnam still touch South Korea. Single moves of South Korea, and a shift of both Koreas, remove the contacts and lower the energy, but each breaks one rule (landmasses apart, essential border, or neighbor direction).

## Outcome (2026-12-06)

The rule search was replaced by the seeded annealing of carto-flow#215.
