---
title: "Surface tension: run time"
description: Prototype, not part of carto-flow. The surface tension pass made about 3 to 12 times faster; two of six maps release a few borders differently.
kind: exploration
topic: flow
project: carto-flow
related: surface-tension-foam, compaction
date: 2026-12-04 12:00
inputs: the six maps of the second version at stickiness 1, plus stickiness 0.5 and 0 on three of them. 16 cores, default thread settings.
status: led-to
closed: 2026-12-06 00:31
---

figure: compare_1.png — Equal-area South America, Asia, Europe: flow cartogram, second version, faster version.
figure: compare_2.png — Equal-area Africa, population Europe, population US: flow cartogram, second version, faster version.

Code is in `surface-tension-prototype/v3/` (`st3.py`, `kernels.py`, `bench.py`).

## Run time

Seconds at stickiness 1, both versions measured the same way, one run at a time.

| Map | Second version | Faster version | Factor |
|---|---|---|---|
| South America (equal) | 20 s | 7 s | 3 |
| Africa (equal) | 119 s | 21 s | 6 |
| Europe (equal) | 104 s | 16 s | 7 |
| Asia (equal) | 552 s | 44 s | 12 |
| Europe (population) | 60 s | 9 s | 6 |
| US (population) | 178 s | 27 s | 7 |

The second version's times vary strongly between runs (earlier measurements: 37, 147, 189, 385, 121 and 159 s),
because its dense linear algebra competes for threads.

The flow cartogram itself takes about 0.1 to 1.4 s.

## Changes

| Change | Effect on results |
|---|---|
| Compiled (numba, serial) kernels for clearance, step safety and polygon areas; duplicate and irrelevant point-segment pairs removed | None |
| Nearest outline segment of each coast vertex taken from cached candidates | None |
| Descent direction and area correction from one sparse saddle-point factorization, replacing one solve per region part and a dense inverse. Dense multithreaded linear algebra on small matrices was a large cost | Rounding only |
| Area correction tolerance 1e-7 (was 1e-9) | Negligible |
| Area ramp damps only the vertices of an unsafe step; before, one tight spot rejected the whole step, up to 1,000 times | Different path |
| A step is tested before the area correction as well as after it | Different path |
| Island placement builds unions only where there is a conflict | Negligible |

An earlier stopping rule was tried and rejected: it saved at most a few seconds.

## Results

- Mean compactness is within 0.01 of the second version on all six maps. Area errors are below 1e-7 except on the US
  map (about 0.1%, as before, from islands), and overlaps stay below 5e-7 of the total area.
- South America, Africa, population Europe and US: the same borders are released and created.
- Equal-area Europe: France-Germany and Switzerland-Germany are now released as well, because Luxembourg reaches
  Austria and Switzerland. France-Germany is only a thin strip in the flow cartogram, and the second version released
  it at stickiness 0.2.
- Equal-area Asia: 14 borders lost and 13 gained (second version: 10 and 10), mostly around China.
- Border lengths still follow stickiness: Denmark-Germany and Morocco-Algeria agree with the second version to
  within 0.005 of the mean region size at stickiness 1, 0.5 and 0.

## Remaining cost

About three quarters of the time is in the sparse factorizations and solves, spread over 1,500 to 4,300 iterations.
Further speed would need fewer iterations (a better optimizer or a coarse-to-fine mesh), which changes results.
Not measured: maps with many more regions, such as US counties.

## Outcome (2026-12-06)

The method is `compact_coverage` in carto-flow#213, which closes issue 212.
