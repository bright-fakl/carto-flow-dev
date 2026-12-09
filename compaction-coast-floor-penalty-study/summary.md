---
title: "Coast floor as a penalty force"
description: The coast floor of PR 236 is a barrier and pulls nothing. A one-sided penalty (linear hinge or quadratic spring) on the coast shortfall meets the floor and is as smooth as the barrier; only the quadratic spring makes interior borders of Brazil shrink and release, at the cost of about 2 pair flips per release.
kind: exploration
topic: flow
project: carto-flow
status: led-to
related: compaction-coast-floor-pr, compaction-followup-study
date: 2026-12-09 01:00
before: feat/compaction-coast-floor (PR 236, barrier)
after: scratch prototype only (data/proto.py); the library is unchanged
inputs: equal-area South America (strength 1, coast weight 0, 3, 30), US states, Europe without Russia (strength 1 coast weight 0 and defaults). 333 runs.
closed: 2026-12-09 02:20
---

## Question

The barrier of PR 236 prevents coast arcs from shrinking and exerts no pull, so the interior borders of a buried region do not shrink. Does a force that rewards coast (a one-sided penalty below the floor) make interior borders shrink and release, and is it smooth?

## Variants

F_i is the floor of PR 236; C_i the current coast length of region i (unshared ring edges plus the fixed perimeter of unmeshed islands); s_i = max(0, (F_i - C_i) / F_i).

- barrier: PR 236.
- quad: E = strength / norm * w * sum F_i * s_i^2 / 2 (quadratic spring below the floor).
- lin: E = strength / norm * w * sum F_i * s_i (linear hinge: constant pull w per unit of coast length below the floor, relative to coast tension 1).
- combo: barrier plus quad. discount: the earlier coast discount (coast edges weigh 1 - q f_i).

Penalty variants drop the barrier and keep the barrier on releasable borders, release and continuation. Finite-difference check of the gradient (half the regions below the floor): element-wise relative error 1.3e-7 (quad) and 1.0e-8 (lin); directional derivative error falls as the square of the step.

## Results

Brazil's coast share (input 0.334; at an exactly held floor the reachable share is about 0.23 at q = 1, because the floor is defined against a disk perimeter), coast weight 0, strength 1, q = 0 (0.024) then 0.2 / 0.4 / 0.6 / 0.8 / 1:

| variant | 0.2 | 0.4 | 0.6 | 0.8 | 1.0 |
|---|---|---|---|---|---|
| barrier | .055 | .108 | .156 | .169 | .193 |
| discount | .049 | .124 | .177 | .102 | .030 |
| quad w 8 | .055 | .105 | .169 | .186 | .239 |
| quad w 32 | .057 | .108 | .159 | .228 | .280 |
| lin w 1 | .055 | .105 | .151 | .195 | .232 |
| lin w 2 | .055 | .104 | .151 | .191 | .217 |

At coast weight 3 and 30 every floor variant stays at .12 to .26; the discount reaches .41 to .44 at q = 1 but is not monotone.

Regions below 0.95 x floor at q = 1: barrier 3 / 4 / 4 (South America, coast weight 0 / 3 / 30) and 10 on the US (worst 0.67); quad 32 and lin 0 on South America and the US; Europe 2 (quad 32) and 1 (lin, Belarus at 0.90; a constant hinge can lose against border tension at a triple junction).

Interior borders (South America, coast weight 0). Lost Brazil pairs relative to the q = 0 run (which already loses Argentina-Brazil and Uruguay-Brazil in every variant): barrier and lin: none at any q (lin 0.5 and lin 2 at q = 1 even keep Uruguay-Brazil). quad releases at most one further Brazil link in most cells where it releases anything, and none in many: quad 2 loses Peru at q 0.8 and 1; quad 8 loses Peru at q 0.6, 0.7 and 0.9, nothing at 0.8, and Venezuela (not Peru) at q 1; quad 16 loses Peru at q 0.6 (quad 4 and 64 at 0.6: none); quad 32 loses nothing up to q 0.6, Peru at 0.8 and Peru and Colombia at q 1; combo 8 loses Peru at 0.8 and Venezuela at 1. Two links go in one cell of the quad family (quad 32, q = 1); the discount loses Colombia and Venezuela at q 0.6. No variant opens new water into Brazil.

Smoothness, pair flips summed over q 0 to 1 / mean per-region IoU between neighboring q:

| setting | barrier | quad 8 | quad 32 | lin 1 | lin 2 | discount |
|---|---|---|---|---|---|---|
| South America cw 0 | 0 / .86 | 6 / .70 | 4 / .74 | 0 / .83 | 1 / .81 | 10 / .38 |
| South America cw 3 | 2 / .82 | 2 / .86 | 2 / .89 | 2 / .88 | 5 / .87 | 22 / .65 |
| South America cw 30 | 0 / .97 | 2 / .94 | 2 / .94 | 3 / .92 | 3 / .91 | 10 / .82 |
| US strength 1 | 2 / .83 | 2 / .87 | 2 / .85 | 4 / .84 | 4 / .84 | 7 / .70 |
| Europe strength 1 | 0 / .96 | 0 / .96 | 0 / .96 | 0 / .94 | 0 / .94 | 7 / .79 |

US and Europe at the default settings change almost nothing (IoU 0.99 or more, 0 flips). Continuity along the weight (South America, coast weight 0, q 0.6): quad w = 1 to 64 gives .100, .126, .143, .169, .174, .159, .159 (the Peru release appears at w 8 and disappears at w 32, 2 flips each time); lin w = 0.25 to 3 gives .064 then .151 to .153 for w of 0.5 or more with 0 flips, because the hinge saturates into a hard floor at w of about 0.75 or more. quad 8 at finer q (0.1): the Peru release switches on at 0.6, off at 0.8, on at 0.9, Venezuela replaces it at 1.0; each switch is 2 flips.

Compactness (South America, coast weight 0, q = 1; q = 0 gives .843): barrier .820, quad 32 .841, lin 1 .797, lin 2 .784. Area error at most 4e-4 in every variant; every result valid; enclosed water about as at q = 0. Run time unchanged or lower (South America 1.4 to 3.2 s, US 5.7 to 8.5 s; the hinge needs fewer iterations).

![Brazil's coast share against q](sa_brazil_share_vs_q.png)

figure: Brazil's coast share against q at strength 1, coast weight 0 (and 3, 30 in the other panels), per variant.

![lin w 1](sa_lin_1.png)

figure: South America, linear hinge w 1; rows coast weight 0 / 3 / 30, columns q; regions below 0.95 x floor are hatched, Brazil opaque. Also sa_quad_8.png, sa_quad_32.png, sa_lin_0.5.png, sa_weights_quad_q0.6.png, sa_weights_lin_q0.6.png.

## Conclusions

- The user's intuition holds for the quadratic spring: with enough force one of Brazil's interior borders (usually Peru, in one cell Venezuela) shrinks and releases, and in one cell (quad 32, q = 1) two (Peru and Colombia); in many parameter combinations none does. Those releases are discrete topology changes, so no variant that triggers them is continuous in q or w (about 2 flips per release, switching on and off along q).
- The linear hinge meets the floor (0 regions below 0.95 x floor on South America and the US) without releasing interior borders, is as smooth as the barrier, and needs no extra run time. It replaces the soft barrier with a floor that holds, but it does not "detach" Brazil.
- The coast discount is the least smooth option (also not monotone for Brazil) and should not come back.

## Limits

- IoU at strength 1 and coast weight 0 includes drift (no term anchors the map): about 0.8 between neighboring q is common without flips.
- Only South America shows burial clearly; US and Europe are hardly affected.
- Three weights per penalty plus one weight sweep on South America; the weight of lin (1 or 2) is not tuned on other maps.
- Scripts and text outputs in data/ (proto.py, fdcheck.py, sweep.py, analyze.py, summary.py, continuity.py, shares.py, timing.py); the per-run pickles are not kept.
