---
title: "Map model, step 8: one reading of sphere input"
description: The flow cartogram on the sphere reads its input once; results change only at the level of rounding
kind: pr
pr: 456
url: https://github.com/bright-fakl/carto-flow/pull/456
topic: flow
project: carto-flow
branch: feat/sphere-input-read-once
base: main
date: 2026-12-24
related: map-model-plan
before: the input of a sphere run is read three times
after: it is read once
inputs: US states, world countries, land north of 35 N in a polar projection, six boxes across longitude 180
---

## The change

No call changes:

```python
result = create_flow_cartogram(states, "Population", projection="sphere")
```

The polygons of the plane, the state of the input, the marks of its added points and the input areas come from one
reading. Projected input is read directly, without a conversion to longitude and latitude first.

## Results

Input, result before and result after. Grid 128, default options otherwise.

![Input, result before and result after](before_after.png)

The differences are rounding, which a long run amplifies.

| Input | Difference in shape, median / largest share of a region's area |
|---|---|
| US states | 0.1 % / 1.2 % |
| US states on main, input scaled by 1 + 1e-11 | 7 % / 61 % |
| world countries | 2·10⁻¹¹ % / 7·10⁻¹⁰ % |

The world, the polar projection and the six boxes end with the same mean and largest area error as before.

## Marks of added points

With corners of neighbors that differ in the last digits (six boxes across longitude 180, coordinates times
1 + 1e-11), main marks 3 of 1,343 added points and doubles 20 shared points. With one reading all 1,343 are marked.

## Run time

Creating a workflow on the sphere: US states 0.66 s before, 0.24 s after; world 0.15 s before, 0.08 s after.

## Not covered

Landmark polygons on the sphere are still converted as before.
