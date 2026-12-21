---
title: Packing on the sphere moves symbols north: investigation
description: The drift is the contraction of the attraction forces, mirror and rotation symmetric; no asymmetry in the code. Tests added, no change of results.
kind: pr
pr: 374
url: https://github.com/bright-fakl/carto-flow/pull/374
topic: symbol cartogram, packing layout, sphere
project: carto-flow
branch: fix/packing-sphere-drift
base: main
date: 2026-12-21
before: none (no change of results)
after: none (no change of results)
inputs: world countries without Antarctica (pop_est), 243 world cities (PR 348), US states, Europe, northern and southern countries
---

## Result

No latitude asymmetry exists in the sphere variants of the packing forces, the pair separation, the compactness pull or
the expansion. The northward shift is the contraction that the attractive forces produce (neighbor tangency, compactness),
which collapses toward the part of the sphere that holds most symbols and links. No behavior changed; the PR adds tests
that pin the symmetry.

## Checks

- Mirror in latitude, whole pipeline: world, US, Europe, north and south subsets. Mirrored input gives the mirrored
  output (max error 0.05 deg for the world with `max`; 0.000 for the others). With `total` the world run is chaotic
  (max 3 deg, mean 0.6) in both directions of the mirror.
- Rotation of the simulator input (tilt 90 deg about x and y, 40 deg about z, random): output agrees after rotating
  back to 0.13 deg at most, after 500 iterations.
- Torque: a neighbor-attraction-only run conserves the torque `sum p x dp` to 3 to 10 % of the sum of the torque
  magnitudes. A pair of symbols moves toward its midpoint along the great circle.
- Ablation (world, `size_normalization="max"`, mean change in latitude): all forces +5.2; neighbor attraction only +5.6;
  compactness only +10.2; overlap removal only (stage 1) 0.0; no attraction 0.0. For 243 cities: neighbor attraction only +23.2,
  no attraction -0.7.
- Mirror data: mean change in latitude flips sign exactly (+5.24 / -5.24). North-only countries +5.8, south-only -2.2:
  each hemisphere drifts toward its pole, so the sign of the mean follows where the symbols are.

## Why the shift is north

1. The attractive forces contract the arrangement. With `size_normalization="max"` the symbols are small relative to
   their distances, so contraction runs for the whole iteration budget (the world collapses toward one point; see the
   figure). The flat layout does the same: for the cities in an equal-area plane the mean displacement is 1800 km, and
   the southern cities move 2300 to 3900 km north.
2. Pairs approach along great circles. Two neighbors at the same latitude move toward the pole as they approach; this
   is symmetric between the hemispheres. The sphere has no translation, so there is no conserved centroid as in the
   plane; the conserved quantity is the torque, which holds.
3. The mean of the latitudes is not the center of a contraction on the sphere: contraction toward a point at 35 N raises
   the mean latitude even for a cloud that is isotropic about that point. The mean direction of the 243 cities moves from
   36 N to 47 N.

## Figure

`fig_world_arrows.png`: start positions (black) and the path to the final position (red) over the input outline.
Top: world; bottom: the world mirrored in latitude. Left to right: all forces, neighbor attraction only, overlap removal
only.

## Code

```python
result = create_symbol_cartogram(world, "pop_est", layout=PackingLayout(), projection="sphere",
                                 size_normalization="max", show_progress=False)
```

Start positions are `data.positions`; final positions are those of the simulator (unit vectors). The scripts that
produce the numbers are in the scratch directory (harness.py, t3.py to t16.py).

## Not covered

Whether the contraction should be limited on the sphere (for example a weaker neighbor pull for long edges, or
an anchor to the starting positions that grows with the displacement) is a design choice with alternatives and was not
changed. Overlaps left after 500 iterations in the default world run (62 pairs below tolerance count) were not examined.

## Follow-up: long neighbor edges (issue 372)

Scripts: h2.py (hook that filters the adjacency inside the simulator, so the public pipeline runs unchanged), m.py, sets.py,
a1.py to a6.py, fig2.py. Figure: `fig_edges_cities.png` (input points black, paths red, final circles blue).

Edges of the 243 cities (Gabriel graph, whole earth): 415 edges, median length 6.0 deg, 90th percentile 16.1, longest 83.8.
Gap in units of the radius sum: median 0.8, 90th percentile 7.6, maximum 124. 197 edges have gap > 1, 93 > 3, 33 > 10, 7 > 30.

Rule "keep an edge only if gap <= k x radius sum" (243 cities, `max`):

| rule | edges | mean latitude change | mean direction shift | median shift (radii) | overlaps |
| --- | --- | --- | --- | --- | --- |
| all | 415 | +22.3 | 13.1 | 15.5 | 0 |
| k=30 | 408 | +21.2 | 11.6 | 15.0 | 0 |
| k=10 | 382 | +16.4 | 11.1 | 11.2 | 0 |
| k=3 | 322 | +6.3 | 5.3 | 4.5 | 0 |
| k=1 | 218 | +2.7 | 2.5 | 2.1 | 0 |
| k=0.3 | 141 | +2.1 | 2.0 | 1.8 | 0 |

Mean latitude of the points 18.1; of the circles 40.4 (all edges), 24.4 (k=3), 20.8 (k=1). Americas (points 12N/77W):
52N/19W with all edges, 20N/71W with k=3, 16N/73W with k=1; Asia and Oceania (16N/115E): 46N/88E, 26N/106E, 20N/112E; Europe
(48N/17E) 50N/20E, 49N/19E, 49N/19E; Africa and the south (7N/22E): 27N/24E, 16N/23E, 11N/22E.

Other rules (same data): nearest-neighbor factor 3: +9.6; local median edge length x2: +14.2, x3: +18.0; relative neighborhood
graph: +18.0. The relative neighborhood graph and local-spacing rules keep the long bridges between the continents, because
these are also the local spacing of sparse areas.

Is the hypothesis confirmed? Mostly. The drift is driven by long edges: removing the 93 edges with gap > 3 cuts the shift
from +22 to +6, and the Americas and Asia no longer move toward Europe. Removing only the 7 longest changes almost nothing.
It is the edges across the oceans taken together that join the continents into one contracting graph.

Is it specific to the sphere? No.
- Same cities in an equal-area plane (cea), boundary a box around the world: all edges: mean displacement 1823 km (median 7.5
  radii), Americas move 2740 km east, Asia and Oceania 2112 km west, Europe about 900 km south; k=3: 954 km; k=1: 560 km.
  On the sphere the median shift is 15.5 radii: twice as large, because the closed sphere has no outer boundary and all
  edges survive (no boundary clipping at the oceans, around the poles or at longitude 180).
- Boundary the outline of the countries (213 cities inside): edges 232, no ocean edges, mean displacement 1538 km, the
  Americas contract within themselves (they move 2335 km west, away from Europe).
- US state points (representative points) with the US outline, sphere and plane: no edge has gap > 3, median shift 1.9
  radii in both, k=3 changes nothing, k=1 changes 1 radius.

Polygon input does not have a near-zero share of long edges. World countries, `max`: 310 edges, gap/reach median 4.8, 74 %
above 3, 15 % above 10; with `total` median 0.02, 2 % above 3. Touching regions have small symbols far apart at `max`. A
rule on the gap would remove almost all polygon edges at `max` (k=3 keeps 82 of 310, k=1 keeps 8) and gives a result that
differs from the current one by 64 radii; that is the compaction behavior of the layout, not a defect, and a rule must
not apply to polygon input. What distinguishes the point case is that the graph joins the continents: polygons form
separate components (Americas, Eurasia and Africa, islands), so each contracts within itself (+5.2 mean latitude change).

Other point sets (sphere, `max`, k = rule threshold):
- Europe cities (51 points): no edge has gap > 3; k=3 and k=10 give the identical result; k=1 changes 6 radii. Local-spacing
  rules change the result strongly (mean direction shifts 25 to 33 degrees): rejected.
- Uniform random points (243): no preferred direction (the mean vector is short, so its direction is not meaningful); median
  shift 3.2 radii unfiltered, 0.5 with k=1; 108 edges have gap > 3.
- Cluster (150 points within 3 degrees of 45N 10E) plus 10 outliers: 24 edges with gap > 3; the rules change the result by
  3 radii on average; mean direction shift 1.6 degrees.
- 243 cities with `total`: symbols cover the earth (367 overlaps with all edges, 360 with k=1); not usable either way, the
  library warns.

Recommendation: for point input, keep a Gabriel edge for the neighbor attraction only if the pair could touch at the symbol size:
gap <= 3 x (r_i + r_j) (measured on the sphere by arc). It reproduces the current result exactly for dense data (Europe, US
states, planar and spherical), reduces the 243-city shift from +22 to +6 and the mean latitude of the circles from 40.4 to
24.4 (points 18.1). k=1 reduces it further (20.8) but also changes dense data (Europe, 6 radii). The rule is a graph property of
point input only (polygon adjacency is real contact). A smooth alternative (the neighbor force weighted by 1 - gap/(3 x reach),
clipped, as the topology force already is gated) was not tested; it should act like the static filter because only the
attraction brings far pairs together.

Residual +6: part is the poleward move of pairs on great circles; the rest remains of the contraction within clusters.

Not tested: the smooth gate; the rule inside the library (the filter is a hook in the simulator); other sizes of point sets
(thousands of points); `size_normalization="total"` for sparse points other than the cities; the effect on the flow-density layout;
runtime.
