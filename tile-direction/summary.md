---
title: "Tiles layout: scoring the direction between neighbors"
description: Graded direction penalty for touching neighbors in place of the 90-degree cut-off; variants, measures and before/after figures. Local branch, not yet part of a pull request.
kind: exploration
topic: symbol
project: carto-flow
related: tile-single-assignment-pr, tile-quality
date: 2026-12-05 18:00
before: carto-flow#215; touching neighbors are free below 90 degrees from the centroid direction and lost above
after: local branch feat/tiles-direction; free up to half the angle between tile directions (30 degrees on hexagons), then growing with the cosine, lost from 120 degrees
inputs: 11 single-tile maps used during design (8 with hand-drawn references), 22 further district and county maps; hexagon lattice.
---
## Where direction stood

Over all neighbor pairs, 1.2% are more than 90 degrees off in the hand-drawn maps and 0.5% in 215; the mean angle between touching neighbors is 29 degrees in both. There was no systematic gap to the references.

## Variants

Design maps / unseen maps. Over 60: share of touching neighbor pairs more than 60 degrees off. Order: an added cost for reversed direction, touching or not.

| variant | touching pairs | mean angle | over 60 | within one tile of references | shared contacts |
|---|---|---|---|---|---|
| free below 90 (215) | .816 / .855 | 28.9 / 24.4 | .093 / .055 | .929 | .606 |
| free below 75 | .802 / .851 | 26.6 / 24.0 | .056 / .043 | .935 | .606 |
| graded 30 to 90 | .794 / .836 | 24.4 / 22.0 | .037 / .019 | .917 | .618 |
| graded 30 to 120 (chosen) | .802 / .842 | 25.6 / 22.5 | .055 / .038 | .937 | .620 |
| below 90, order .5 | .810 / .853 | 29.1 / 24.5 | .097 / .058 | .931 | .606 |
| graded 30 to 90, order .5 | .791 / .832 | 23.5 / 21.5 | .029 / .016 | .927 | .630 |
| graded 30 to 120, order .5 | .800 / .843 | 25.1 / 22.6 | .050 / .037 | .935 | .615 |

The order term did not help by itself. Graded 30 to 90 gives the best angles but fewer touching pairs and less agreement with the references; with the order term it also leaves two holes. Differences of about .01 in agreement with the references are small. The variant was chosen on these totals, which include the unseen maps.

## Effect of the chosen variant

- Error rates unchanged: one region cut off (East Timor), one lone region on 33 maps, no holes; grouped and multi-tile results unchanged.
- Neighbor pairs touching 83.6% to 82.2%.
- Reference maps, totals over 11 maps: coastal regions without an open side 8 to 7, open side wrong 15 to 12, peninsula tips lost 20 to 10.
- Run time on 33 maps 28 s to 33 s; 432 regions 23 s to 29 s. Stability across seeds unchanged (31 of 35 maps identical).

## Figures

![states](fig_states.png)
![europe](fig_europe.png)
![africa](fig_africa.png)
![south america](fig_s-america.png)
![asia](fig_asia.png)
![north america](fig_n-america.png)
![new york](fig_ny.png)
![california](fig_ca.png)
![texas](fig_tx.png)
![florida](fig_fl.png)
![pennsylvania](fig_pa.png)

## Visible problems

- US states: DC sits between Virginia and North Carolina, so those two no longer touch.
- Asia: less agreement with the reference (.87 to .81 within one tile).

## Checks

`make check` clean; 2142 tests passed, 2 skipped, 4 xfailed. Docs build not run locally.

Scripts: `../tile-quality/direction.py` and `variants.py`; `run_new.py`, `cmp_new.py` (from the 210 checkout), `figs.py`; values in `measures.txt` and `measures_step.txt`.
