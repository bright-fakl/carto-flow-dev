---
title: Splits that keep the arrangement of the parts, radial slices and radial treemaps
description: split(..., positions=) orders a treemap by where the parts are; new strategies radial and radial_treemap.
kind: pr
pr: 337
url: https://github.com/bright-fakl/carto-flow/pull/337
topic: proportional cartogram
project: carto-flow
branch: feat/ordered-radial-split
base: main
date: 2026-12-18
before: A treemap split groups the parts by the order of the rows
after: With positions the parts stay on the side of each other that their points are; radial and radial treemap strategies
inputs: Counties of Washington (39), Illinois (102) and Georgia (159), sized by population, filling the state outline
---

## Use

```python
# one point per county, here inside the county on the map
points = counties.geometry.representative_point()
fractions = list(counties["Population"] / counties["Population"].sum())

split(state_outline, fractions, strategy="treemap", positions=points.values)
split(state_outline, fractions, strategy="radial", positions=points.values)
```

## Results

Colors show where a county is in the input.

![Input, treemap in row order, treemap with positions and radial slices for three states](pr.png)

| State | Split | Neighbor direction off by (median) | Neighbors sharing a border | Counties in several pieces |
|---|---|---|---|---|
| Washington | treemap, row order | 93° | 10 % | 2 |
| Washington | treemap, positions | 31° | 51 % | 7 |
| Washington | radial, positions | 35° | 28 % | 2 |
| Illinois | treemap, row order | 93° | 5 % | 5 |
| Illinois | treemap, positions | 34° | 49 % | 6 |
| Illinois | radial, positions | 53° | 16 % | 10 |
| Georgia | treemap, row order | 86° | 3 % | 5 |
| Georgia | treemap, positions | 30° | 48 % | 2 |
| Georgia | radial, positions | 47° | 13 % | 10 |

A neighbor direction off by 90° is what a random arrangement gives. Areas are within 0.0001 % of their targets.
With 100 or more parts, many radial slices are very thin.

## Radial treemap

A treemap in polar form: each cut divides a piece by angle (two sectors) or by ring (what lies deeper inside the
outline than some distance, and the rest).

```python
split(shape, fractions, strategy="radial_treemap", first_cut="angle", cuts="shape")
# first_cut: "angle" or "ring"
# cuts: "shape"      by angle if the piece is at least as long along the circle as it is deep
#       "alternate"  angle and ring in turn
#       "positions"  along the direction, angle or distance from the center, in which the points differ more
```

### Few parts, without positions

Parts are numbered in the order of the fractions.

![Splits of three states into 2, 3, 4 and 6 parts with treemap, radial and four radial treemap variants](few.png)

With many small parts the rings get thin; with a few parts they do not.

### Counties, with positions

First cut by angle:

![Radial treemap of counties, first cut by angle](rt_first_angle.png)

First cut by ring:

![Radial treemap of counties, first cut by ring](rt_first_ring.png)

| State | Cuts | First cut | Neighbor direction off by | Neighbors sharing a border | Counties in several pieces |
|---|---|---|---|---|---|
| Washington | shape | angle | 45° | 47 % | 7 |
| Washington | positions | angle | 40° | 57 % | 8 |
| Washington | alternate | angle | 62° | 44 % | 11 |
| Washington | shape | ring | 54° | 49 % | 19 |
| Washington | positions | ring | 52° | 57 % | 14 |
| Washington | alternate | ring | 78° | 40 % | 17 |
| Illinois | shape | angle | 42° | 47 % | 8 |
| Illinois | positions | angle | 37° | 63 % | 13 |
| Illinois | alternate | angle | 66° | 55 % | 7 |
| Illinois | shape | ring | 56° | 47 % | 3 |
| Illinois | positions | ring | 51° | 60 % | 8 |
| Illinois | alternate | ring | 62° | 48 % | 5 |
| Georgia | shape | angle | 42° | 48 % | 10 |
| Georgia | positions | angle | 45° | 59 % | 12 |
| Georgia | alternate | angle | 48° | 47 % | 4 |
| Georgia | shape | ring | 40° | 42 % | 5 |
| Georgia | positions | ring | 43° | 59 % | 4 |
| Georgia | alternate | ring | 52° | 42 % | 11 |

## Gallery example

The tutorial has a matching step.

![Illinois split as a treemap, radial slices and two radial treemaps](gallery.png)

![The same shape with the parts arranged like four points](gallery_positions.png)

With the default rule for the cuts, the radial treemap equals the radial slices on this elongated shape, so the
example uses `cuts="alternate"`.

## Runtime

Benchmark `test_split_strategy_runtime`: the 49 state shapes, all together, on one machine.

| Strategy | 3 parts | 10 parts |
|---|---|---|
| treemap | 0.25 s | 0.76 s |
| sequential | 0.31 s | 1.06 s |
| radial treemap | 0.41 s | 19.7 s |
| radial | 0.50 s | 2.0 s |
| radial treemap, ring first | 4.6 s | 14.5 s |

The radial treemap is slow when it makes ring cuts, which buffer the outline repeatedly.
