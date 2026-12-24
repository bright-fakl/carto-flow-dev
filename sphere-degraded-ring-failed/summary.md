---
title: A failed sphere flow cartogram returns its best iterate
description: A ring that can no longer be represented ends the run with status failed, a warning and the best iterate instead of a ValueError
kind: pr
pr: 427
url: https://github.com/bright-fakl/carto-flow/pull/427
issue: 406
topic: flow
project: carto-flow
branch: fix/sphere-degraded-ring-failed
base: main
date: 2026-12-24
before: ValueError "has come to enclose both poles", all iterates lost
after: best iterate returned, status failed, warning
inputs: bundled world data with GDP; lognormal random weights for the advice
related: sphere-hole-poles
---

## Change

Option A of the study of the raise. Only the one condition has its own exception type, a subclass of `ValueError`, and
only the morph loop catches it, when there is an earlier iterate. Everything else raises as before, including the same
condition while reading input or in the first iteration. The rings are restored with the areas followed for them: set
from coordinates alone, the best iterate raises again (3 runs) or has a ring with another area (1 run) in 4 of 5
failing runs.

```python
options = MorphOptions(grid=64, stall_patience=None, n_iter=5000)
result = create_flow_cartogram(world, "gdp_md_est", options=options, projection="sphere")
result.status          # MorphStatus.FAILED
result.best_iteration  # 766; iteration 3276 failed
```

The warning of that run:

> The morph failed in iteration N: the outline of region R has come to enclose both poles, which is not supported. The
> result is the best iterate before that, B (mean area error X %, max Y %), with status 'failed': check it before using
> it. A finer grid, or larger values for very small regions (a target of at least one grid cell), usually lowers the
> errors and may avoid the failure. The default stall_patience, or a lower n_iter, ends the run earlier, possibly with
> larger errors.

The last sentence appears only when `stall_patience` is above the default or `None`.

## Results

Before this change, every run in the middle column raised. Gray lines: input borders. Equal Earth.

![](world.png)

The input of the test (under 2 s):

![](asia.png)

A failed result is the best of a run that diverged: errors are large on coarse grids and regions are thin and folded.

Nine default-stop runs (grids 32, 64, 128; component scaling none, flow, prescale; landmarks at 64) give identical
geometries, landmarks, status and best iteration on main and on the branch.

## What the advice in the warning rests on

Long runs (`stall_patience=None`, `n_iter=5000`); "fails N" is the failing iteration, the number in brackets the mean
area error of the returned iterate in percent. Errors with raised values are against the raised values.

Finer grid:

| Weights, scaling | 32 | 64 | 128 | 256 |
|---|---|---|---|---|
| GDP, none | fails 2120 (117) | fails 3276 (59) | fails 4702 (18) | completes (1.2) |
| GDP, flow | fails 1705 (86) | fails 1812 (45) | completes (13) | |
| lognormal sigma 2, none | fails 1264 (315) | fails 2519 (116) | completes (37) | completes (42) |
| lognormal sigma 2, flow | fails 1294 (300) | fails 1185 (111) | fails 2559 (49) | fails 4764 (35) |

Every target raised to at least one grid cell, grid 128:

| Weights, scaling | as is | raised |
|---|---|---|
| GDP, none | fails 4702 (18) | completes (1.3) |
| GDP, flow | completes (13) | completes (5.2) |
| lognormal sigma 2, none | completes (37) | completes (12) |
| lognormal sigma 2, flow | fails 2559 (49) | fails 2077 (22) |

On grids 32 and 64 a target of one cell per region is about or more than the whole land area for 176 regions, so the
values become nearly equal; it is not a useful remedy there.

Default stop rule: none of 18 runs with lognormal weights (sigma 1, 2, 3; grids 32, 64, 128; none and flow) or the GDP
runs above failed. It does not give smaller errors: GDP at grid 128 has 25.6 % at the default stop and 18 % in the
failed long run.

## Not covered

- The divergence that ends in the failure is unchanged.
- A failed result continued with `workflow.morph()` under default options ended with a larger mean error than it
  started from in the three cases tried (117 to 152 %, 86 to 104 %, 45 to 60 %), so the warning does not suggest it.
- No four-block case: it completes since pull request 416.
