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

## Runtime, and a common width search

`shrink` and the ring cuts both look for the inward buffer of a given area. Nearly all their time was in `buffer`, so
both now use one utility: distances to the outline on a grid give the width for any area without buffering, and
`buffer` corrects the estimate.

```python
ordered = np.sort(distances)                                # of the grid points inside the piece
d = np.quantile(ordered, 1 - target / piece.area)           # width estimate
core = geom.buffer(-d)                                      # then secant steps on sqrt(area) until within tolerance
```

The 49 state shapes, all together:

| Case | Before | After |
|---|---|---|
| shrink, 3 parts | 3.22 s | 0.84 s |
| shrink, 10 parts | 3.33 s | 1.67 s |
| radial treemap, 3 parts | 0.42 s | 0.40 s |
| radial treemap, 10 parts | 19.7 s | 6.7 s |
| radial treemap, ring first, 3 parts | 4.6 s | 1.4 s |
| radial treemap, ring first, 10 parts | 14.4 s | 5.4 s |

Shapes: ring cuts change by 0.00 % of the region (median). `shrink` stops anywhere within its `tol` of 1 %, so thin
shells move: a median of 0.4 % of the region changes part with 3 parts, 2.6 % with 10. The worst area error is 0.5 %
and 0.8 % of the region, about as before (0.5 % and 0.7 %).

![Shrink and radial treemaps before and after on Illinois, Michigan and Florida](inset.png)

## States divided by their counties

One part per county, with the county population shares; 48 states, 3,107 counties.

| Case | Before | After |
|---|---|---|
| treemap with positions | 2.8 s | 2.8 s |
| radial with positions | 66 s | 34 s |
| radial treemap | 190 s | 33 s |
| radial treemap with positions | not measured | 63 s |
| radial treemap, cuts by positions | not measured | 54 s |
| radial treemap, ring first | not measured | 31 s |

Two changes: the angle searches stop at an area tolerance and start from the areas already known, and ring cuts
buffer an outline simplified by at most 1/300 of the region's size (`shrink` stays on the full outline).

```python
source = geom.simplify(min(size / 300, width / 5))    # ring cuts only
core = source.buffer(-width)
```

![Radial slices and radial treemaps of Texas, Georgia and Michigan by county, before and after](counties.png)

Radial slices are unchanged. Radial treemaps are mostly the same, with some pieces swapped in a few states (up to
30 % of a state's area). The `"shape"` rule for the cuts judges a piece by where its vertices are: adding vertices
to the same state outlines alone changes the layout by more than 1 % in 3 of 49 states, by up to 15 %.

Fixed as well: a treemap with a whole group of zero shares divided by zero, and a list with a single share failed
with the radial strategies.

## The shape rule no longer depends on the vertices

The rule compares how long a piece is around the center with how deep it is. It measured both at the vertices. It now
weighs every edge of the outline by how far it runs around the center:

```python
around = np.abs(cross(middle - center, end - start)) / np.hypot(*(middle - center).T)
mean = np.average(distance_along_edge, weights=around)    # edges toward the center count for nothing
```

Adding vertices to the state outlines now changes none of the 49 layouts (before: 3, by up to 15 %). Layouts do
change from the previous rule: 10 of 49 states at 10 parts (by up to 16 % of a state), and 31 of 48 states split by
county (by up to 51 %). Splits into 3 parts are unchanged, and so is the run time.

![The states that changed most, before and after, at 10 parts and by county](shape_rule.png)

## Wedge areas from the edges, ring buffers near the piece

The angle searches no longer intersect the shape with a sector on every step: each edge of the outline spans a
triangle with the center, and a ray cuts off the same share of the triangle as of the edge. Ring cuts buffer only
the part of the outline within reach of the piece.

```python
area = sum(triangle * share_of_edge_inside_wedge)                              # all edges at once, with NumPy
near = outline.intersection(shapely.box(x0 - 1.1*d, y0 - 1.1*d, x1 + 1.1*d, y1 + 1.1*d))   # bounds of the piece
core = near.buffer(-d)
```

States divided by their counties (48 states, 3,107 counties):

| Case | Before | After |
|---|---|---|
| radial with positions | 34 s | 11 s |
| radial treemap | 33 s | 13–15 s |
| radial treemap with positions | 63 s | 22–25 s |
| radial treemap, cuts by positions | 54 s | 18 s |
| radial treemap, ring first | 31 s | 12–14 s |

Both changes give the same layouts as before, to within 0.03 % of a state.

An intersection can leave a sliver of about 1e-17 of a region. The `"shape"` rule measured the depth of a piece out
to such a sliver, so rounding decided the cut. Slivers are dropped now. This changes 12 to 18 of the 48 county
layouts of the radial treemap, by up to 19 % of a state; the state-level layouts do not change.

![The county layouts that changed most with the slivers dropped](slivers.png)

## Area accuracy, and a fix for thin rings

Checking every case for area errors showed one ring 39 % off its target (one county of 3,107). The ring was thinner
than the detail removed by simplifying the outline, so no width could reach the target. Such cuts now use the full
outline:

```python
if abs(error) <= tolerance and width >= 2 * detail:   # detail: the simplification
    return core
return search(self.geom)                              # the full outline
```

After the fix every part of the radial and radial treemap splits is within 0.013 % of its own target area (worst
case), and every shell step of `shrink` is within its `tol` of 1 % (worst 0.997 %).

Further speed ideas measured on the four states with most counties: reusing the simplified outline between cuts saves
nothing, and a stopping tolerance 1000 times looser saves 15 % at errors of over 2 %.
