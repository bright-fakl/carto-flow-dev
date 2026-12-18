---
title: Splits that keep the arrangement of the parts, and radial slices
description: split(..., positions=) orders a treemap by where the parts are; strategy="radial" cuts slices around the centroid.
kind: pr
pr: 337
url: https://github.com/bright-fakl/carto-flow/pull/337
topic: proportional cartogram
project: carto-flow
branch: feat/ordered-radial-split
base: main
date: 2026-12-18
before: A treemap split groups the parts by the order of the rows
after: With positions the parts stay on the side of each other that their points are; a radial strategy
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

## Radial treemap (prototype, not in this pull request)

A treemap in polar form: each step cuts either by angle (two sectors) or by ring (an inner and an outer part),
whichever side of the piece is longer. Rings are made either by shrinking the outline inward, as `shrink` does,
or by scaling it toward the center.

![Radial treemap with rings by shrinking and by scaling for three states](radial_treemap.png)

| State | Rings by | Neighbor direction off by | Neighbors sharing a border | Counties in several pieces |
|---|---|---|---|---|
| Washington | shrinking | 48° | 59 % | 8 |
| Washington | scaling | 47° | 54 % | 6 |
| Illinois | shrinking | 40° | 51 % | 7 |
| Illinois | scaling | 36° | 60 % | 56 |
| Georgia | shrinking | 66° | 44 % | 5 |
| Georgia | scaling | 67° | 47 % | 27 |

Cutting step of the prototype:

```python
by_angle = angular_width * mean_radius >= radial_depth
ordered = members sorted by bearing (angle cut) or by distance from the center (ring cut)
first_half, second_half = ordered split at half the total size
if by_angle:
    first = piece ∩ sector(start, a)          # a solved for the area of first_half
else:
    first = piece ∩ shape.buffer(-depth)      # depth solved for the area of first_half
second = piece - first
```
