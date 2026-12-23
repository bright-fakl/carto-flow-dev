---
title: Folded rings around a pole ended sphere flow cartograms
description: A folded sliver that passed a pole was read as a ring around both poles; long coarse runs still reach a state that needs a decision
kind: pr
pr: 416
url: https://github.com/bright-fakl/carto-flow/pull/416
topic: flow
project: carto-flow
branch: fix/sphere-hole-poles
base: main
date: 2026-12-23
before: ValueError "a hole has come to enclose both poles", the run is lost
after: folded rings keep their small area; long runs on coarse grids can still raise
inputs: bundled world data with GDP and random lognormal weights
---

## Cause

No ring had come around both poles. A ring that has folded over (a region much smaller than the grid cells) carried its
fold over a pole and then went around that pole the wrong way. Its area was taken from the closure along the far pole,
off by a whole sphere, and the continuity test read the jump as enclosing both poles. The rings were outlines, not holes,
with a signed area close to zero. Pull request 416 closes such a ring along the other pole.

![](ring.png)

## Default options

On the countries of the world, 36 of 246 runs with random lognormal weights raised with default options (grids 32, 64
and 128, with and without component scaling). Population, GDP and equal weights did not. All 36 return with the change.
Four 10-degree blocks at 65-75 N with weights 1, 1e5, 1, 1 and `grid=32` reproduce it.

## The run of issue 406

`component_scaling="flow"`, `stall_patience=None`, `n_iter=5000`, GDP:

| Grid | before: raises at | with the change |
|---|---|---|
| 64 | 1390 | raises at 1812 |
| 128 | 4820 | completes, mean error 13.4 % (best iterate 3011) |
| 256 | 2002 | completes, mean error 3.5 % (best iterate 1334) |

![](world.png)

## What still raises

Long runs with `stall_patience=None` on coarse grids (64 with flow component scaling; 64 and 128 without). Regions fold
long before the error: the first region with no area appears hundreds of iterations earlier. The rings then wrap a pole
partially or have edges across most of the globe, which the representation cannot hold.

| Option | Effect (measured with a prototype) |
|---|---|
| A: end the run at that step, restore the best iterate, warn | all five coarse runs tried return; the best iterate is 1180 to 4100 iterations before the stop |
| B: add vertices to long edges and keep folded regions from losing their density | changes the results of other runs; not measured |
| C: keep raising | the whole run is lost |

Recommendation: A. Mean error of the returned iterate under A, with the change of pull request 416:

| Grid, component scaling | stop at | best iterate | mean error | default stall rule |
|---|---|---|---|---|
| 32, none | 2120 | 589 | 117 % | 126 % |
| 32, flow | 1705 | 324 | 86 % | 100 % |
| 64, none | 3276 | 766 | 59 % | 74 % |
| 64, flow | 1812 | 633 | 45 % | 52 % |
| 128, none | 4702 | 1384 | 18 % | 24 % |
