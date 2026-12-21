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

## Follow-up: position-only edge rules (issue 372)

Base: origin/main after the merge of PR 348. Scripts: h2.py (rules as a hook in the simulator), b1.py (edge-length
distribution), b2.py (battery), b3.py (outline versus whole earth at equal symbol areas), c1.py (MST factor sweep), c2.py
(local-median failure, pole crossings), fig3.py. Logs b2_*.log, b3.log, c1.log. Figures: `fig_edge_lengths.png`,
`fig_position_rules.png` (input points black, paths red, final circles blue).

Distribution of edge lengths (243 cities): there is no gap. Graph edges: quantiles 10/25/50/75/90/95/99/100 = 1.5/3.2/6.0/
9.6/16.1/20.9/65.3/83.8 degrees. MST edges (242): median 3.9, upper tail 12.0 ... 13.4, 15.2, 17.1, 18.0, 19.4, 21.1, 32.4.
The largest jump in the sorted log lengths of the graph edges is a factor 1.4 (at 39 degrees), in the MST 1.5 (at 21);
the MAD scale of the log lengths is 0.83 (a factor 2.3). The lengths are a continuous heavy-tailed spread. The cut at the
largest jump keeps 405 of 415 edges.

Edges that cross the pole: none. For the 243 cities no arc reaches 85N, and none peaks above 70N more than 5 degrees above
both of its ends (only two cities lie north of 60N).

Results (243 cities, `max`; mean latitude of the points 18.1; Am/Eu/Af/As = end mean latitude/longitude of the regions,
points: Am 12/-77, Eu 48/17, Af 7/22, As 16/115). J = Jaccard overlap of the kept edges, `max` against `total`.

| rule | edges | dlat | mean lat circles | median shift (radii) | Europe cities: vs unfiltered (radii) | J |
| --- | --- | --- | --- | --- | --- | --- |
| none | 415 | +22.3 | 40.4 | 15.5 | 0 | 1 |
| gap <= 3 radius sums | 322 | +6.3 | 24.4 | 4.5 | 0 | 0.82 (0.78 uniform, 0.85 213 cities) |
| nn: length <= 2 x larger nn distance | 341 | +12.0 | 30.1 | 8.1 | 2.8 | 1 |
| nn: <= 3 x larger nn | 388 | +16.2 | 34.3 | 12.0 | 0 | 1 |
| nn: <= 3 x smaller nn | 269 | +9.6 | 27.7 | 6.0 | 5.1 | 1 |
| MST: <= 2 x median MST edge | 263 | +3.1 | 21.2 | 2.4 | 3.3 | 1 |
| MST: <= 3 x | 334 | +7.8 | 25.9 | 5.2 | 1.8 | 1 |
| MST: <= 4 x | 368 | +10.6 | 28.7 | 7.0 | 0 | 1 |
| MST: <= 5 x | 389 | +11.5 | 29.6 | 8.8 | 0 | 1 |
| upper 10 % of lengths | 373 | +10.8 | 28.9 | 7.3 | 5.0 | 1 |
| median + 2 MAD (log) | 403 | +14.7 | 32.8 | 10.3 | 0 | 1 |
| median + 3 MAD (log) | 413 | +21.9 | 39.9 | 15.3 | 0 | 1 |
| cut at largest MST jump | 405 | +14.5 | 32.5 | 9.9 | 2.4 | 1 |
| local MST scale, 2 x / 3 x | 381 / 399 | +14.8 / +17.8 | 32.9 / 35.9 | 10.9 / 13.1 | 4.2 / 0 | 1 |
| local median edge, 2 x | 369 | +14.2 | 32.2 | 10.1 | 14.3 | 1 |

A position-only rule has J = 1.00 (confirmed in every run); the gap rule does not (0.82 to 0.78).

US state points (US outline, sphere and plane): every position-only rule with a factor >= 3 (nn max, MST, MAD, local MST)
leaves the result identical (0 radii); factor 2 changes it by 0.1 to 0.3 radii; the cut at the largest jump removes 20 of 88 edges
and changes it by 1.3 radii. Uniform random sphere control: MST x5 and MAD rules change nothing; MST x3 changes 4.3 radii;
there is no preferred direction (the mean vector is short). Cluster plus 10 outliers: every rule changes the result by
2 to 6 radii, mean-latitude change -2.9 unfiltered, between -2.8 and -8.9 filtered, i.e. no systematic gain.

Which rules satisfy the criteria (J = 1, dense data unchanged, ocean bridges removed): none satisfies all three well.
- Dense data unchanged requires a factor that leaves Europe's 87 edges in place (MST >= 4, nn max >= 3, MAD, local MST x3); Europe
  responds to the removal of as few as 2 edges (MST x3: 1.8 radii, MST x2.5: 3.7 radii and the mean direction moves 11 degrees),
  so dense data is only unchanged if no edge is removed.
- Removing the bridges (circles near 25 or lower) requires MST <= 3 x, which touches Europe.
- MST <= 4 x median MST edge is the compromise: it keeps Europe, the US and the uniform control unchanged or nearly so, and reduces the
  cities from +22.3 to +10.6 (mean latitude of the circles 28.7; points 18.1; Americas 26N/67W instead of 52N/19W). It
  removes 47 edges; the Americas no longer move over the Atlantic, but they still move 14 degrees north.

Local-median rule (d): it fails on dense Europe because the scale is the median of the 3 to 5 edges of one point. A point in a tight
cluster (median 1.2 to 1.5 degrees) next to a point in a sparser neighborhood (3 to 5 degrees) gives a land edge of 2.8 to 7.8 degrees
that exceeds twice the smaller median: the 7 removed edges are all of this kind (degrees 3 to 5), not bridges. Using the
larger of the two scales and an MST-based scale (local MST scale x3) leaves Europe unchanged but then also removes little of the
cities (+17.8), because in the sparse regions the local scale itself is large.

Outline versus whole earth (213 cities inside the world outline, `max`; points mean latitude 19.7):
- whole earth, own sizes, no filter: circles 41.2; Americas 51N/22W; Asia 47N/81E.
- outline boundary (edges 357 -> 240), own sizes (mean radius 0.98 degrees): circles 30.8; Americas 24N/68W; Asia 34N/95E.
- whole earth with the radii scaled to the outline's (mean radius 0.98 instead of 1.90 degrees, areas x0.27): circles 46.8;
  Americas 55N/22W; Asia 51N/71E.
So at equal symbol areas the outline lowers the circles' mean latitude from 46.8 to 30.8: the edge effect is about 16 degrees; smaller symbols alone add
5.6 degrees (41.2 -> 46.8). With the outline, the Americas and Asia no longer move over the oceans; Africa still moves from 7N to
24N and Asia from 16N to 34N inside their landmasses. Filters on top of the outline: MST x3 30.8 -> 28.0, MST x5 30.1, gap <= 3
23.9, nn max x2 28.2. At equal areas on the whole earth the MST x3 rule gives 32.7 (not 26.8): smaller symbols contract more even
after the bridges are cut. So the filter adds little on top of an outline; the outline is the better remedy where it exists.

Recommendation: no position-only rule works cleanly (continuous spread of edge lengths; dense data is sensitive to a
few edges). Options: (1) document the outline as the remedy for sparse points over several landmasses, leave the layout unchanged; (2)
add a warning when the neighbor graph of the points holds long edges; for instance when the longest MST edge exceeds a factor of the
median MST edge, or a share of edges exceed it (for the cities the largest MST edge is 32.4 degrees, 8.3 times the median MST edge; the ratio for the dense sets was not computed)
- not measured as a rule, listed for the decision; (3) MST <= 4 x as a filter, accepting a partial reduction (+22 -> +11).

Not tested: a warning threshold on real data sets beyond these; the gap rule with another size definition than `max` and `total`; the rule in
the library; sets of thousands of points; the smooth gate; runtime; seam-crossing edge counts.

## Follow-up: structural rules on the neighbor graph (issue 372)

Scripts: rules2.py (rules), h2.py (hook), e1.py (analysis of the 243 cities), d2.py and parse.py (battery and table), e2.py (figure).
Logs d2_*.log. networkx 3.7 was installed into a scratch directory (nxlib), not into the project environment; Ollivier-Ricci is
implemented with scipy linprog (alpha 0.5, hop distances); Forman with triangles. Figure `fig_structural.png` (top: edges colored by
betweenness and by Ollivier-Ricci curvature, ocean edges dotted; bottom: before and after the Ollivier rule, input points black).

Ocean edges here = edges with at least half of the great-circle arc outside the country outline (126 of 415; median length 8.1
degrees against 5.0 for the others; 171 touch the outside at all). Many are short coastal edges (Doha-Manama, Beirut-Nicosia),
so this class overstates the harmful long bridges.

How well do the metrics separate ocean edges from land edges (probability that a random ocean edge scores above a random land
edge; 0.5 = no information): edge length 0.66; circumradius of adjacent Delaunay triangles 0.63 to 0.65; betweenness by
length 0.46; betweenness by hops 0.51; Forman (negative) 0.44; 1 - Jaccard 0.44; Ollivier-Ricci 0.49. None identifies the
bridges. Reason: the Gabriel graph is a planar subgraph of a triangulation of the sphere, every ocean edge sits in 0 to 2
triangles like land edges (ocean edges with 0/1/2 shared neighbors: 53/62/11; 203 of 415 edges have none), and the oceans
are filled with island and coastal points, so the graph has no clean cut between landmasses.

Betweenness: the top 30 (by length) hold 16 ocean edges, the top 30 (by hops) 12. The top edges are chokepoints, not the
long bridges: Praia-Dakar, Georgetown-Paramaribo, Rabat-Casablanca (0.8 degrees), Port-of-Spain-Georgetown, Paramaribo-Praia
(32.4 degrees, the Atlantic link), Ashgabat-Dushanbe, Bishkek-Urumqi, Beirut-Nicosia, Ankara-Istanbul, Reykjavik-Ottawa
(34.7 degrees, the other Atlantic link). Only a few of the real bridges rank high. The log of the betweenness has no heavy tail:
median + 2 or 3 MAD removes no edge.

Girvan-Newman (hop betweenness, partition of maximal modularity): modularity 0.79, 12 or more components of 14 to 34 cities
(Central Asia/India 34, Central Africa 24, Western Europe 22, Caribbean and Central America 22, Pacific islands 21, West Africa
21, Middle East 20 ...). They are regions, not continents; the first splits are Ashgabat-Dushanbe, Muscat-Dubai,
Wellington-Auckland, Lisbon-Madrid, Khartoum-Cairo, Panama-San Jose. Louvain at resolution 0.5/1/2: 8/11/18 communities, of which
the edges between them are 38/51/71, 12/17/19 of them ocean edges (the rest land); greedy modularity: 11 communities. They
also cut dense land edges.

Results (243 cities, `max`, points' mean latitude 18.1; "diff" = mean difference of the result against unfiltered, in radii;
J = Jaccard overlap of the kept edges, `max` against `total`: 1.00 for every rule, confirmed). Earlier: none +22.3 (circles 40.4);
gap <= 3 +6.3 (sizing-dependent); MST <= 4x +10.6; outline 30.8 against 41.2.

| rule | edges 243 | dlat | circles lat | Americas end | med shift | J | Europe diff | US sphere / plane diff | uniform diff | cluster diff | 213 whole-earth circ (br/land removed) | 213 outline circ |
| None | 415 | +22.3 | 40.4 | 52/-19 | 15.5 | 1.00 | 0.0 | 0.0 / 0.0 | 0.0 | 0.0 | 41.2 (0/0) | 30.8 |
| ('mst', 4) | 368 | +10.6 | 28.7 | 26/-67 | 7.0 | 1.00 | 0.0 | 0.0 / 0.0 | 0.0 | 3.5 | 29.3 (24/6) | 30.0 |
| ('bql', 0.05) | 394 | +20.0 | 38.1 | 46/-43 | 14.1 | 1.00 | 3.6 | 0.3 / 0.2 | 4.2 | 3.1 | 40.9 (8/10) | 29.5 |
| ('bql', 0.1) | 373 | +19.2 | 37.2 | 45/-47 | 13.9 | 1.00 | 3.3 | 0.6 / 0.3 | 4.9 | 2.6 | 41.7 (15/21) | 29.0 |
| ('bqh', 0.1) | 373 | +13.2 | 31.3 | 32/-63 | 8.0 | 1.00 | 17.4 | 0.5 / 0.4 | 3.9 | 2.9 | 29.7 (11/25) | 29.3 |
| ('bcl', 2) | 415 | +22.3 | 40.4 | 52/-19 | 15.5 | 1.00 | 0.0 | 0.0 / 0.0 | 0.0 | 2.6 | 41.2 (0/0) | 30.8 |
| ('bcl', 3) | 415 | +22.3 | 40.4 | 52/-19 | 15.5 | 1.00 | 0.0 | 0.0 / 0.0 | 0.0 | 0.0 | 41.2 (0/0) | 30.8 |
| ('bch', 3) | 415 | +22.3 | 40.4 | 52/-19 | 15.5 | 1.00 | 0.0 | 0.0 / 0.0 | 0.0 | 0.0 | 41.2 (0/0) | 30.8 |
| ('gn',) | 367 | +11.2 | 29.2 | 25/-67 | 9.3 | 1.00 | 3.7 | 1.1 / 1.2 | 5.1 | 4.5 | 30.2 (19/23) | 28.5 |
| ('forman', None) | 104 | +4.4 | 22.5 | 18/-72 | 2.5 | 1.00 | 6.0 | 1.6 / 1.6 | 3.8 | 5.4 | 23.6 (85/190) | 22.1 |
| ('ollivier', 0.0) | 209 | +4.9 | 23.0 | 19/-71 | 3.2 | 1.00 | 4.5 | 0.9 / 0.7 | 3.7 | 7.4 | 24.4 (62/117) | 24.4 |
| ('tri0',) | 212 | +5.2 | 23.3 | 18/-72 | 3.0 | 1.00 | 5.5 | 0.8 / 0.9 | 6.2 | 4.4 | 25.1 (56/130) | 22.3 |
| ('jac', 0.2) | 152 | +4.9 | 22.9 | 18/-72 | 2.8 | 1.00 | 4.1 | 1.2 / 1.2 | 3.8 | 6.5 | 24.1 (65/163) | 21.7 |
| ('alpha', 3, 'hi') | 379 | +13.4 | 31.4 | 28/-65 | 8.5 | 1.00 | 3.4 | 0.4 / 0.2 | 0.0 | 3.5 | 31.8 (24/16) | 29.4 |
| ('alpha', 3, 'lo') | 394 | +12.6 | 30.7 | 26/-67 | 9.2 | 1.00 | 0.0 | 0.0 / 0.0 | 0.0 | 3.1 | 29.7 (20/3) | 29.7 |
| ('comm', 'louvain', 1.0, '1') | 364 | +13.1 | 31.1 | 32/-55 | 10.4 | 1.00 | 3.6 | 1.0 / 1.1 | 5.1 | 4.7 | 27.2 (14/27) | 28.8 |
| ('comm', 'louvain', 0.5, '1') | 377 | +12.6 | 30.6 | 33/-53 | 10.2 | 1.00 | 3.2 | 1.1 / 1.1 | 6.7 | 3.4 | 28.4 (10/16) | 29.3 |
| ('comm', 'greedy', 1.0, '1') | 370 | +10.8 | 28.9 | 30/-53 | 9.9 | 1.00 | 4.3 | 1.2 / 0.9 | 6.0 | 3.3 | 30.4 (15/23) | 28.7 |
| ('beta', 1.25) | 367 | +22.1 | 40.2 | 51/-26 | 14.9 | 1.00 | 2.5 | 0.5 / 0.2 | 3.6 | 2.5 | 39.3 (16/22) | 29.8 |
| ('beta', 1.5) | 336 | +19.5 | 37.5 | 47/-29 | 13.8 | 1.00 | 2.6 | 0.7 / 0.6 | 4.0 | 3.1 | 38.5 (27/37) | 29.4 |
| ('beta', 2) | 284 | +18.0 | 36.1 | 44/-49 | 11.6 | 1.00 | 4.4 | 0.8 / 0.7 | 4.5 | 3.6 | 35.0 (48/60) | 28.7 |

(The bridges removed / land removed column was dropped here; for the 213 whole-earth case with the outline-defined edge classes: MST 4x
24/117 bridges, 6/240 land; Ollivier 62/117 and 117/240; Girvan-Newman 19/117 and 23/240; Louvain 14/27; beta 2 48/60.)

Reading:
- betweenness rules do nothing (MAD) or remove chokepoints (top 5 or 10 %): +20 and +19, the Americas stay at 46N/43W; the
  hop version with 10 % changes Europe by 17 radii.
- Rules that thin the graph strongly (Forman >= 0, Ollivier >= 0, edges in a triangle, Jaccard >= 0.2) reduce the drift to +4.4
  to +5.2 (Americas 18 to 19N/72W; circles 22.5 to 23.3), but keep only 104 to 212 of 415 edges and change dense data: Europe by 4.1 to
  6.0 radii, US by 0.7 to 1.6, uniform by 3.7 to 6.2, cluster by 4.4 to 7.4. They act by removing the attraction (as the
  centroid layout without forces), not by finding bridges: the 213-city whole-earth case removes 62 to 85 of 117 bridges and also 117
  to 190 of 240 land edges. The thresholds are natural (0 curvature, no triangle), but the Forman threshold of 0 is not tied to bridges: most
  edges of a triangulation have negative curvature.
- Girvan-Newman with maximal modularity (a threshold-free rule) and Louvain at resolution 1 reduce to +11 to +13 (Americas at 25N/67W
  and 32N/55W) and change Europe by 3.6 to 3.7 radii and uniform by 5.1.
- alpha (circumradius of the adjacent triangles, factor 3 of the median): the smaller circumradius is equivalent to a length rule
  (+12.6, Europe unchanged); the diametral-circle radius of a Gabriel edge is its half-length, so the alpha test of the Gabriel
  edges is the length rule again.
- beta-skeleton: 1.25, 1.5, 2 keep the bridges (Americas 51/26W, 47/29W, 44/49W; mean lat of circles 40.2, 37.5, 36.1), as the
  relative neighborhood graph did.
- Against the earlier rules: MST <= 4x median MST edge (+10.6, Europe, US, uniform unchanged) is still the only rule that leaves the dense sets
  unchanged; its parameter 4 was chosen on Europe.

Answer: no structural metric identifies the ocean bridges (separation 0.44 to 0.51); those that cut a lot do so by removing
the attraction in general and change dense data. None satisfies all criteria. A rule with a natural parameter (curvature 0, no triangle,
maximal modularity) changes the dense sets by 3.6 to 6 radii; a rule that leaves them unchanged (MST x4, alpha 3 lower) has a parameter
that was tuned on the data and removes only part of the drift.

Recommendation unchanged: document the outline as the remedy for sparse points over several landmasses (circles 30.8 against 41.2 at
the same points, 16 degrees from the edges at equal symbol areas), add a warning where the neighbor graph holds long edges
(the cities: longest MST edge 8.3 times the median), and do not filter. A filter is optional (MST x4) at a partial effect.

Not tested: Ollivier-Ricci with other idleness or length-weighted distances; Forman without triangles; weighted betweenness
in the Girvan-Newman loop (hops only); communities with other seeds (seed 0 only); the stability of the communities under a change of
sizes (position-only, identical by construction); rules inside the library; larger point sets; runtime of the curvature rules
(Ollivier took minutes per set, 400 LPs).
