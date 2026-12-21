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
