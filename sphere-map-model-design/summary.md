---
title: "One map model for plane and sphere: what partial and full adoption take"
description: Study of a proposed shared internal model (points and outlines, plane and sphere as plug-in surfaces). Measurements, per-method effects, size estimates, stages, alternatives and a recommendation. No implementation.
kind: proposal
status: led-to
topic: flow, infra
project: carto-flow
date: 2026-12-23
related: sphere-outline-representation, sphere-equal-vertices, sphere-grid-study, sphere-hole-poles
closed: 2026-12-26 18:20
---

## Short answer

- **A single way to store and move outlines is possible. A library without pole or longitude-180 handling is not.** The flow cartogram computes on a longitude-latitude grid, GeoJSON and shapely need flat polygons, and splitting, merging and compaction use flat geometry operations. The special cases move to those conversions; they do not disappear.
- **One part of the proposal is wrong as stated: dropping the added points by default.** The user gets the same *number* of points, not their own shapes. On coarse input the cartogram is destroyed (mean area error 34 % instead of 0.8 %).
- **The vertex-count requirement has a much cheaper answer:** return, next to the result, the input with the same points added. Both then blend linearly. Checked on Africa: 8411 and 8411.
- **Recommendation:** do that and the animation fix (D-33) now. Do not adopt the full model now.

| | Partial adoption | Full adoption |
|---|---|---|
| What it is | know which points were added, keep outlines in results, animate from them | plane and sphere as plug-ins, 3D points, shared point table, every sphere-capable method ported |
| Code (estimate) | 150 to 250 lines minimal; 500 to 800 with carried outlines and saving | 3,000 to 5,000 lines touched, 1,000 to 2,000 of them new |
| Tests (estimate) | 150 to 600 lines | 1,500 to 3,000 lines; many of the 34 test files that mention the sphere change |
| Results change | no | yes, every sphere flow result (great-circle edges) |
| Saved files | unchanged, or new optional fields | new format; old files still need a reader |
| Who notices | users who animate or join input and result | every user of `projection="sphere"` |
| 3.0.0 | fits | delays it; code, test and documentation audits would follow the rewrite |

## Today and proposed

```
TODAY (flow cartogram)
  input ──> computed shapes ──────────> result polygons ──> next step / animation / file
            flat: projection,           converted back;     read the polygons again
                  points added          sphere: points      (ring start can move,
                  every 25 km           added here          289 rings become 290)
            sphere: rings in an
                  equal-area plane

PROPOSED
  input ──> model: points + outlines, "added" flags ──> animation, next step, save
            (reading is the only way in)          └──> flat polygons for files and plots
                                                        (writing is the only way out)
            grids and projections: temporary working copies inside each method
```

## Where the proposal is wrong or incomplete

1. **"Writing drops added points, the user gets their own points back."** The points have moved, and the border between two of them was bent by the computation through the added points. Without them the border is straight again. See the measurements below.
2. **"Methods contain no pole or longitude-180 cases."** The density grid has an edge at longitude 180 and two pole rows. Outlines must still be closed along a pole to be filled into it (about 170 lines in `sphere_rings.py`). The [grid study](../sphere-grid-study/) found no reason to replace that grid.
3. **"Two surfaces with the same operations: point, edge, area, move, blend."** That list covers the flow cartogram only. Partition, splitting, shrinking, noncontiguous scaling, packing and compaction also clip, union, buffer and test polygons (shapely). There is no sphere version; they would keep working in a flat projection per region or landmass, as today.
4. **"Neighbors share points."** Only as far as the input does. See "Shared points" below.
5. **"Counts always match."** True for model points. Not for `validity="repair-crossings"` or `"repair-quadtree"` (points inserted and removed), compaction (borders resampled by design), Voronoi, tile and symbol results (new shapes), or exports of regions cut at longitude 180 or closed around a pole.
6. **Sphere inside and outside.** Recording the side is not enough to follow a region larger than half the sphere; the current code also tracks whole spheres through a run. A morph that has diverged (issue 406) stays diverged.
7. **Reading must add points in sphere mode too.** A border given as one edge along 49° N over 28° of longitude is about 95 km from the great circle between its ends.

## Measurements

Flow cartograms, `pop_est`, default options, main at `e3e7cad`. Scripts in `scripts/`.

```python
morph = create_flow_cartogram(africa, "pop_est")                        # flat, projection="auto"
world_morph = create_flow_cartogram(world, "pop_est", projection="sphere")
```

### Dropping the added points from a result

![Africa: input, result with added points, result without them; fine outlines and outlines simplified to 1 degree](dropped_points.png)

Difference between the result with and without the added points, per region, areas on the earth:

| Input | vertices: input / result now / dropped | area change, median / max | shape change, median / max |
|---|---|---|---|
| Africa, bundled outlines | 2756 / 8411 / 2756 | 0.47 / 3.9 % | 0.86 / 12 % |
| Africa, simplified 1° | 591 / 6788 / 606 | 9.9 / 101 % | 14 / 101 % |
| Africa, simplified 3° | 358 / 6117 / 361 | 23 / 194 % | 32 / 240 % |
| world on the sphere, bundled | 14544 / 47510 / 14292 | 0.003 / 0.66 % | 0.018 / 3.9 % |
| world on the sphere, simplified 1° | 3100 / 37804 / 3289 | 0.09 / 4.2 % | 0.28 / 46 % |
| world on the sphere, simplified 3° | 1786 / 37244 / 1883 | 0.29 / 12 % | 0.60 / 62 % |

Shape change is the area in one result and not the other, divided by the region's area. On the sphere the added points are only those of the output (the computation uses the input points), so the loss is smaller. Cut and pole regions do not return to the input count.

Mean area error against the targets (flat, `projection="auto"`):

| Input | points added every 25 km: kept | dropped | every 400 km | none added |
|---|---|---|---|---|
| Africa, bundled | 1.37 % | 1.24 % | 1.19 % (2756 vertices) | 1.19 % (2756) |
| Africa, simplified 1° | 0.78 % | 14.6 % | 2.17 % (727) | 7.6 %, stalled (618) |
| Africa, simplified 3° | 0.79 % | 34 % | 0.75 % (579) | 2.1 %, stalled (367) |

So added points are needed for coarse input and must then stay. For fine input they are mostly unnecessary: the bundled outlines work as well with none. Adding points only where an edge is long compared with the grid cell, instead of every 25 km, would remove most of the growth (not designed or tested beyond these rows).

### Great-circle edges, one trial

Edges were replaced by great circles for areas and rasterization (by subdividing them; storage and movement unchanged). World data.

| Weights, grid, component scaling | straight edges: status, mean / max error | great circle |
|---|---|---|
| population, 256, none | completed, 7.6 / 17668 % | completed, 7.6 / 17499 % |
| population, 256, flow | stalled, 0.90 / 300 % | converged, 0.44 / 10 % |
| equal, 256, flow | converged, 0.43 / 9 % | converged, 0.24 / 9 % |
| GDP, 256, flow | completed, 3.8 / 116 % | completed, 5.2 / 218 % |
| GDP, 128, flow | stalled, 22 / 585 % | stalled, 18 / 511 % |

Better in some runs, worse in another: no case for switching on accuracy or convergence. Between the two default population results, the shape change is 2.4 % median per region. Run time of this trial is not meaningful (Python subdivision); the [representation study](../sphere-outline-representation/) measured the great-circle area kernel at 72 ms against 19 ms per 300 iterations.

### Shared points in real input

| Data | points stored / distinct | nearly equal but not equal (within 1e-6 of the map extent) | points on another outline's edge | regions with a border mismatch |
|---|---|---|---|---|
| bundled world | 14254 / 10748 | 41 | 71 | 0 |
| bundled US states | 33681 / 23625 | 0 | 0 | 0 |
| bundled US counties | 189860 / 98652 | 8 | 10 | 0 |
| Voronoi result on US states | 15656 / 14688 | 0 | 146 | 11 |

- A table that shares only **identical** coordinates is easy and safe: it changes no point, and gaps and overlaps stay as they are. It also gains little, because identical points already move identically in a flow cartogram. Moving each once would save about a quarter of the vertex moving (estimate).
- A table that **repairs** borders (snapping near-equal points, splitting edges where a neighbor has a point) changes the user's shapes and needs tolerances. `compaction/mesh.py` does this already (about 500 lines), so it is feasible, but as a choice of a method, not a property of every input.
- Method outputs are not automatically shared: the Voronoi result above does not have matching borders.

## Partial adoption

### What it takes

| Step | Change | Code (estimate) | Leaves the library working |
|---|---|---|---|
| P1 | Animation closes sphere outlines in each frame; keep the first vertex of each ring (D-33) | 100 to 150 | yes, no result changes |
| P2 | Result method returning the input with the added points, in the input coordinates (flat: `resolution.backward(resolution.forward(source))`; landmarks likewise) | 50 to 100 | yes, additive |
| P3 | Sphere exports: a fixed number of points per input edge (option B of the [equal-vertices study](../sphere-equal-vertices/)), so that states and the matched input have equal counts | 100 to 150 | yes; exports of morphed states change slightly |
| P4 | "Added" flags and outlines carried in results, histories, workflows and `save`; no re-reading of own polygons | 300 to 500 | yes, in one or two changes |
| P5 | Optional, off by default: export without added points, documented as changing shapes | 50 | yes |

P1 to P3 meet the vertex requirement. P4 is what the proposal calls "partial"; it mainly helps chained morphs and saved results. P5 is only worth it if someone asks.

### Per method

| Method or part | Gain from partial adoption |
|---|---|
| flow, flat projection of longitude and latitude input | matched input (2756 to 8411 points today) |
| flow, sphere | animation fix, matched input, no re-reading between steps |
| flow, input already projected | none: counts are kept today |
| noncontiguous | matched input (Africa 2756 to 8411; sphere 3319) |
| workflows, grouped cartogram | carried outlines (workflows); matched input |
| save and load | optional new fields; a format version |
| landmarks (lines, polygons) | matched input, same mechanism |
| Voronoi, tile, symbol | none: the result shapes are new, not the input's |
| proportional, dot density | none: pieces and dots are new |
| compaction | none: borders are resampled by design (Africa 2756 to 4078) |
| displacement coordinates, tilegram, plotting | none |

### User impact, risks, stages

- Results do not change in P1, P2, P4. P3 changes exported sphere geometries (area: median 0.001 %, maximum 0.07 %, from the equal-vertices study). Run time is unchanged apart from building the matched input on request.
- API: one new method, later new saved fields. Nothing is removed.
- Exceptions that remain: regions cut at longitude 180 or closed around a pole have other points in exported files (Europe: 1 region differs between matched input and result), and the validity repair methods.
- Risks: low. P4 touches `cartogram.py`, `history.py`, `serialization.py`, `workflow.py`; flags must be combined with the vertex lineage of the validity repair.

## Full adoption

### What it takes

Files with sphere-specific code hold about 6,000 to 7,500 lines (`flow_cartogram/sphere_*.py`, `geo_utils/{sphere,plane,view,local}.py`, the sphere modules of Voronoi, tiles, symbols and compaction, `globe.py`).

| Stage | Change | Code (estimate) | Result change |
|---|---|---|---|
| F0 | P1 to P4 | as above | none |
| F1 | A surface interface (area, move, blend, edges, to flat polygons) around today's flow code | 400 to 700 | none |
| F2 | Model with points, outlines, side of inside; one reader and one writer used by all methods | 800 to 1,400 | rounding, ring starts |
| F3 | Flow on the sphere with unit vectors; landmarks, prescaling and component scaling follow | 800 to 1,300 | rounding |
| F4 | Great-circle edges; points added on reading in sphere mode | 300 to 600 | every sphere flow result |
| F5 | Shared point table (identical coordinates only) | 200 to 400 | none intended |
| F6 | Voronoi, tiles, symbols, noncontiguous, partition, compaction read and write through the model | 500 to 1,000 | small |
| F7 | New saved format, loader for old files, documentation | 300 to 500 | |

Each stage can leave the library working if F1 and F2 keep today's results as their test. F4 is the only stage that changes results on purpose and could be dropped; without it, edges are not continuous across a pole and the model is not pole-free.

### Per method

| Method or part | Effect of full adoption | Gain |
|---|---|---|
| flow | rings, moves, areas, prescaling, component scaling, landmarks rewritten; pole closure stays for the grid | the largest: one internal form |
| flow, flat | goes through the interface; same algorithm | tidier code only |
| Voronoi | already uses unit vectors and great circles; only reading and writing change | small |
| tile, symbol | place with unit vectors already; only reading and writing change | small |
| noncontiguous, partition, dot density, compaction | still need a flat projection per region or landmass | little or none |
| plotting, globe | the cuts at the view edge and horizon remain | none |
| animation | blends model points on the sphere, closes each frame | covered by P1 |
| save and load | new format | lossless sphere state (also reachable with P4) |
| displacement coordinates | stored as sphere points | none for the user |
| tilegram | unchanged (flat lattice) | none |

### User impact, risks

- **Results:** all sphere flow results change. The same vertices with great-circle edges differ in area by a median 0.013 % (maximum 5.5 %, Antarctica) after a morph; a re-run differs more (median shape change 2.4 %).
- **API:** results gain a model object; geometries stay polygons. Code that relies on vertex counts of sphere results changes.
- **Saved files:** new format. Run time: about 9 % more on a default sphere run for the great-circle areas (representation study), less some vertex moving with shared points. Not measured end to end.
- **Accuracy:** no measured improvement (table above). No open defect is known to be fixed that P1 to P4 or a local fix would not fix; issue 406 is not fixed.
- **Risks:** regressions in pole and longitude-180 behavior that was fixed case by case over many pull requests; two code paths during the transition; audits and migration guide redone.

## Alternatives

| Alternative | Gets | Cost (estimate) |
|---|---|---|
| A. P1 to P3 only | equal vertex counts and working animations | 250 to 400 lines |
| B. Add points only where needed (by grid cell and projection curvature) instead of every 25 km | much smaller results; fine input keeps about its own count | 50 to 150 lines; changes results slightly, needs a study |
| C. P4 without flags (carry the ring state, as in D-37) | no re-reading errors, lossless sphere save | 300 to 500 lines |
| D. Ask the user to densify first (`densify_coverage`) and add nothing on reading | counts never change | small, but coarse input then fails silently more often (table above) |

## Recommendation

1. **Now, in 3.0.0:** alternative A (P1, P2, P3). P1 is already part of the 3.0.0 feature work (issue 410).
2. **After 3.0.0:** C, then study B. B attacks the cause of the growing vertex counts, which dropping points does not.
3. **Not now:** full adoption. Revisit it if the density grid is replaced or a defect is traced to straight edges at a pole. P4 keeps that possible.
4. **Do not** drop added points by default.

## Effect on pending items and the release

| Item | With partial adoption (recommended) | With full adoption |
|---|---|---|
| D-33 (close pole rings per frame, ring start) | yes, unchanged: it is P1 | done in F0 |
| D-35 (stop adding points to sphere results) | **recommend no as worded.** Its numbers hold for the bundled data; on coarse input the change reaches 12 % in area and 62 % in shape. Use a fixed number per input edge (P3) | replaced by F2 and F4 |
| D-37 (keep the ring form, no unit vectors now) | yes, unchanged | would be answered no |
| T-22 (merge pull request 416) | merge; independent | still merge; the pole closure stays for the grid |

The remaining 3.0.0 steps (feature work, web tool, audits, flow comparison, benchmarks, migration guide) are unaffected by P1 to P3, which are additive. Full adoption would come before the audits and repeat much of the sphere testing. It can also come in a 3.x release if results keep returning polygons, but sphere results would then change in a minor release.

## Not covered

- No full or partial implementation; sizes are estimates from reading the code.
- The dropping measurements are flow cartograms with one weight column, on Africa (flat) and the world (sphere). Europe was checked only for matching counts.
- The coarse inputs are simplified versions of bundled data, not independent data.
- The great-circle trial changes areas and rasterization only, on world data.
- Run time of partial or full adoption was not measured.
