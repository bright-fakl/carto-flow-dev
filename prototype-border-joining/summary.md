---
title: "Joining borders by distance, once per open edge"
description: One joining step for the plane and the sphere in place of the grid-cell tidy-up; no shared border is lost on any tested input
kind: pr
pr: 470
url: https://github.com/bright-fakl/carto-flow/pull/470
branch: fix/compaction-join-borders
base: main
topic: infra
project: carto-flow
issue: 460
date: 2026-12-25
related: map-model-step8-junction-pr, map-model-step8-coast-share-pr, map-model-plan
before: points merged by grid cell, points inserted ring by ring; a separate implementation for the sphere
after: fix/compaction-join-borders @ 50a256a (the figures were made from the prototype, which has the same joining step)
inputs: world countries, US states (current and before PR 459), census states and counties, generated maps, inexact copies
---

Proposed as a prototype and adopted. [PR 470](https://github.com/bright-fakl/carto-flow/pull/470) replaces PR 463, and
PR 464 is now based on it. Below, *prototype* is the joining step of PR 470, and *PR 463* is main with PR 463.

## Design

An edge that one ring uses is **open**: it is coast, or a border that the two neighbors store differently. An edge that
two rings use is complete. Joining works on the open edges, their points, and edges shorter than the tolerance. The
tolerance is 2e-7 of the map extent in the plane (about 1 m for the US states) and 1 m on the sphere.

1. **Points within the tolerance become one.** All points of a group are within the tolerance of each other, so chains do
   not merge. Two points of one region join only along an edge of that region, which leaves needles and narrow necks.
2. **A point on an open edge is inserted into it.** An open edge has one ring, so each edge is divided once, and a
   complete border is never divided. A point of a region that runs along the edge on the same side (an overlap) is not
   inserted.
3. **Repeated points and spurs** (a, b, a) are removed.

The step is `carto_flow._map.join.join`, used by the planar mesh and by the sphere path. The two surfaces differ in one
function, `locate` (distance to an edge's line, and whether a point is between its ends). It replaces the grid-cell
merging, `_split_t_junctions`, `_clean_ring`, the guard of PR 463 and the separate sphere joining. PR 464 sits on it
unchanged: the coast share is measured on the output of this step.

## Toy inputs

The tolerance is drawn large. Green: used by two regions. Red: used by one. Magenta: used by more than two.

![Toy inputs](joining.png)

## What the information about edges decides

- **How many rings use an edge** does most of the work. It settles the case of PR 463 without a guard: the long border is
  complete, so nothing is inserted into it.
- **Edge direction** decides one case in these tests: an overlap whose borders run the same way. Removing the test
  changed no other count. It cannot tell a narrow strait from a border stored twice, since both run in opposite
  directions.
- **Region identity** keeps needles and necks. It changed no count in the maps below; unit tests cover it.
- One pass of insertion was enough in every test.

## Shared borders and edge use

Counts on the joined rings, as main / main with PR 463 / prototype. *Lost*: a border that the input stores identically
on both sides and that is no longer used by two rings. *>2*: edges used more than twice. *Unmatched*: edges used once
that lie within the tolerance of another region.

| Input | Lost | >2 | Unmatched |
|---|---|---|---|
| world countries | 4 / 0 / 0 | 2 / 0 / 0 | 8 / 0 / 0 |
| US states, EPSG:5070 | 1 / 0 / 0 | 1 / 0 / 0 | 2 / 0 / 0 |
| US states before PR 459 | 3 / 0 / 0 | 2 / 0 / 0 | 3 / 0 / 0 |
| US counties | 2 / 0 / 0 | 2 / 0 / 0 | 4 / 0 / 0 |
| US states lon/lat, census states | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 |
| 500 maps with the PR 463 pattern | 499 / 0 / 0 | 499 / 0 / 0 | 998 / 0 / 0 |
| 200 jittered-grid maps, exact | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 |
| US states, 1 cm per region | 0 / 0 / 0 | 1 / 0 / 0 | 14 / 8 / 0 |
| US states, 1 cm per vertex | 0 / 0 / 0 | 0 / 0 / 0 | 16 / 12 / 0 |
| census states, 1 cm per vertex | 0 / 0 / 0 | 2 / 2 / 0 | 46 / 46 / 0 |
| 200 jittered-grid maps, inexact | 0 / 0 / 0 | 2823 / 2809 / 0 | 4997 / 4919 / 0 |
| 100 jittered-grid maps, T-junctions | 0 / 0 / 0 | 845 / 844 / 0 | 1458 / 1452 / 0 |
| US states with T-junctions and 1 cm | 0 / 0 / 0 | 2 / 2 / 0 | 10 / 10 / 0 |
| census states with T-junctions and 1 cm | 0 / 0 / 0 | 1 / 1 / 0 | 46 / 46 / 0 |
| two crossing squares | none | none | none; main and PR 463 leave one edge used twice in the same direction |

On the sphere, main has 2 edges used more than twice on the world and 3 on the US states before PR 459; the prototype
has none.

## Compaction results

Area of the difference between input and result, divided by the input area. "Strength 1" is with coast weight 0.

| Input and parameters | main | PR 463 | prototype |
|---|---|---|---|
| US states, default | 0.148 | 0.149 | 0.153 |
| US states, strength 1 (exact borders) | 1.650 | 1.259 | 1.197 |
| the same, 1 cm per region | 0.271 | 0.272 | 1.197 |
| the same, 1 cm per vertex | 0.847 | 0.957 | 1.169 |
| the same, T-junctions and 1 cm | 0.254 | 0.254 | 1.205 |
| US before PR 459, default | 0.146 | 0.151 | 0.151 |
| US before PR 459, strength 1 | 0.916 | 1.201 | 1.205 |
| the same, 1 cm per vertex | 0.003 | 0.003 | 1.204 |
| census states, strength 1 (exact borders) | 0.979 | 0.979 | 0.940 |
| the same, 1 cm per vertex | 0.216 | 0.216 | 0.930 |
| the same, T-junctions and 1 cm | 0.450 | 0.450 | 0.861 |
| world, default | 0.308 | 0.317 | 0.333 |
| world, strength 1 | 1.040 | 1.091 | 1.087 |
| world, sphere, default | 0.229 | 0.233 | 0.233 |

With inexact copies, the prototype changes the map about as much as with exact borders. (The values of about 0.92 and
0.28 reported in issue 460 are for the US data before PR 459.)

![US states](us_states.png)

![Inexact copies](us_inexact.png)

![Europe](europe.png)

![US states with two needles](needles.png)

### How much of the difference on exact inputs is from the joining

Per region, prototype against PR 463: median 0.5 % and largest 10 % (US, default), 2 % and 40 % (world, default).

- The prototype merges every pair within the tolerance, where main merges points of one grid cell. On exact data it has
  11 points fewer on the world and 7 fewer on the US states.
- Results are also sensitive to small numerical differences. Census states have the same joined edges in all three
  variants, yet the prototype differs from main by 0.2 % (median) and 11 % (largest) at default parameters. Moving the
  input by 1 micrometer changes the US result by 0.3 % (median, default), and census at strength 1 by 5 % (median) and
  129 % (largest, a region that moved).
- The increase of the world value from 0.317 to 0.333 is within the sensitivity of the run. With the input moved by
  1 mm, PR 463 gives 0.317, 0.315 and 0.335, the prototype 0.333, 0.333 and 0.331, and the prototype without joining
  short edges 0.336, 0.332 and 0.333. The two join differently at borders of a few meters (36 points only with PR 463,
  25 only with the prototype); the change was not traced to one of them.

## Run time

Joining alone, in ms (single runs):

| Input | main | PR 463 | prototype |
|---|---|---|---|
| world | 51 | 66 | 38 |
| US counties | 790 | 963 | 395 |
| census states | 111 | 204 | 83 |
| census states, 1 cm per vertex | 131 | 217 | 357 |

It is faster on exact data and slower when most borders are open, because points are grouped in a Python loop. Compaction
run times show no consistent change (world, default: 47, 54 and 62 s; US states, strength 1: 9, 8 and 4 s).

## Tests

For PR 470 the full test suite passes (4570 passed, 2 skipped, 4 xfailed), with new tests for the joining rules and
for partly overlapping borders, among them a grid of regions where copies differ at every vertex and junction. mypy and
pre-commit pass.

## Partly overlapping borders

Two neighbors whose copies of a shared border differ, so that they overlap (purple) in places. The script is
`make_partial.py`.

![Partly overlapping borders](partial.png)

| Case | Offset | Main | Prototype |
|---|---|---|---|
| any of the four | 0.9 x the joining distance or less | overlaps stay; 0 to 100 % of the border shared | no overlap; 100 % shared |
| any of the four | 3 x the joining distance | overlaps stay; 0 to 60 % shared | overlaps stay; 0 % shared |

Beyond the joining distance neither repairs the input, and the warning that the coverage does not match is raised. Main
reaches twice the distance when it adds a point to an edge, so in the last case it still joins part of a border that
the prototype leaves apart. Partial overlaps where three regions meet were not tested.

## What the design does not solve

- **A strait or gap narrower than the tolerance is closed** and becomes a shared border. Geometry, direction and region
  identity look the same as for a border stored twice. The prototype reaches farther here than main: all pairs within the
  tolerance, not only those in one grid cell.
- **Copies that differ by more than the tolerance stay unjoined.**
- **Overlaps wider than the tolerance** are left as they are.
- **A region narrower than the tolerance collapses** and is returned empty.
- **Needles stay** as thin needles. They did not stall the solver in the runs above.
- **The solver stall of issue 460 remains** for borders longer than the tolerance. In the issue's minimal example, a
  border of 2.5e-5 is now joined away (change 0.069 instead of 0.011); one of 1e-4 still stalls (0.011).
- **The coverage warning** about edges that do not match is still given for inexact inputs, although their borders are
  now joined.
- **The result is not checked at run time.** Overlapping input can legitimately use an edge more than twice, so the
  counts above are a test, not an assertion.

## Scripts

`make_figures.py` draws the figures and `measure.py` computes the counts and join times. Both say at the top how to run
them.
