---
title: Making ElasticBoundary.strength linear, a transform (A) against a share of mismatch removed (B)
description: A transform of the value is near linear only in weighted runs; stopping at a share p of the input area mismatch is linear on all data tested, and changes what unweighted runs do.
kind: study
status: led-to
topic: voronoi
project: carto-flow
date: 2026-12-25
issue: 438
branch: fix/voronoi-elastic-spikes (local, not pushed); A and B are uncommitted prototype scripts
base: main
inputs: bundled US states, countries of Africa and Europe, a 7 x 7 grid; weighted and unweighted
related: voronoi-elastic-fix, voronoi-elastic-spikes, voronoi-elastic-share
closed: 2026-12-26 18:20
---

## Measure

The input regions are carried along with the boundary flow. With `a_i` the area of carried region `i` and
`w_i` its weight (1 in an unweighted run), the mismatch is `D = 0.5 * sum |a_i / sum a - w_i / sum w|`:
the share of the map area that belongs to the wrong region. "Removed" is `1 - D / D0`, with `D0` the value
of the input. "Moved" is the area that changes sides between the initial and the final boundary. The
measure does not apply to the unweighted grid, where `D0 = 0`.

## Options

- **A1.** `internal = -0.17 * ln(1 - p * (1 - exp(-1 / 0.17)))`, fitted to the area moved on the unweighted
  US states.
- **A2.** `internal = -ln(1 - 0.95 p) / 50`, from the algorithm: the velocity solves `div v = D-density`,
  so one step of size `s` multiplies the remaining mismatch by about `1 - s`, and the decaying steps add up
  to `50 s`. The removed share is then `1 - exp(-50 s)`, up to a noise floor near 95 %.
- **B.** The density of the input regions drives the boundary in weighted and unweighted runs. No decay,
  fixed step 0.05. The boundary stops when the removed share reaches `p`, or when `D` has not improved for
  20 iterations.

## Results

![Removed share and area moved against p](strength-curves.png)

Removed share in % at p = 0.1, 0.3, 0.5, 0.7, 0.9, 1.0, 200 iterations, resolution 300:

| Data | A1 | A2 | B |
|---|---|---|---|
| US weighted | 48, 90, 95, 95, 95, (not run) | 5, 18, 35, 56, 78, 90 | 11, 31, 52, 71, 90, 95 |
| Africa weighted | 48, 90, 95, 95, 95, 92 | 5, 18, 36, 57, 79, 90 | 11, 31, 51, 70, 90, 96 |
| Europe weighted | 41, 91, 94, 95, 94, (not run) | 3, 13, 28, 51, 77, 91 | 12, 33, 51, 71, 90, 94 |
| Grid weighted | 53, 94, 98, 97, 97, 97 | 7, 22, 40, 61, 82, 94 | 10, 33, 50, 71, 90, 98 |
| US unweighted | 8, 16, 14, 11, 3, -17 | 1, 3, 6, 9, 12, 16 | 11, 31, 52, 71, 89, 89 |
| Africa unweighted | 1, 2, 3, 5, 11, -9 | 0, 0, 1, 1, 1, 2 | 11, 32, 52, 71, 90, 93 |
| Europe unweighted | 2, 3, 8, 6, 8, 10 | 0, 1, 1, 2, 2, 3 | 11, 32, 51, 71, 90, 94 |

**Is strength then linear?**

- **B: yes** in the removed share, by construction, up to the noise floor. The area moved is close to
  linear too: at p = 0.5 it is 53 to 69 % of its value at p = 1.
- **A2: weighted runs only.** Monotone and the same shape on all data, but below the diagonal by up to
  about 20 points, because a large mismatch relaxes more slowly than the linear estimate. It does nothing
  useful in unweighted runs: the values are too small to move the cell-driven boundary (13 % at most).
- **A1: no.** The constant 0.17 does not carry over. Weighted runs are saturated from p = 0.3. In
  unweighted runs the area moved is near linear for the US states and Europe (59 % and 51 % of the full
  value at p = 0.5), not for Africa (25 %), and the removed share does not follow p at all.

**Why unweighted runs differ.** Today their boundary is driven by the areas of the Voronoi cells. Lloyd
relaxation equalizes those without any boundary movement (cell mismatch 0.26 to 0.007 on the US states
with a rigid boundary), so there is no mismatch for `strength` to remove, and the outline movement has
little to do with the input areas: 30 % of the US map changes sides while the input mismatch falls by 4 %.
A variant of B that stops on the cell mismatch was tried and does not work for the same reason.

**What today's default (0.3) maps to.** Weighted runs: p = 1; it removes 94 to 97 % and gives nearly the
outline of A2 or B at p = 1. Unweighted runs: no equivalent. By area moved alone it is near B at p = 0.9 on
the US states and p = 0.5 on Africa and Europe, but B at those values removes far more mismatch.

**Iteration count, resolution, step (B).** The area moved at a given p is the same at 200 to 800
iterations, steps 0.02, 0.05 and 0.2, and resolutions 150, 300 and 600. Iterations needed at step 0.05:
about 20 for p = 0.5 and 50 to 90 for p = 0.9; up to 290 on Europe at resolution 150. With fewer
iterations than needed the share is not reached.

**Does B replace the 2 % decay?** Yes below the noise floor: the stop bounds the deformation. The floor is
88 to 98 %, lower for unweighted runs on the US states and at resolution 150. Near p = 1 a second rule is
needed; the prototype uses "no improvement for 20 iterations", again a chosen number. Mapping p = 1 to a
removed share of 0.85 would put every tested case below its floor, but the floor depends on the data.
Without any stop the outline slowly roughens (Africa: length 1.04 x at iteration 164, 1.20 x at 800).

**Are the spikes of issue 438 still fixed?** Yes for A2 and B: no exception, the farthest point is at most
11 % of the map width (intended deformation), and the outline length at most 1.17 x the input.

## Figures

Red is the input outline. The second column is the committed fix with the default strength.

![B, unweighted](b-unweighted.png)

![B, weighted](b-weighted.png)

![A2, weighted](a2-weighted.png)

![A1, unweighted](a1-unweighted.png)

## A defect of the committed fix

Weighted runs with a large `strength` are far slower than before. Europe weighted, strength 1.0: 8 s on
main (with a spiky outline, 2.45 x), not finished after 150 s with the fix, the time going into
`make_valid` on the rough outline. Strength 0.5 takes about 80 to 115 s on Europe and the US states,
against about 20 s at 0.05. The default 0.3 was not affected in the cases timed on the US states. A2 and B
never use steps above 0.06, where this does not occur. This should be settled before the fix is merged.

## Recommendation

B, with the input density in weighted and unweighted runs, `p` mapped to a removed share of `0.85 p`, and
the guard kept. It gives one meaning to `strength`, removes the decay, and avoids the slow large steps.

The decision for the owner is the unweighted case. Under B an unweighted elastic boundary deforms toward
regions of equal area, which is not what it does today. If that is not wanted, the alternative is to keep
the committed fix for unweighted runs and use A2 for weighted runs, which leaves `strength` without a
measurable meaning in unweighted runs.

## Left out

- B is a prototype by monkeypatching, without tests, documentation or timing of its bookkeeping.
- Outline lengths below 1 at small p come from the initial simplification of the input outline, which a
  rigid run shows too (0.85 x on the US states).
- Premorph, bbox and other boundaries were not run with A or B.
- US weighted at strength 1.0 (A1, p = 1) was stopped after 9 minutes.
