---
title: "Hand-drawn reference tile maps compared with the prototypes"
description: Ten user-drawn tile maps against the tiles layout and study prototypes; neither prototype objective ranks the references above algorithm layouts.
kind: exploration
topic: symbol
project: carto-flow
related: tile-single-assignment-pr
date: 2026-12-04 16:30
status: led-to
closed: 2026-12-06 00:31
---
# Hand-drawn reference tile maps compared with the prototypes

Inputs: 10 maps drawn in the tile editor (8 scenarios; two each for Africa and Europe), copied to `refs/`.
Scripts: `common_ref.py`, `score.py`, `analyze.py`, `figs.py`, `tips.py`. Nothing in carto-flow changed.
All references were started from the rule-search (round 2) layout, which biases closeness toward it.

## Closeness to the references (mean over 10)

| layout | within one tile | contact overlap |
|---|---|---|
| tiles layout today | 0.90 | 0.55 |
| rule search | 0.91 | 0.59 |
| (b) original map + coast | 0.94 | 0.58 |
| (c) smoothed morph + coast | 0.94 | 0.60 |
| local1 | 0.94 | 0.61 |
| second reference vs first (Africa, Europe) | 0.98 to 1.00 | 0.64 to 0.65 |

## Objectives

- Objective of (b) scores the reference worse than at least one algorithm layout on all 8 scenarios.
- For 7 of 10 references one algorithm layout is at least as good on every term of that objective
  (tolerance 0.5), so no reweighting of the terms can rank the reference higher.
- Rule-search objective: 6 of 10 beaten on every term; three more are ahead on one minor term only.

## Candidate missing terms, both negative

- Contacts between non-neighbors across water: references do not have fewer than the algorithm layouts.
- Peninsula term (tiles in front of a tip region stay empty, weight 1.5 and 3, 11 maps): references lose
  fewer tips (13 in total against 19 for (b)), but the term did not close the gap: Asia 8 to 7,
  Africa 1 to 3 at weight 3, rule violations appear on Asia and Africa.

## Visible differences (figures `fig_<map>.png`)

- North America: references keep the Caribbean as one compact cluster whose islands touch; the algorithms
  keep landmasses apart and scatter them.
- Asia: a notch for the Caspian Sea; no coastal region enclosed.
- Africa: flat southern end, Lesotho not hanging below South Africa.
- New York: Long Island ends pointing east.

## Outcome (2026-12-06)

The hand-drawn references served as the check of the layouts of carto-flow#215.
