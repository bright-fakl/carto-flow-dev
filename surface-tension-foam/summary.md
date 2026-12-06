---
title: "Surface tension, second version: soap-like walls and release of thin arms"
description: Prototype, not part of carto-flow. Explains why shared borders pinched, gives shared borders an adjustable tension, and releases thin arms and slivers without opening holes.
kind: exploration
topic: flow
project: carto-flow
related: surface-tension-prototype
date: 2026-12-03 23:45
inputs: equal-area South America, Asia, Europe and Africa; population-weighted Europe and US states. One set of settings for all maps (s = 0.3, outline weight 30, thinness threshold 0.7, at most 40 rounds).
status: led-to
closed: 2026-12-06 00:31
---

figure: named_cases.png — Named cases: flow cartogram, first version (anchored), second version at stickiness 1. The window of each row is the same in all three columns.
figure: hypothesis.png — Two regions: energy against shared wall length, and solver results for equal and unequal areas.
figure: eq-s-america.png — Equal-area South America. Red dashed: adjacency released; blue: adjacency created.
figure: eq-asia.png — Equal-area Asia.
figure: eq-europe.png — Equal-area Europe.
figure: eq-africa.png — Equal-area Africa.
figure: pop-europe.png — Population-weighted Europe.
figure: pop-us.png — Population-weighted US states.

Code is in `surface-tension-prototype/v2/`. The runs, metrics and the analytic check were produced by a delegated
study and were not re-run. `named_cases.png`, the border lengths and the assessment were added afterwards.

## Why borders pinched

Soap bubbles do not pinch. All films have the same tension, a wall between equal pressures is flat (otherwise a
circular arc), and films meet three at a time at 120 degrees. The first version summed `P^2 / (4 pi T)` over regions,
so a shared border was counted twice and had twice the tension of the coast. For two equal regions the energy is then
lowest at zero wall length; only the minimum arc length stopped the separation. The second version uses one tension on
the outline and `lambda` on shared borders, with stickiness `k = 2 - lambda`. Two equal regions have a wall of
1.09 sqrt(A) at `k = 1` and 0.78 at `k = 0.5`; the solver reproduces both.

## Method

- Coast vertices are pulled toward the original outline curve and may slide along it.
- A shared border shorter than 0.05 sqrt(T) is replaced by a neighbor exchange. A coastal border opens only into open
  sea. A last land connection is protected unless `allow_split` is set.
- Thinness gate: where a region's boundary points a short distance apart (0.25 to 0.5 sqrt(T) along the boundary) are
  much closer than that distance in a straight line (ratio below 0.7), the arm tip is retracted or the border
  released.
- Islands move rigidly and are pushed to a water gap.

## Results

Compactness is `4 pi A / P^2`, mean / worst. Area error is zero except where noted in the defects.

| Map | flow | first version | k=1 | k=0.5 | k=0 | k=1, no gate | Lost / gained at k=1 | Time at k=1 |
|---|---|---|---|---|---|---|---|---|
| South America (equal) | .44/.06 | .59/.11 | .75/.44 | .76/.44 | .72/.40 | .66/.13 | 7/4 | 37 s |
| Asia (equal) | .35/.02 | .53/.03 | .62/.07 | .64/.07 | .64/.07 | .58/.06 | 10/10 | 385 s |
| Europe (equal) | .44/.07 | .59/.11 | .65/.13 | .66/.13 | .67/.13 | .61/.13 | 4/2 | 189 s |
| Africa (equal) | .43/.07 | .61/.09 | .69/.10 | .70/.11 | .71/.11 | .65/.09 | 5/5 | 147 s |
| Europe (population) | .43/.05 | .62/.07 | .68/.09 | .70/.09 | .70/.09 | .65/.09 | 3/1 | 121 s |
| US (population) | .31/.05 | .57/.15 | .60/.13 | .62/.14 | .63/.14 | .58/.13 | 3/2 | 159 s |

Shared border length in units of the mean region size:

| Border | flow | first version | k=1 | k=0.5 | k=0 |
|---|---|---|---|---|---|
| Denmark-Germany (equal) | 0.40 | 0.19 | 0.27 | 0.21 | 0.12 |
| Denmark-Germany (population) | 0.37 | 0.27 | 0.36 | 0.31 | 0.22 |
| Morocco-Algeria (equal) | 1.41 | 0.71 | 0.80 | 0.79 | 0.76 |
| France-Italy (equal) | 0.58 | 0.10 | released | released | released |

## Assessment

- Pinching is explained and controllable: lower stickiness shortens the Denmark-Germany border steadily.
- Brazil is the clear success. It becomes compact, walls are flat, and no hole opens at a released border.
- Stickiness has little effect on which borders are released or on compactness. The thinness gate decides the
  releases: without it, almost no adjacency changes and the slivers remain.
- The gate looks only at the cartogram shape, so it also removes real features. France-Italy is released at every
  stickiness on the equal-area map, and North Carolina loses its borders with Tennessee and Georgia on the US map while
  South Carolina gains one with Virginia.
- China and India improve little. India stays thin and gains borders with Afghanistan and Tajikistan.
- The goal that regions separate into circles only at extreme stickiness is not demonstrated: they do not separate
  even at `k = 0` with a weak coast anchor.

## Defects

- US states: 1 to 5 holes (first version: 4). The delegated study attributes them to mesh resampling closing bay
  mouths. Overlap 4e-7 on US at k=1 (island push not converged).
- Arms grow back after retraction; several runs stop at the 40-round cap.
- Area error 3.8% on population Europe without the gate and 3.6% on Africa at s = 0.7, outline weight 1.
- Asia runs used island placement from before a fix (4 islands).
- South Africa remains a ring around Lesotho.
- Run time is 2 to 4 times that of the first version. The sparse solve and the faster clearance search were not done.

## Possible next step

Judge thinness against the original geometry: retract only arms that the cartogram made much thinner than they were,
and keep borders that were long on the input map. Let the user-facing release setting drive the gate threshold, and
keep contact tension for border length. Neither has been tried.

## Outcome (2026-12-06)

The method is `compact_coverage` in carto-flow#213, which closes issue 212.
