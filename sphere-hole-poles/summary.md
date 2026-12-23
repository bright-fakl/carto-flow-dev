---
title: Folded rings around a pole ended sphere flow cartograms
description: A folded sliver that passed a pole was read as a ring around both poles; study of why long runs fold, diverge and still raise
kind: pr
pr: 416
url: https://github.com/bright-fakl/carto-flow/pull/416
topic: flow
project: carto-flow
branch: fix/sphere-hole-poles
base: main
date: 2026-12-23
before: ValueError "a hole has come to enclose both poles", the run is lost
after: folded rings keep their small area; long runs on coarse grids can still raise
inputs: bundled world data with GDP and random lognormal weights
---

## Cause

No ring had come around both poles. A ring that has folded over (a region much smaller than the grid cells) carried its
fold over a pole and then went around that pole the wrong way. Its area was taken from the closure along the far pole,
off by a whole sphere, and the continuity test read the jump as enclosing both poles. The rings were outlines, not holes,
with a signed area close to zero. Pull request 416 closes such a ring along the other pole.

![](ring.png)

## Default options

On the countries of the world, 36 of 246 runs with random lognormal weights raised with default options (grids 32, 64
and 128, with and without component scaling). Population, GDP and equal weights did not. All 36 return with the change.
Four 10-degree blocks at 65-75 N with weights 1, 1e5, 1, 1 and `grid=32` reproduce it.

## The run of issue 406

`component_scaling="flow"`, `stall_patience=None`, `n_iter=5000`, GDP:

| Grid | before: raises at | with the change |
|---|---|---|
| 64 | 1390 | raises at 1812 |
| 128 | 4820 | completes, mean error 13.4 % (best iterate 3011) |
| 256 | 2002 | completes, mean error 3.5 % (best iterate 1334) |

The image of the result in an earlier version of this page was drawn in longitude and latitude, which stretches the
polar areas; the study below shows equal-area and globe views.

# Follow-up study

Bundled world data, 176 countries, 288 polygons in 33 landmasses, `projection="sphere"`, unless stated otherwise.
Measured on the branch of pull request 416. "Default stop" is `stall_patience=4`, `n_iter=500`; "long" is
`stall_patience=None`, `n_iter=5000`. The scripts are in `scripts/`.

```python
options = MorphOptions(grid=128, component_scaling="flow", stall_patience=None, n_iter=5000)
create_flow_cartogram(world, "gdp_md_est", options=options, projection="sphere")
```

The raise is not specific to `component_scaling="flow"`: it also happens with no component scaling (grids 64 and 128)
and with `"prescale"` (grid 128).

## Why long runs raise

1. Vertices move exactly, but the boundary between two vertices stays a straight segment. The input has segments of at
   most 1 degree; the flow stretches them past 10 degrees within 100 iterations. Stretched segments cut across their
   neighbors: the first invalid region appears before iteration 100.
2. Targets below the grid cell are never reached, so a long run keeps pushing on them. The crossed parts grow, regions
   overlap, and after a minimum the area error rises again.
3. Regions turn inside out and have no area, their rings stretch to edges of 100 degrees and more, and a ring reaches a
   state that the sphere representation cannot hold. Only this last step raises.

![](iterations.png)

| Tested change (long run) | Grid 64, none | Grid 64, flow | Grid 128, none |
|---|---|---|---|
| as is | raises at 3276 | raises at 1812 | raises at 4702 |
| time step a quarter, four times the iterations | raises at 12867 (the same flow time) | | |
| regions without area get the mean density | raises at 2228 | raises at 1978 | |
| velocity recomputed every iteration | | raises at 2089 | |
| input segments of at most 0.25 degrees, only at the start | | raises at 2361 | |
| edges split during the run, at most 2 degrees | completes | raises at 1993 | |
| edges split during the run, at most 1 degree | | raises at 3207 | completes, mean error 17 % |
| edges split during the run, at most 0.5 degrees | completes, 45 % | raises at 3994 | completes, 20 % |

Splitting edges during the run is an experiment, not an implementation. The time step and the handling of empty
regions are not the cause. At grid 128 the split edges keep the overlap at zero; invalid regions still grow slowly
(57 of 176 after 5000 iterations), which is step 2. With every target raised to at least four grid cells the run
converges at iteration 142 with 0.9 % mean error; with one cell it still diverges.

A finer grid delays the error but does not remove it: the long run at grid 256 without component scaling completes, with
mean error 4.9 % at iteration 1000, 3.2 % at 2000 and 73 % at 5000 (the returned best iterate has 1.2 %).

### The plane does the same

The planar morph of the same data (`projection="EPSG:8857"`, long run) folds in the same way and also diverges:

| Run | best iterate, mean error | later |
|---|---|---|
| plane, grid 64, none | 119 % at 164 | 158 of 176 invalid at 2700, errors become NaN at 3100 |
| plane, grid 64, flow | 87 % at 201 | 640 % at 1800, 152 invalid |
| plane, grid 128, flow | 29 % at 934 | 4000 % at 4700, 166 invalid |
| plane, grid 128, flow, `validity="repair-crossings"` | 29 % at 1378 (3000 iterations) | 53 invalid at 2700 |
| plane, grid 128, flow, `validity="repair-quadtree"` | 42 % at 933 (3000 iterations) | 4 invalid at 2700, error 70 % |

The sphere differs only in the last step: its areas are signed and its representation has limits, so the divergence ends
with an exception. The sphere has no validity repair.

## Is GDP demanding, and is the output wrong

| Weights | largest growth | strongest shrink | targets below one cell at 128 | grid 128, default stop: mean / max error, invalid regions (none) |
|---|---|---|---|---|
| GDP | 55x | 1/8300 | 79 of 176 | 26 % / 603 %, 13 |
| population | 23x | 1/140000 | 43 | 9 % / 8200 %, 4 |
| equal | 346x | 1/20 | 0 | 0.7 % / 9.6 % (converged), 8 |
| lognormal, sigma 2 | 1100x | 1/4500 | 47 | 37 % / 5400 %, 61 |

GDP is demanding: at grid 128, 79 of 176 targets are smaller than one cell (31 at grid 256). The strange look comes from
that, from long filaments and from the longitude-latitude view. Measured on the returned results: no edge is drawn
across the map, and the land area is kept (ratio 1.000). Not all polygons are valid (table above), also for equal
weights.

One defect of the output was found, independent of pull request 416: a part of Antarctica a few meters across is read
back by `to_plane` as the whole globe, so anything that reads the output again sees Antarctica covering the earth. It
occurred in three of the grid 128 runs (GDP without component scaling and default stop, GDP long with flow, lognormal
without scaling) and reproduces from three points:

```python
p = shapely.Polygon([[38.00465589955672, -84.7644836341624], [38.00464836833983, -84.76448386071255],
                     [38.004657122478726, -84.76448359533208]])
to_plane(gpd.GeoDataFrame(geometry=[p], crs="EPSG:4326")).area  # the area of the whole sphere
```

![](flat.png)

![](globe.png)

## Component scaling and slivers

The input has no invalid region and no sliver (isoperimetric quotient below 0.05), so the slivers come from the morph.

| Grid, stop | mode | mean / max error | invalid regions | slivers (of 288 polygons) | overlap |
|---|---|---|---|---|---|
| 128, default | none | 26 % / 603 % | 13 | 40 | 0.000 % |
| 128, default | flow | 21 % / 524 % | 7 | 32 | 0.005 % |
| 128, default | prescale | 22 % / 429 % | 14 | 26 | 0.004 % |
| 128, default | prescale-exact | raises before the morph: 32 pairs of components overlap | | | |
| 128, long | none | raises at 4702 | | | |
| 128, long | flow | 13 % / 787 % | 60 | 69 | 0.30 % |
| 128, long | prescale | raises near iteration 4960 | | | |
| 256, default | none | 7.7 % / 300 % | 13 | 34 | 0.001 % |
| 256, default | flow | 7.4 % / 300 % | 9 | 35 | 0.008 % |
| 256, default | prescale | 5.9 % / 245 % | 4 | 27 | 0.002 % |
| 256, long | none | 1.2 % / 47 % | 27 | 48 | 0.02 % |
| 256, long | flow | 3.5 % / 300 % | 23 | 39 | 0.08 % |

At intermediate iterations of the long run at grid 128:

| Iteration | invalid, none / flow | slivers (rings), none / flow | overlap, none / flow | mean error, none / flow |
|---|---|---|---|---|
| 250 | 5 / 3 | 13 / 6 | 0 / 0 % | 32 / 27 % |
| 500 | 13 / 7 | 19 / 13 | 0 / 0.01 % | 27 / 22 % |
| 1000 | 17 / 19 | 27 / 21 | 0.02 / 0.03 % | 23 / 17 % |
| 2000 | 46 / 37 | 72 / 40 | 20 / 0.12 % | 29 / 17 % |
| 3000 | 102 / 60 | 121 / 58 | 73 / 0.29 % | 220 / 14 % |
| 4000 | 128 / 66 | 153 / 73 | 83 / 2.2 % | 556 / 20 % |

`"flow"` does reduce folding here, most clearly in long runs. It cannot remove the slivers: it scales landmasses as a
whole, and most slivers are inside large landmasses (23 of the 32 at default stop, grid 128), where regions exchange
area as in a plain morph. The documentation claims no more than that: it says `"flow"` keeps coastlines from being drawn
into threads, and that "a region that the flow squeezes into a thin strip stays a thin strip". For small islands it
gives slightly more slivers than no scaling (9 against 5 of 43).

Stop rule and iterations matter more than the mode: the default stop ends near iteration 500, before the divergence.
Splitting edges during a default-stop run (0.5 degrees) changes invalid regions from 13 to 1 (128, none), 7 to 1 (128,
flow), 13 to 5 (256, none) and 9 to 3 (256, flow), with equal or slightly lower errors. The number of slivers stays:
thin shapes are what the flow asks for, crossings come from the segments.

## Options

| Option | Effect | Cost |
|---|---|---|
| A: at the step that would raise, stop, restore the best iterate and warn | no run is lost; returned results as in the table below | small; status name and warning text to decide |
| B: split stretched edges during the sphere run (a sphere form of `validity="repair-crossings"`) | far fewer invalid regions, also in default runs; most long runs complete | a feature: more output vertices, vertex lineage, run time; grid 64 with flow still raised |
| C: end a run whose error has risen far above its best | saves time in long runs, plane and sphere | changes when runs end; threshold to choose |
| D: fix the reading of tiny output parts | removes the whole-globe Antarctica | small, separate from 416 |

Recommendation: pull request 416 as it is, then A, then B as its own issue, and D as a bug issue. A splitting of edges
does not replace A.

Mean error of the returned iterate under A (prototype):

| Grid, component scaling | stop at | best iterate | mean error | default stall rule |
|---|---|---|---|---|
| 32, none | 2120 | 589 | 117 % | 126 % |
| 32, flow | 1705 | 324 | 86 % | 100 % |
| 64, none | 3276 | 766 | 59 % | 74 % |
| 64, flow | 1812 | 633 | 45 % | 52 % |
| 128, none | 4702 | 1384 | 18 % | 24 % |
