---
title: Split at any angle
description: direction of split takes a number, the direction in degrees in which the parts follow each other.
kind: pr
pr: 342
url: https://github.com/bright-fakl/carto-flow/pull/342
topic: proportional cartogram
project: carto-flow
branch: feat/cut-angles
base: main
date: 2026-12-19
before: Cuts are vertical or horizontal
after: Cuts at any angle; 0 is "vertical" and 90 "horizontal"
inputs: 49 states, five parts, strips and treemap
---

![strips and treemaps at three angles](angles.png)

```python
split(geom, shares, direction=30, alternate=False)     # strips at 30 degrees
split(geom, shares, direction=30, strategy="treemap")  # cuts alternate between 30 and 120
```

The cut position is computed from the sides of the outline in a rotated frame; the geometry is not rotated, so
neighboring parts share their edge. Alternating cuts swap between an angle and the one at a right angle to it, so that
0 swaps with 90 as the two names do, and 180 is the mirror image of 0.

With `"vertical"` and `"horizontal"` the parts are identical to those of PR 341.

The gallery example "Ways to Split a Region" shows strips and treemaps at 0, 30 and 60 degrees.
