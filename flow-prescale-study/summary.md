---
title: "Flow-based pre-scaling study"
description: Prototype of a pre-scaling phase in which every group of touching regions moves by a similarity (scale to its target area, plus drift) and close groups are pushed apart by a least-distance program, with points in the water carried by a field that matches every coast. World (flat and sphere) and US states with Alaska, Hawaii and Puerto Rico, against no pre-scaling and today's prescale_components. Look at the overlaps after today's pre-scaling (red), the offshore points, and the shape panels.
kind: exploration
topic: flow
project: carto-flow
issue: 135, 272
related: pr134-prescale-landmarks, sphere-prescale-pr, sphere-prescale-points-pr
date: 2026-12-12 05:15
after: scratch prototype (prescale_flow.py, sphere_flow.py) on carto-flow main @ ea4db82; the library is unchanged
inputs: load_world() in Mollweide (ESRI:54009, densified to 50 km), 177 regions, 25 groups; load_us_census(contiguous_only=False) in US National Atlas Equal Area (EPSG:9311), 52 regions, 4 groups; load_world() on the sphere (to_plane, domain="sphere"); four synthetic cases. MorphOptions defaults (grid 256, n_iter 500) for every morph.
status: led-to
closed: 2026-12-22 00:00
---

## Question

`MorphOptions(prescale_components=True)` scales every group of touching regions to its target area in one jump.
Points outside every region stay where they are (#135), and on flat maps growing groups overlap their neighbors (#272).
Can a short flow do the same scaling, keep groups apart, and carry offshore points with their coasts, without
producing thin shapes?

## What the prototype does

Acceptance criterion: a group with open water around it must end as a similarity copy of itself; a group near
another may move or grow less, but must not be deformed or thinned.

1. **Groups move by similarities only.** Each group g has four unknowns per step: scale rate `s_g`, rotation rate
   `omega_g` and translation `d_g`. Its velocity is `v(x) = s_g (x - c_g) + omega_g J (x - c_g) + d_g`. The target
   is pure scaling at `s* = ln(target scale / current scale) / (remaining time)` over a pre-scaling time of 1, no
   rotation, no translation. Each step moves the group exactly, so every group is a similarity of its input at
   every step. Regions that share a border are in the same group (`compute_connected_components`).
2. **Contact is avoided by a least-distance program, not by blending in the solver's flow.** The first version of
   the idea faded the scaling toward the solver's velocity near other groups. The solver's velocity is exactly
   what thins large low-density regions, so that version could not meet the criterion. Instead, the boundaries
   are sampled (all vertices plus points at spacing `h = witness_radius / 8`, finer in groups that grow, so the
   spacing never exceeds `h`). Every sample closer than `witness_radius` (2 % of `sqrt(total area)`) to another
   group gives a witness pair (a, b) with gap `delta`. The constraint is that the pair closes no faster than
   `kappa (delta - delta_min)`, with `kappa = 3` and `delta_min` = the larger current sample spacing of the two
   groups. The program finds the smallest change of `(s, omega, d)` from the target, in kinetic energy, that meets
   all constraints. The weights are 100 x the polar moment for scale, 10^4 x the polar moment for rotation and
   the area for translation, so close groups drift apart first, grow less second and spin last. The scale rate
   may move only toward 0: a group can grow or shrink less than its target, never the other way. It is solved
   exactly as a least-distance problem with NNLS (Lawson and Hanson); the largest constraint violation seen is
   3e-14.
3. **Step size.** There are 30 nominal steps. A step is shortened so that no witness pair closes more than half
   its margin `delta - delta_min`, and no sample outside the witness band closes more than half its distance to
   the band (37 steps on the flat world, 42 on the sphere with growth).
4. **Points in the water** (landmarks, displacement coordinates, probes) move with `v = f u`. Here `u` is the
   inverse-distance blend of the group fields, with weight `d_g^-2`, so the nearest coast dominates. `f` fades
   to zero away from the groups: `f = F / (1 + F)` with `F = sum (R_g / d_g)^2`, where `R_g` is the radius of a
   disk of the group's current area. On every coast `v` equals the coast's velocity. One step applies the blended
   exact step maps of the groups, so a point next to a coast follows it exactly even when the coast contracts by
   20 % in one step; a midpoint rule left 12 of 1926 world probes on Antarctica. Points inside a group move with
   its similarity.
5. **Far field: zero.** Water far from every group does not move during the pre-scaling. Two alternatives were
   rejected. The solver's field would make the phase a partial morph. A harmonic extension on the grid matches
   the coasts only to within a grid cell, so points within a cell of a coast could cross it. The
   inverse-distance field needs no grid, matches the coasts exactly, decays over a length tied to each group's
   size, and carries over to the sphere with chord distances. It was not compared against a harmonic extension.
6. **Sphere** (`sphere_flow.py`). The same construction on the unit sphere. Scaling is the azimuthal equal-area
   scaling of `sphere_prescale.py` (`sin(t'/2) = f sin(t/2)`, velocity `s (p cos t - c) / cos^2(t/2)`). Drift and
   spin are one rotation of the sphere, `omega x p`, so there are still four unknowns per group. Distances are
   chords. The result is written back into `SphereRings` as `prescale_sphere` does. Offshore points are not
   handled on the sphere, because the sphere morph has no probes.

After the pre-scaling, the normal morph runs with the target density of the input
(`morph_geometries(pre_scaled, values, target_density=...)`). "Today's" variant is
`MorphOptions(prescale_components=True)`; its state after the pre-scaling is recomputed with
`prescale_connected_components` and `scale_points`, as `morph_geometries` does.

## Guaranteed and observed

- **Guaranteed by construction:** every group is a similarity of its input after the pre-scaling, apart from
  rounding. In the flat cases, intersection over union after similarity alignment is 1.000 for every tracked
  region and group (0.998 for Japan, limited by the 0.04 degree resolution of the rotation search). A group that
  meets no constraint reaches its target area exactly.
- **Guaranteed at the samples:** the program is solved exactly, so at the start of a step no witness pair closes
  faster than `kappa (delta - delta_min)`. Two polylines whose vertices are at most `delta_min` apart along each
  line cannot cross while every vertex pair is at least `delta_min` apart: crossing segments would put an
  endpoint of each within `delta_min / 2` of the crossing.
- **Not proved:** the gap stays above `delta_min` between the start and the end of a step. The step rule bounds
  this only to first order; rotation and scaling are not linear over a step. A pair that starts closer than
  `delta_min` is outside the lemma: two squares 0.01 apart, with `delta_min` = 0.025, ended with 0.2 % of their
  area overlapping.
- **Observed:** no new overlap after the pre-scaling or at the end in any real input: flat world, US, sphere with
  growth. No offshore probe (1926 world, 2000 US) ends on land, after the pre-scaling or at the end.
- **Points:** the water field is continuous and equals the coast velocity on every coast. In continuous time a
  point in the water stays in the water. With discrete steps this is observed, not proved.

## Measurements

Overlap is the total pairwise intersection area of regions as a share of the total area (the input has 1e-8 on
the world). Shape: intersection over union (IoU) against the input after the best similarity alignment;
elongation is the square root of the ratio of the principal second moments (1 for a disk); "inscribed" is the
radius of the largest inscribed circle over the radius of the equal-area disk. Thinning shows as elongation up
and inscribed down. Probe ratio: distance to the probe's own group after the pre-scaling, divided by the start
distance times the group's scale factor; 1 means the point kept its place relative to the coast.

### Flat world (Mollweide)

| | no pre-scaling | today's pre-scaling | flow-based |
|---|---|---|---|
| overlap after pre-scaling | - | 2.0 %, 22 pairs | 1e-8 (as input) |
| overlap at end | 3e-6, 1 pair | 64.6 %, 22 pairs | 7e-9 |
| morph: iterations, status | 500, not converged | 150, stalled | 500, not converged |
| mean / max area error at end | 8.6 % / 5842 % | 15.4 % / 4901 % | 1.35 % / 17.3 % |
| pre-scaling time / total time | 0 / 0.55 s | 0.02 s / 0.51 s | 14.9 s / 15.6 s |
| Antarctica IoU / elongation / inscribed at end (input 10.1 / 0.34) | 0.010 / 25.3 / 0.04 | 0.905 / 9.5 / 0.35 | 0.953 / 10.0 / 0.34 |
| Greenland at end (input 2.63 / 0.61) | 0.089 / 37.2 / 0.11 | 0.828 / 3.1 / 0.55 | 0.785 / 3.4 / 0.54 |
| Australia at end (input 1.50 / 0.71) | 0.224 / 4.1 / 0.27 | 0.767 / 2.1 / 0.68 | 0.764 / 2.1 / 0.66 |
| Taiwan at end (input 3.02 / 0.60) | 0.647 / 1.6 / 0.77 | 0.568 / 1.2 / 0.92 | 0.819 / 2.9 / 0.63 |
| Japan at end (input 2.34 / 0.48) | 0.461 / 2.1 / 0.50 | 0.326 / 1.3 / 0.85 | 0.475 / 3.4 / 0.47 |
| Russia at end (input 4.30 / 0.42) | 0.276 / 8.7 / 0.31 | 0.262 / 12.2 / 0.25 | 0.142 / 11.2 / 0.22 |
| Canada at end (input 2.30 / 0.52) | 0.202 / 5.1 / 0.20 | 0.116 / 6.7 / 0.16 | 0.150 / 5.7 / 0.16 |
| Alaska (part of USA) at end (input 5.15 / 0.40) | 0.567 / 6.5 / 0.36 | 0.557 / 6.7 / 0.41 | 0.548 / 6.2 / 0.36 |
| probes 25 km offshore: on land after pre-scaling / at end | 0 / 0 | 42 % / 42 % | 0 / 0 |
| probes 25 km: ratio median (10th-90th percentile) | - | 10.1 (0.95-60757) | 1.004 (0.94-1.07) |
| probes 200 km: on land / ratio median (10th-90th) | 0 / - | 27 % / 2.15 (0.26-7653) | 0 / 1.04 (0.69-1.99) |

Groups the program changed (scale reached / target, drift of the center): Taiwan 1.39 / 3.63 and 576 km,
Philippines 1.78 / 2.66 and 569 km, Japan 1.79 / 2.45 and 972 km. Sri Lanka, Ireland and the UK, Puerto Rico,
Hispaniola, Jamaica and Cuba reach their targets and drift 160-690 km away from the main group. The largest
rotation is Taiwan, 4.4 degrees; all others are below 0.4 degrees. The smallest gap reached is 0.19 of a pair's
gap when it first became a witness. The program has up to 631 witness rows.

In an earlier run with a cheap rotation (weight 10 instead of 10^4), Taiwan spun instead of drifting. Every
group then came closer to its target and the morph converged in 466 iterations at 9.98 % maximum error. The
spin is a similarity, but rotating an island by tens of degrees is not acceptable on a map, so the expensive
rotation is the one reported.

### US states with Alaska, Hawaii and Puerto Rico

The four groups (contiguous states, Alaska, Hawaii, Puerto Rico) are far apart, so no constraint is active. The
regions after the flow-based pre-scaling are today's, to rounding, and so is the morph: 58 iterations, converged,
1.02 % / 5.62 % mean / max error, against 168 iterations and 9.7 % without pre-scaling. Alaska at the end: IoU
0.874 with both pre-scalings, 0.035 without (inscribed 0.63 against 0.10). Hawaii: 0.952 against 0.164.

Only the offshore points differ:

| probes | today: on land | today: ratio median (10th-90th) | flow: on land | flow: ratio median (10th-90th) |
|---|---|---|---|---|
| 10 km | 42 % | 477 (2.3-1292) | 0 | 1.001 (0.96-1.04) |
| 25 km | 41 % | 195 (0.8-513) | 0 | 1.003 (0.91-1.10) |
| 50 km | 37 % | 99 (0.4-266) | 0 | 1.013 (0.79-1.29) |
| 100 km | 16 % | 1.6 (0.11-118) | 0 | 1.008 (0.58-1.93) |

Today's pre-scaling leaves the probes where they are. Probes around Alaska end hundreds of times their offshore
distance from the shrunken coast. The contiguous states (+8.5 % in length), Hawaii and Puerto Rico grow over the
probes next to them. At the end the flow-based probes are at 1.01-1.02 times their scaled distance in the median.
Pre-scaling time: 0.04 s today, 4.3 s flow-based, of which about 0.5 s is for the 2000 test points. The rest is the
search for the nearest other coast, which has no distance limit in this prototype (see
`flow-combined-prescale-study`).

### World on the sphere

| | no pre-scaling | today (shrinks only) | flow, shrink only | flow, with growth |
|---|---|---|---|---|
| overlap after pre-scaling / at end | - / 2e-8 | 8e-11 / 1e-8 | 8e-11 / 1e-8 | 0 / 2e-8 |
| morph: iterations, status | 500, not converged | 280, converged | 280, converged | 239, converged |
| mean / max area error at end | 2.9 % / 506 % | 0.64 % / 9.77 % | 0.64 % / 9.77 % | 1.43 % / 9.74 % |
| pre-scaling time / total time | 0 / 4.6 s | 0.27 s / 1.2 s | 13.0 s / 26.5 s | 20.4 s / 41.2 s |
| Antarctica IoU at end | 0.000 | 0.982 | 0.982 | 0.982 |
| Greenland | 0.017 | 0.760 | 0.760 | 0.767 |
| Australia | 0.264 | 0.776 | 0.776 | 0.762 |
| Japan | 0.458 | 0.445 | 0.445 | 0.588 |
| Taiwan | 0.707 | 0.702 | 0.702 | 0.828 |
| Russia | 0.277 | 0.274 | 0.274 | 0.256 |
| Canada | 0.164 | 0.171 | 0.171 | 0.129 |

With shrinking only, no group comes near another; only Trinidad and Tobago moves, by 15 km. The result is
today's. With growth, the islands next to the main group drift 100-950 km. Taiwan reaches 1.20 of 3.63 and
Japan 1.61 of 2.45. On the sphere, the azimuthal scaling is not a similarity of the shape far from the center.
When the main group grows by 6.3 % in length, Russia and Canada end at IoU 0.955 and 0.910 against their input
after the pre-scaling, with elongation 2.26 and 1.53 (input 2.22 and 1.57) and the same inscribed radius. This
is a small distortion, not a thinning. Antarctica's 0.985 after the pre-scaling is the same in today's
pre-scaling and comes from the same scaling. Shapes are measured in each region's own azimuthal equal-area
projection.

### Synthetic failure cases

| case | today: overlap after pre-scaling | flow: overlap after pre-scaling | flow: scale reached / target | flow then morph: max error |
|---|---|---|---|---|
| island in a bay (bay to 1/4 area, island 3x) | 0.9 % | 0 | bay 0.55 / 0.50, island 1.55 / 1.73 | 7.1 % |
| ring shrinking to 0.3 with an island growing 3x in its hole | 1.8 % | 0 | ring 0.62 / 0.55, island 1.42 / 1.73 | 7.2 % |
| interlocking combs, gaps 0.1 (a third of a grid cell): one grows 3x, one shrinks to 0.3 | 2.9 % | 0 | 1.01 / 1.73 and 0.96 / 0.55 | 4.8 % |
| two squares 0.01 apart (below the sample spacing), both grow 2.5x | 14 % | 0.2 % | both reach the target | 0.0 % |

Today's overlaps are never removed by the morph. It reports convergence after one iteration with zero area
error, because overlapping regions are counted at their own areas. The island in the bay drifts out of the bay.
The nested island cannot leave, so the ring and the island stop short of their targets. The combs cannot move
apart at all, so the pre-scaling leaves them almost unchanged, and the morph then thins the teeth of the
shrinking comb. The two squares start closer than `delta_min`, outside the guarantee, and keep a thin overlap.

## Where thinning still occurs

- **After the flow-based pre-scaling: nowhere in the flat cases.** Every group is a similarity copy, so elongation
  and inscribed radius are unchanged. On the sphere, growing a group as large as Afro-Eurasia plus the Americas
  distorts its far ends slightly (Russia IoU 0.955, Canada 0.910), with no thinning.
- **During the morph after it:** the pre-scaling acts on groups, not on regions inside a group. Russia, Canada and
  the Alaska part of the USA are inside the main world group, which needs only +6 % in length, so the morph alone
  shrinks them and they end thin in every variant. Canada has inscribed 0.16 to 0.20 against 0.52 in the input;
  Russia has elongation 8.7 to 12.2 against 4.3. With the flow-based pre-scaling Russia ends thinner than without
  pre-scaling (IoU 0.142 against 0.276). Mexico, Asia and the islands around them are larger after the
  pre-scaling and press differently on Russia. No pre-scaling of groups can fix this; it needs a change to the
  morph.
- **Interlocking groups** (combs) are not scaled, and the morph thins them as without pre-scaling.
- **Taiwan and Japan** end more elongated than with today's pre-scaling (2.9 against 1.2, and 3.4 against 1.3).
  Today's pre-scaling grows them 3.6x and 2.5x into the continent and the morph rounds them off inside the
  overlap. The flow version stops them short, and the morph grows them in the space it has.

## Failure cases and limits

- **Narrow gaps relative to the grid cell:** the pre-scaling is gridless and keeps gaps of 19 % or more of their
  start. Gaps in the world input are already below a grid cell (UK-France 37 km, cell about 140 km). The morph
  sees them as before.
- **Islands inside bays:** handled by drift (the bay case, and Sri Lanka and Ireland in the world).
- **Nested and interlocking groups** cannot separate. They scale only as far as the gap allows and leave the rest
  to the morph. With gaps below `delta_min` at the start the constraints are infeasible to meet exactly; there is
  no error, but a small overlap can remain.
- **Drift distances are large** for small growing islands: Japan 972 km, Sri Lanka 689 km, Ireland and the UK 650
  km on the flat world. They move as a whole, which is the intended trade (no deformation), but they end far
  from their input position, as they also do in the morph.
- **Groups that cannot reach their target** (Taiwan, Philippines, Japan) leave more work for the morph. The flat
  world morph then does not converge within 500 iterations (17 % maximum error).
- **Zero-value groups:** the target scale is floored at 1e-6 instead of collapsing to a point.

## Recommendation

**Worth implementing.** It replaces the one-jump scaling behind `prescale_components` on both domains and removes
three problems: growing groups overlap their neighbors and stall the morph (#272); offshore landmarks and
displacement coordinates are not moved (#135); and on the sphere groups may not grow. The regions after the
pre-scaling are today's wherever groups do not come close (all of the US, the sphere with shrinking only). Where
they do come close, today's result overlaps and the flow-based result does not. On the flat world the maximum
area error at the end drops from 4901 % (stalled) to 17 %. On the sphere with growth the morph converges in 239
iterations instead of 280.

What the library change would look like:

- `geo_utils/prescale_flow.py` (flat) and `flow_cartogram/sphere_prescale.py` (sphere) with one shared core: the
  boundary samples, the witness search, the least-distance step (NNLS) and the exact group update. About 400-500
  lines with docstrings, plus tests: similarity of every group, no overlap on the synthetic cases and on the
  world, probes staying in the water, and today's result where no constraint is active.
- `morph_geometries`: call it in place of `prescale_connected_components`. Replace `scale_points` with the water
  field for landmarks, probes and (with `prescale_coords`) displacement coordinates. On the sphere, lift the
  `ValueError` for landmarks and displacement coordinates with `prescale_components`. The area scaling of the
  carried points (`uniform=True`) needs the log of the area change along each path: `2 s` inside a group;
  for water points, the divergence of the blend would have to be integrated.
- No new public option is needed. A shrink-only switch on the sphere is not needed either: with growth, no
  overlap appeared.

Size: medium. One new module of about 500 lines, about 50 changed lines in `algorithm.py`, and tests. Risks:

- **Run time.** The prototype takes 15 s on the flat world and 20 s on the sphere, against under 1 s for the
  morph and 0.02 s for today's pre-scaling. It is unoptimized Python: one KD-tree query per group and step, and
  a Python loop that builds the constraint rows. Vectorizing these and querying only near groups should bring
  it to about a second; that is untested.
- **Results change** for every user of `prescale_components` whose groups come close (islands drift by hundreds
  of kilometers). The option is off by default.
- **Parameters** (`witness_radius`, `kappa`, the weights) are fixed in the prototype and were not tuned. The
  rotation weight decides between spinning and drifting islands.
- **Guarantee gap:** contact avoidance is proved only at the start of each step and only for pairs that start
  at least `delta_min` apart; it is observed otherwise.

## Uncertain or untested

- Only the inputs above. Not tested: Europe, the US counties (excluded on purpose), inputs with many close
  groups (Indonesia-like archipelagos as separate groups), or other grid sizes.
- The comparison with a harmonic extension for the water field was not made.
- The water field on the sphere is not implemented, because the sphere morph has no probes. The flat field
  carries over with chord distances.
- The area scaling of carried points (`uniform=True`) was not prototyped.
- Run times are single runs. The morph times include the numba JIT warm-up of the first run in the process.

## Files

- `prescale_flow.py`: the flat prototype (`flow_prescale`).
- `sphere_flow.py`: the sphere prototype (`sphere_flow_prescale`).
- `make_figures.py`: runs every case and writes the figures and `measurements.json`. Run it from a carto-flow
  checkout with `uv run python make_figures.py`; the morph results are cached in `$PRESCALE_CACHE` (default
  `/tmp/flow-prescale-cache`), and `RERUN_FLOW=1` and `RERUN_SPHERE=1` recompute the flow-based variants.
- `sphere_case.py`, `synthetic.py`: the sphere case and the synthetic cases, called by `make_figures.py`.
- `measurements.json`: every measurement, including those not in the tables.

figure: world_overview.png — Flat world: input, after each pre-scaling (overlaps in red) and the end of each morph.
figure: world_shapes.png — Flat world: tracked regions and the main group, equal area and rotated to fit the input (gray). The first two columns are similarity copies; the last three show what the morph does.
figure: world_zoom_east_asia.png — Taiwan, Japan and the Philippines: today's pre-scaling grows them into China; the flow version moves them out and grows them less. Dots are offshore probes at 25-200 km.
figure: world_zoom_caribbean.png — Caribbean: the islands grow 1.4-2.6x and drift apart instead of overlapping.
figure: world_zoom_north_atlantic.png — Ireland and the UK grow 2.1x and drift west of France; Iceland shrinks with its probes.
figure: world_zoom_south_asia.png — Sri Lanka grows 2.5x and drifts away from India.
figure: world_zoom_greenland.png — Greenland at input scale: today's probes stay on the old coastline.
figure: world_zoom_greenland_small.png — Around Greenland after the flow-based pre-scaling (0.022 in length): the probes follow the coast. The end panels show the same window, where Greenland no longer is.
figure: world_zoom_antarctica_small.png — Around Antarctica after the flow-based pre-scaling (0.0027 in length), with its probes.
figure: world_zoom_australia.png — Australia and New Zealand shrink with their probes.
figure: us_overview.png — US states: no group comes close to another, so both pre-scalings give the same regions.
figure: us_shapes.png — US: tracked states and the contiguous group, equal area and rotated to fit the input (gray).
figure: us_zoom_alaska.png — Alaska at input scale: today's probes stay on the old coastline, hundreds of times their offshore distance from the shrunken state.
figure: us_zoom_alaska_small.png — Around Alaska after the flow-based pre-scaling (0.117 in length): the probes keep their place relative to the coast.
figure: us_zoom_hawaii.png — Hawaii grows 1.5x: today's pre-scaling covers the probes next to it, the flow version pushes them out.
figure: us_zoom_puerto_rico.png — Puerto Rico grows 3.2x: same as Hawaii.
figure: sphere_overview.png — World on the sphere (plane of the sphere domain): input, after each pre-scaling and the end of each morph.
figure: sphere_shapes.png — Sphere: tracked regions in their own azimuthal equal-area projection, equal area, rotated to fit the input (gray).
figure: synthetic_cases.png — Synthetic cases: island in a bay, island in a ring, interlocking combs, two squares closer than the sample spacing. Red is overlap.
