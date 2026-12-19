---
title: Straight cuts computed instead of searched
description: The position of a horizontal or vertical cut follows from the sides of the outline.
kind: pr
pr: 341
url: https://github.com/bright-fakl/carto-flow/pull/341
topic: proportional cartogram
project: carto-flow
branch: feat/exact-cuts
base: main
date: 2026-12-19
before: Brent's method on the position of the line, two intersections at every step
after: The position is solved from the sides of the outline
inputs: 49 states and 49 circles, strips and treemaps, unequal and equal shares
---

![straight cuts before and after](cuts.png)

With unequal shares the parts are the same. Between two equal halves the left or lower one now comes first; before,
rounding decided, so identical circles got their parts in different orders.

```python
def area_below(c):  # sum over the sides of the integral of min(x, c) dy
    k = np.clip(c, low, high)
    mean = np.where(high > low, ((k * k - low * low) / 2 + c * (high - k)) / width, np.minimum(x0, c))
    return np.sum(mean * dy)

# bisect over the sorted vertex coordinates, then solve the quadratic between x[i] and x[j]
```

| 49 shapes, seven parts | Time before | after | Largest area error before | after |
|---|---|---|---|---|
| States, strips | 0.72 s | 0.37 s | 2e-7 | 3e-13 |
| States, treemap | 0.66 s | 0.32 s | 2e-7 | 3e-13 |
| Circles, strips | 0.19 s | 0.19 s | 9e-4 | 1e-14 |
| Circles, treemap | 0.17 s | 0.16 s | 9e-4 | 1e-14 |

`split` has no `tol` argument any more. A share below 0.1 % of the piece that is cut now gets its own area: a share of 0.001 % got 0.1 % before.
