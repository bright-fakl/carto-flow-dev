---
title: "Tiles layout: rule-enforcing prototype"
description: Prototype, not part of carto-flow. A search after the tiles layout enforces essential borders, one piece per landmass and separation of landmasses. Five development maps and North America as an unseen map.
kind: investigation
topic: symbol
project: carto-flow
related: tile-layout-review
date: 2026-12-03 22:00
inputs: US states, Europe, Africa, South America, Asia; North America run once with the code frozen. Hexagon lattice, default settings.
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
