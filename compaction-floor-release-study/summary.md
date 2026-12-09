---
title: "Coast floor and release: independent controls?"
description: Grid of release against the coast floor (linear hinge and quadratic spring) on equal-area South America, the US and Europe. release decides how many links are cut and which; the floor sets a minimum coast and changes topology only at q of 0.75 or more, erratically. release itself is the rough axis.
kind: exploration
topic: flow
project: carto-flow
status: led-to
related: compaction-coast-floor-penalty-study, compaction-coast-floor-pr
date: 2026-12-09 03:00
before: feat/compaction-coast-floor (PR 236) with the penalty prototype of the penalty study
after: scratch prototype only (data/proto.py); the library is unchanged
inputs: equal-area South America (strength 1 coast weight 0 and 3, strength 0.6 coast weight 30; release 0.02, 0.05, 0.08, 0.12, 0.2 by q 0, 0.25, 0.5, 0.75, 1; none, lin 1, lin 2, quad 8, quad 32), US and Europe (strength 1, coast weight 0; release 0.05, 0.12, 0.2 by q 0, 0.5, 1; lin 1, quad 32). 287 runs.
closed: 2026-12-09 02:20
---

## Question

Are the coast floor (variant and q) and `release` independent controls, or do they control the same thing (how many links are cut, and which)? Does the floor add anything that a larger `release` alone does not give?

## Results

All runs valid; area error at most 4e-4 (US), 2e-5 on South America; run time 1.3 to 12.9 s. A penalty at q = 0 equals the run without floor.

**Brazil's lost neighbors and coast share** (South America, strength 1, coast weight 0; `-` none lost; Arg Argentina, Bol Bolivia, Col Colombia, Per Peru, Uru Uruguay, Ven Venezuela):

| release | q 0 | lin 1, q 0.5 | lin 1, q 1 | quad 32, q 0.75 | quad 32, q 1 |
|---|---|---|---|---|---|
| 0.02 | - (.25) | - (.25) | - (.24) | - (.24) | Arg,Per (.24) |
| 0.05 | Arg,Uru (.02) | Arg,Uru (.13) | Arg,Uru (.23) | Arg,Per,Uru (.22) | Arg,Col,Per,Uru (.28) |
| 0.08 | Arg,Uru,Ven (.17) | Arg,Uru,Ven (.19) | Arg,Uru (.23) | Arg,Uru,Ven (.19) | Arg,Col,Per,Uru (.28) |
| 0.12 | Arg,Col,Per,Uru,Ven (.26) | same (.29) | Arg,Uru (.24) | same (.24) | same (.30) |
| 0.2 | Bol,Ven (.02) | Ven (.13) | Ven (.22) | Ven (.18) | Ven (.22) |

**Lost-pair count is controlled by `release`.** R² of a fit on release / on q / on both:

| variant | cw 0 | cw 3 | cw 30 |
|---|---|---|---|
| lin 1 | .56 / .02 / .59 | .54 / .05 / .59 | .93 / .00 / .93 |
| lin 2 | .54 / .04 / .58 | .43 / .00 / .43 | .90 / .01 / .91 |
| quad 8 | .46 / .00 / .46 | .36 / .01 / .38 | .93 / .00 / .93 |
| quad 32 | .50 / .01 / .51 | .35 / .00 / .35 | .95 / .00 / .95 |

US: .83 / .00 (lin 1), .80 / .01 (quad 32); Europe .67 / .03 and .75 / .00. The floor has no effect on topology up to q 0.5 (exception: at release 0.2 it keeps Brazil-Bolivia). At q of 0.75 or more it changes the lost set in 3 to 8 of the 20 q > 0 cells per variant and setting, with the count going up and down (slope per unit q from -1.1 to +0.6).

**Detaching Brazil.** `release` alone detaches Brazil more strongly than any floor: at coast weight 0, release 0.12 cuts 5 links (coast share .26); at coast weight 30, release 0.2 cuts Col, Guy, Per, Ven (share .41, above any floor cell). But the effect is erratic: at coast weight 0 Brazil's share by release is .25 / .02 / .17 / .26 / .02, so a larger release buries Brazil again. Brazil links the floor cuts / keeps relative to q = 0 at the same release:

| setting | lin 1 | lin 2 | quad 8 | quad 32 |
|---|---|---|---|---|
| cw 0 | 0 / 8 | 0 / 10 | 5 / 9 | 7 / 4 |
| cw 3 | 3 / 8 | 8 / 8 | 4 / 3 | 3 / 4 |
| cw 30 | 1 / 0 | 1 / 2 | 1 / 0 | 0 / 1 |

At coast weight 0 every Brazil link the floor cuts is also cut at q = 0 by a larger release; the hinge only keeps links. At coast weight 3 the floor cuts links that no release up to 0.2 cuts at q = 0 (Argentina, Uruguay, Peru, Colombia; examples lin 2 at release 0.12 q 1, quad 32 at 0.08 q 1, quad 8 at 0.12 q 1), only at q = 1 and in isolated cells that the next q or release value undoes.

**Smoothness.** Pair flips summed over 20 steps / mean IoU / non-nested steps:

| setting | variant | along release (q fixed) | along q (release fixed) |
|---|---|---|---|
| cw 0 | lin 1 | 89 / .57 / 5 | 10 / .84 / 3 |
| cw 0 | quad 8 | 104 / .46 / 8 | 25 / .79 / 4 |
| cw 0 | quad 32 | 103 / .46 / 6 | 16 / .80 / 2 |
| cw 3 | lin 1 | 53 / .64 / 7 | 14 / .83 / 4 |
| cw 3 | quad 32 | 66 / .58 / 9 | 13 / .83 / 3 |
| cw 30 | all variants | about 94 / .83 / 5 | 3 to 9 flips, IoU .96 to .98 |

`release` is the rough axis: at q = 0 it flips 21, 12 and 19 pairs over 4 steps (coast weight 0 / 3 / 30) and is non-nested in 1, 2 and 1 of them. Along q almost all flips come from the step 0.75 to 1. The hinge is smoother along q than the spring at coast weight 0 (10 to 11 flips against 16 to 25).

**Redundancy.** Of the 20 q > 0 cells, the same lost set as q = 0 at the same release: lin 1 14 / 12 / 16 (cw 0 / 3 / 30), lin 2 13 / 12 / 15, quad 8 12 / 16 / 17, quad 32 13 / 16 / 17 (US: 2 and 3 of 6; Europe 5 and 6 of 6). The floor's own effect is on coast: Brazil's minimum share over all release values rises with q (cw 0, lin 1 and quad 32: .02, .07, .13, .18, .22 at q 0 to 1); release alone gives no such minimum. At coast weight 30 Brazil is never buried (.23 in every variant).

**Holding the floor** (cells with a region below 0.95 x floor): South America lin 1 1 cell, lin 2 0, quad 32 1, quad 8 10 / 10 / 3 (cw 0 / 3 / 30); US lin 1 1, quad 32 2; Europe lin 1 1, quad 32 2. **Compactness** at q = 1 (South America, coast weight 0): lin 1 about .80, lin 2 .78 to .81, quad 32 .82 to .84, against .76 to .84 at q = 0.

![Brazil's lost pairs, release against q](sa_heat_brazil.png)

figure: Brazil's lost neighbors over release x q per variant, South America. Also sa_heat_total.png, sa_lost_vs_release.png, sa_maps_1_0.png, sa_maps_1_3.png, sa_maps_0.6_30.png.

## Conclusions

- `release` controls topology; the floor guarantees a minimum coast and affects topology only at q of 0.75 or more, erratically. They should stay separate parameters.
- Keep the floor only as a coast guarantee, implemented as the linear hinge with the weight fixed internally (w = 1) and only q exposed. It holds the floor, never cuts a Brazil link at coast weight 0 and is smoother along q; its cost is compactness (about .80 instead of .84 at q = 1).
- Do not expose the spring weight: its extra cuts at coast weight 0 duplicate a larger release and at coast weight 3 are isolated q = 1 cells; quad 8 often misses the floor.
- `release` itself causes most of the jumps (Brazil's coast share across release at coast weight 0: .25 / .02 / .17 / .26 / .02). If topology stability is a goal, the work is on `release`.

## Limits

- Only South America shows burial; US and Europe change little.
- The 5 x 5 grid is coarse; release steps (x1.5 to x1.7) are larger than the q steps (0.25), so per-step flip counts are not comparable between axes.
- release stops at 0.2; "no release at q = 0" means none up to 0.2.
- IoU includes drift at coast weight 0 and 3; one run per cell; weights not retuned.
- Scripts and tables in data/ (proto.py, sweep5.py, analyze5.py, extra5.py, figs5.py; tables.txt, extra.txt); per-run pickles not kept.
