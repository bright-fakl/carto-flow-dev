---
title: Landmarks of non-contiguous cartograms on the sphere
description: landmarks= now works with projection="sphere" in create_noncontiguous_cartogram, also in grouped cartograms.
kind: pr
pr: 351
url: https://github.com/bright-fakl/carto-flow/pull/351
topic: sphere
project: carto-flow
branch: feat/sphere-landmarks-noncontiguous
base: feat/grouped-cartogram
date: 2026-12-19
before: the function raised ValueError for landmarks on the sphere
after: every landmark is scaled with its region, in the equal-area projection of the region
inputs: load_world() (pop_est, Germany as reference region); US states 2020 census (New Jersey as reference), as is and after a flow morph
---

## Method

A landmark's region is found in longitude and latitude; the landmark is scaled in that region's equal-area projection,
about the same center and by the same factor.

```python
create_grouped_cartogram("noncontiguous", world, by="continent", size="pop_est", landmarks={"cities": cities})
```

## Figures

Input, result (with the input outline) and, for the US, the flat computation next to the sphere. Dots: red north, blue
east, green south, orange west of the middle of each region.

![non-contiguous](noncontiguous.png)

## Checks

- Every landmark of these runs lies in the scaled shape of its region, with `multipart="group"` and `"parts"`.
- A grouped non-contiguous cartogram of the world with point landmarks: all 463 lie in their moved member.
