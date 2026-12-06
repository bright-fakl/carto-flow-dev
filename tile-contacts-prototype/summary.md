---
title: "Tiles layout: contact scoring prototype"
description: Prototype, not committed to carto-flow. An isolation penalty and a linear gap penalty in the contact descent, compared with the current score on US states, Europe and Africa.
kind: exploration
topic: symbol
project: carto-flow
related: tile-layout-pr, tile-single-assignment-pr
date: 2026-12-03 18:00
inputs: 49 contiguous US states, Europe without Russia and overseas territories, Africa; hexagon lattice; compactness 0.25, 0.5, 1.
status: superseded
closed: 2026-12-06 00:32
---
## Variants

The current score adds 0.5 times the squared hop gap, capped at 9, for each pair of neighbors that does not touch. Prototype: an extra 2 for each region that touches none of its neighbors, and 0.5 times the hop gap, capped at 3.

Means over the nine runs; detached is the total number of regions that touch none of their neighbors.

| variant | mean displacement | max displacement | touching | false contacts | detached |
|---|---|---|---|---|---|
| current | 0.791 | 1.82 | .722 | 33.4 | 4 |
| isolation | 0.797 | 1.88 | .723 | 33.4 | 1 |
| gap cap 4 | 0.787 | 1.84 | .725 | 33.1 | 5 |
| gap linear | 0.794 | 1.92 | .743 | 31.4 | 6 |
| gap flat | 0.801 | 1.96 | .744 | 31.2 | 7 |
| isolation + cap 4 | 0.795 | 1.85 | .725 | 33.2 | 0 |
| isolation + linear (prototype) | 0.802 | 1.90 | .738 | 32.0 | 1 |
| isolation + flat | 0.802 | 1.89 | .739 | 31.8 | 1 |

With isolation + linear, no run touches less or has more false contacts than the current score.

## Figures

Detached regions are outlined in red.

![Compactness 0.25](fig_c025.png)
![Compactness 0.5](fig_c050.png)
![Compactness 1](fig_c100.png)

## Seen in the figures

- Denmark (Europe, c = .5 and 1) and Guinea-Bissau (Africa, c = 1) are attached; Maine stays detached at c = 1.
- California and Arizona sit better at c = .25 and .5.
- Worse placement despite equal or better scores: Italy moves north of Bosnia (Europe, c = .25 and .5); Connecticut, New Jersey and Rhode Island are reordered (states, c = .25); New Hampshire and Vermont swap sides and Alabama moves north of Mississippi (states, c = 1).
- Spain and Portugal still do not touch France at c = .25 and .5.

## Not verified

Grouped input does not use the contact descent. Pre-morph, square lattices, other weights of the isolation penalty and tests were not run. Change in `prototype.patch`; script `variants.py` (run against a source copy with the patch applied).

## Outcome (2026-12-06)

The contact scoring was replaced by the seeded annealing of carto-flow#215.
