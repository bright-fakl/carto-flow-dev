---
title: "Surface tension: further speedups and county maps"
description: Prototype, not part of carto-flow. About 2.5 times faster again with the same borders on five of six maps; county-scale maps run but are slow and do not converge.
kind: exploration
topic: flow
project: carto-flow
related: surface-tension-speed
date: 2026-12-04 15:00
inputs: the six maps at stickiness 1; population-weighted counties of Texas (254) and of nine south-central states (869). 16 cores, one run at a time.
status: led-to
closed: 2026-12-06 00:31
---

figure: compare_1.png — Equal-area South America, Asia, Europe: flow cartogram, previous version, previous version with vertices moved by 0.001 of the mesh spacing, new version.
figure: compare_2.png — Equal-area Africa, population Europe, population US: same columns.
figure: counties_tx.png — Texas counties: flow cartogram, previous version (area errors up to 117%), new version.
figure: counties_big.png — 869 counties: flow cartogram, new version.

Code is in `surface-tension-prototype/v4/`. The exploration was delegated; the six-map run times and metrics of the
new version were re-run and confirmed. The county runs and the rejected options were not re-run.

## Run time

| Map | Second version | Previous version | New version |
|---|---|---|---|
| South America (equal) | 20 s | 7 s | 3 s |
| Africa (equal) | 119 s | 21 s | 7 s |
| Europe (equal) | 104 s | 16 s | 6 s |
| Asia (equal) | 552 s | 44 s | 17 s |
| Europe (population) | 60 s | 9 s | 4 s |
| US (population) | 178 s | 27 s | 12 s |

## What changed

- No change beyond rounding: compiled triangular solves, matrix assembly, energy and gradient; cheaper sparse
  factorization settings; reuse of the fill-reducing ordering.
- Stop rule: a round ends when 95% of vertices moved less than 0.1 of the spacing over 30 accepted steps, unless a
  releasable border near its release length is still shrinking.
- Three fixes: a touching pair that does not move no longer blocks every step; fallback retractions count against the
  budget; a neighbor exchange that undoes an earlier one is refused.

Rejected: uniform coarser spacing and thinned inner borders (releases and compactness changed with resolution),
Gauss-Newton directions, momentum, less frequent factorization, metric weights against coast sliding.

## Results

- Mean compactness within 0.006 of the previous version. Borders lost and created are identical on five maps. Asia
  differs by 3 borders each way; small perturbations of the previous version differ by 6 or 7 there.
- Shape difference from the previous version (mean 1 - IoU per region, 0.01 to 0.035) is of the size that small
  perturbations produce (0.01 to 0.05).
- Area error below 1e-7 except on the US map (5e-4, islands). Overlap at most 2.5e-8.

## County maps

| Map | Regions | Time | Mean compactness, flow / compacted | Largest area error | Borders lost / created |
|---|---|---|---|---|---|
| Texas | 254 | 85 s | 0.23 / 0.44 | 0.1% | 161 / 148 |
| Nine states | 869 | 375 s | 0.28 / 0.56 | 0.1% | 546 / 512 |

- The previous version fails on Texas: after a surgery creates two touching features every step is rejected, and 58
  counties end more than 1% off their area (up to 117%).
- Both runs stop at the 40-round limit, so they are not converged. Thin strips remain between large counties.
- Many neighbor relations change at this scale.
- Time grows faster than linearly with size; clearance and pair search are about a third of it.

## Outcome (2026-12-06)

The method is `compact_coverage` in carto-flow#213, which closes issue 212.
