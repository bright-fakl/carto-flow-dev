---
title: carto-flow from scratch, one design for the plane and the sphere
description: Clean-slate design with plane and sphere as equal targets. One map model without poles or longitude 180, special handling only when reading and viewing, and a flow cartogram without a grid that is the same formula on both. Prototype measurements, limits and open questions. No assessment of whether to implement.
kind: proposal
status: open
topic: flow, voronoi, symbol, proportional, noncontiguous, infra
project: carto-flow
date: 2026-12-23
related: sphere-map-model-design, sphere-outline-representation, sphere-grid-study, sphere-equal-vertices, sphere-hole-poles, sphere-pole-study, sphere-cartograms-study
inputs: bundled world countries, US states and US counties; prototype code only, the library is unchanged
---

## Overview

**Is one universal representation possible? Yes.** A map can be stored so that the poles and longitude 180 do not
exist in it. They come back only where a file is read and where the sphere is cut open to be drawn on something flat.

![Your data is read into the map; the methods, saving and animation work on the map; a view turns it into something flat](overview.png)

- **The map** is a list of points and the borders between them. On a globe, a point is a position in space on the
  surface of a ball (three numbers), not a longitude and a latitude. The north pole is then a point like any other.
- **A border runs along the shortest path between two points.** In the plane that is a straight line, on the globe a
  great circle. This one sentence is the whole difference between the two surfaces for most of the library.
- **Read** and **View** (orange) are the only two places that know about longitude 180, poles and map edges.
- **Your points stay your points.** The cartogram moves them and adds none by default. Where a point must be added, it
  is marked as a *support point*, and all states of a map have the same points, so animations can blend them.
- **The flow cartogram needs no grid.** Today it lays a grid over the map to compute how borders move. The same
  movement can be computed from the borders alone, with *one formula for plane and globe*. This was the riskiest
  claim, so it was built and tested first.

![World input, the result of the library today, and the result of the prototype](today.png)

*Country area by population. The prototype (right) is within 0.05 % of the target area for every country. For Antarctica, the French
Southern Lands and the Falkland Islands, which have almost no people, the target is a minimum area of 830 km².*

**What the prototype showed**

| Claim | Result |
|---|---|
| The same flow code works on both surfaces | US states: 9 steps, largest area error 0.06 % on each |
| Poles do not matter | turning the globe before the computation and back after it moves the result by less than 1 cm (full sum; with the faster approximation used elsewhere, typically 1 to 4 km) |
| No points need to be added to reach the areas | 51 African countries drawn with 128 points in total: largest error 0.06 % |
| Special handling only at Read and View | world map turned 20 random ways, written as longitude and latitude, read back: areas equal to 13 digits |
| Shapely can still be used on the sphere | overlaying two shapes in a suitable flat view: areas consistent to 15 digits |

**What it did not solve:** some borders still cross in the results, mostly where small islands bump into each other;
extreme values can fail; and 100,000 points take about 25 s. See the sections "What no design can solve" and "What the prototype leaves open".

## The design in detail

### 1. Geometry: what things mean on each surface

| | Plane | Sphere |
|---|---|---|
| Point | (x, y) | unit vector (x, y, z) |
| Edge | straight segment | shorter great-circle arc |
| Distance and direction | difference of points | along the arc |
| Move | add a step | add a step, put back on the sphere |
| Region | closed borders with the region on the **left** | the same |
| Inside | left of the border | left of the border |
| Area | sum over edges, from a nearby reference point | the same sum with spherical triangles |
| Outside | infinite | finite, a region like any other |

**Which sphere.** The earth is an ellipsoid. Latitudes are converted to authalic latitudes, so that every area on the
sphere *is* the area on the ellipsoid. Measured: country areas agree with the geodesic areas of PROJ to 6 parts per
million at worst (US counties against their Albers areas: 11 parts per million). A great circle is not exactly a geodesic of the ellipsoid; for the edges in the bundled data the
difference is at most 0.5 m for countries and 8 m for the coarse US states (longest edge 635 km). Distances differ by a few tenths of a percent.

**Inside.** A closed line on a globe has two sides, so the direction of the border has to say which one is meant. The
same rule is used in the plane, where it is not needed but does no harm. The area follows continuously while the
points move; no list of special cases for "around a pole" or "around both poles" remains.

**Precision.** Double precision on the unit sphere resolves about 1 nm on the earth. Areas are summed from differences to
a reference point inside each region: a 1 m square has its area to 9 digits.

**Alternatives considered**

| Alternative | Why not |
|---|---|
| Longitude and latitude with rules for the seam | every method has to know the rules; a border cannot pass a pole |
| An equal-area plane with rules for the seam | the same, and edges bend with the projection |
| Several flat maps that together cover the globe | every map border is a new seam |
| Edges that remember their kind (parallel, straight in a projection) | the kind has no meaning after the points have moved |
| The ellipsoid itself | everything becomes iterative; the gain is a few meters |

### 2. The map

```
Map
  surface    Plane(crs or none)  |  Sphere(radius, datum)
  points     (n, 2) or (n, 3)          the only thing that changes when a map is deformed
  rings      point numbers per ring    fixed, shared by all states
  support    yes/no per ring position  fixed
  regions    rings of each region, and the user's table
  source     the user's original coordinates, unchanged
```

**Shared borders.** Equal input points become one point, used by both neighbors. Moving it moves both, so
neighbors cannot come apart. Rings keep their length: a repeated or nearly equal point stays as a ring position, so
the count of the user's points does not change.

**Real data is not required to be clean.** A region is a set of directed borders. An edge used by one region is a
coast, by two in opposite directions a shared border, by two in the same direction an overlap. Gaps and overlaps are therefore valid
input and move with their surroundings. Requiring a perfect partition was rejected: it would change the
user's shapes on reading, for methods that do not need it. The methods that do need one (compaction, clipping of
Voronoi cells) call an explicit `clean()` step that reports what it changed.

**A result is a map again.** Its points have moved, or its shapes are new, with a link from each new shape to its
region. A Voronoi cartogram of a flow cartogram, or a second flow, needs no conversion in between.

### 3. Read: how input edges are understood

![Antarctica in the file and in the map; a long edge along 49 degrees north with support points](reading.png)

1. **Points** are converted to the surface.
2. **The inside** is taken from the input's own coordinate system, where it is unambiguous.
3. **Cuts close by themselves.** A region cut at longitude 180 has the cut twice, once in each direction. An edge that one region
   walks in both directions is not a border and is dropped. An edge along the "line" of a pole has length zero.
   One rule handles Russia, Fiji and Antarctica, without looking for any of them.
4. **Long edges keep their place.** GIS files mean "straight in the coordinates of the file". Along 49° N that is up to 95 km away
   from the shortest path. Support points are added only where the difference exceeds a tolerance.
5. **T-junctions.** Where a neighbor has a point on an edge, the edge gets a support point there, so that
   the two cannot separate.

How often step 4 adds points (edges counted once per region; support points needed for a tolerance of 100 m and 1 km):

| Data | edges | longest | 100 m | 1 km |
|---|---|---|---|---|
| world countries | 13,870 | 111 km | 1,058 | 0 |
| US states, coarse | 2,307 | 635 km | 411 | 15 |
| US states, census | 33,681 | 5 km | 0 | 0 |
| US counties | 189,860 | 5 km | 0 | 0 |

If the two sides of a cut have different points, step 5 gives them the same ones first. The prototype does steps 1 to 3; step 4
was only counted (table) and step 5 was not built.

The proposed default tolerance is 0.1 % of the typical region size (about 1 km for countries), so most data gets none.

**Which surface?** `surface="auto"`: longitude and latitude data uses the sphere, also for a small country. Data that is
already in an equal-area projection, or has no coordinate system, uses the plane. A projection that distorts areas (Web Mercator)
uses the sphere. The choice then depends on what the coordinates mean, not on the size of the area. This is only
reasonable because the sphere costs the same as the plane here (section 5).

### 4. The vertex requirement

What animation needs is that two states have *corresponding* points. The rules:

- All states of one map share its points by construction: input, every step, every result of a method that deforms, and
  results for different data columns.
- When a method does add support points, it adds them to the map, and earlier states get them too, at the same place
  on the same edge. Any two results from one input can be brought to the same points.
- `to_geodataframe(points="own")` returns the user's points, in the user's order and number.
  `points="all"` includes support points.

**Exceptions that cannot be avoided**

| Case | Why |
|---|---|
| Points on a cut at longitude 180 or on a pole line | they belong to the file format, not to the region; written again at export |
| Exports and plots that cross a map edge or horizon | the cut needs points |
| Long edges and T-junctions, if exact borders are wanted | section 3 |
| A result guaranteed to be free of crossings | section 5 |
| Compaction | regions change neighbors; borders are redrawn |
| Voronoi cells, tiles, symbols, dots, splits | new shapes, with their own fixed points |

Leaving out support points *after* a computation that used them changes shapes. The earlier
[model study](../sphere-map-model-design/) measured this and is right that it must not be a silent default. In this
design it seldom arises, because the flow does not need the points to reach its areas.

### 5. Flow cartogram without a grid

#### The idea

The flow gives every region a growth rate, positive or negative, and asks for the smoothest movement that has these rates. Usually
this is solved on a grid. Because the rate is constant inside each region, the answer can be written as a sum over borders
only:

```
velocity at x  =  n(x)  ×  sum over all edges e of   Δ(e) · ∫ along e  of  ln|x − y| / 2π  dy
                 (× is the cross product, dy runs along the edge)
```

- `Δ(e)`: the rate on the left of the edge minus the rate on the right,
- `|x − y|`: the ordinary straight-line distance, through the ball on the sphere,
- `n(x)`: "up", which is constant in the plane and `x` itself on the sphere. **This is the only difference.**

The integral over one edge has a closed form. The method is known in fluid dynamics as contour dynamics;
[Dritschel](https://doi.org/10.1016/0021-9991(88)90165-9) developed it for the plane and, in a companion paper, for the
sphere (J. Comput. Phys. 79, 477, 1988). The derivation used here is independent; that paper's text was not available to compare.

Choosing the rate of a region as the logarithm of target area over current area makes all regions, small or large,
arrive together. The rates are renewed in every step from the areas of the polygons themselves, so the areas are right for
the polygons the user gets, also with few points.

Summing all edges for all points grows with the square of their number. A tree that treats distant edges
as groups makes it nearly proportional: 23,600 points take 0.1 s instead of 2.0 s.

#### Measurements

Prototype, 2 threads, shared machine; under 200 lines for map, reading and solver. Errors are measured on the output polygons against the targets, with a
minimum target of 0.1 % of the mean region area (it applies to the three territories named above and to no county). Library runs use default tolerances, so they *stop* at a larger error by
design; the table compares what a user gets, not equal accuracy.

| Data | Method | time | regions within 1 % | largest error |
|---|---|---|---|---|
| world without Antarctica, 175 | prototype, sphere, plain | 5 s | 175 | 0.09 % |
| | library, grid 512 | 1.4 s | 105 | 86 % |
| | library, grid 512, landmass scaling | 8.6 s | 133 | 92 % |
| world, all 177 | prototype, sphere, landmass motion | 6 s | 177 | 0.04 % |
| US states, 49 | prototype, plane | 2 s | 49 | 0.03 % |
| | prototype, sphere | 2 s | 49 | 0.04 % |
| | library, plane, grid 512 | 1.9 s | 44 | 9.2 % |
| US counties, 3108 (98,652 points) | prototype, sphere, plain | 28 s | 3108 | 0.05 % |
| | prototype, plane, plain | 25 s | 3108 | 0.10 % |
| | library, plane, grid 1024 | 8 s | median error 8 % | 4,500 % |

- **Exactness.** For a round region the exact movement is known. The [grid study](../sphere-grid-study/) found errors
  of 2 to 26 % at the border on every grid tested. Here the error is 0.006 %, for circles of 3 to 150 degrees, at a pole or anywhere else.
- **Rotation.** With the full sum, a turned globe gives the same world map to within 8 mm. With the tree, small
  differences grow along the way: median 0.7 to 4 km, largest 57 to 113 km, depending on its accuracy setting.
- **Plane against sphere.** The US states computed both ways differ by a median of 19 km (at most 54 km), where the borders themselves
  moved by a median of 310 km. The difference is real: a curved and a flat country do not deform identically.

![US states, input, and the result computed in the plane and on the sphere](states.png)

- **Across the pole and longitude 180.** Nothing special happens. A flat view can be cut anywhere afterwards.

![World input and result cut at 180 degrees and at 30 degrees west](world.png)

![Input and result seen over the Bering Strait and over the South Pole](globe.png)

#### Coarse outlines, own points only

| Data | points | largest error, own points only | with borders split at 1° |
|---|---|---|---|
| Africa | 1,545 | 0.02 % | 0.03 % |
| Africa, simplified 1° | 267 | 0.10 % | 0.06 % |
| Africa, simplified 3° | 128 | 0.06 % | 0.02 % |
| world, simplified 1° | 1,949 | 0.07 % | 0.02 % |
| world, simplified 3° | 931 | 0.07 % | 0.03 % |

Few points do cost quality: borders cross in 10 to 17 places in the simplified Africa maps, 4 to 6 with splitting.

#### Crossing borders

The flow itself cannot make borders cross. Three things can:

1. **The straight piece between two moved points cuts a corner.** Support points at the crossing edges fix it: on the US states about 80 added to
   23,625 removed all 14 crossings, in 9 rounds.
2. **An island that shrinks strongly in water that does not.** Its bays must fold. Support points do not help; moving the island as a shape does (section 6).
3. **Landmasses moved as shapes bump into each other.** Open, see below.

Default: compute with the user's points, report crossings and name the regions. `validity="repair"` adds support points and repeats.

#### Alternatives considered

| Alternative | Verdict |
|---|---|
| Longitude-latitude grid | fast (Fourier transform), but seam and poles return in every step, one cell size serves both Monaco and Russia, and a small country needs a grid of the whole earth |
| Cubed sphere, icosahedral grid | no poles, but seams between faces, slower solvers, and the same single cell size |
| Spherical harmonics | smooth functions for a field with sharp edges: ringing; two unrelated solvers for plane and sphere |
| Triangle mesh between the borders | exact borders, but needs a new mesh as regions deform; keep as a fallback |
| **Borders only** | one formula, no resolution to choose, no box around the map; slower for very many points |

**What is given up.** Options that edit a density *image* (custom density modulators) have no image to edit. Their purposes
are served by a rate per region, by extra contours around the coast with their own rate, and by a
function that changes the velocity at a point. Density and velocity can still be drawn, by sampling. A directional
tensor works through that function; on the sphere it needs a direction that is defined everywhere (section 7).

### 6. Landmasses and other deformations

A **motion** is anything that gives a velocity at any point. Motions add up: the flow between regions, the scaling of a
landmass, its drift, a user's function. Anything can ride along: cities, routes, county lines, a grid. Because the motion is defined at every
point at every recorded step, more passengers can be carried afterwards.

Landmass scaling: on each landmass, use *grow about the center* + *drift with the surroundings* + *flow
between its own regions*. The three have exactly the area rates of the plain flow, so areas stay right.

| | Plane | Sphere |
|---|---|---|
| Grow about the center | uniform scaling | outward speed proportional to tan(half the angle); equal growth everywhere |
| Drift | translation | rotation about the earth's center |
| Shape kept | exactly | nearly; there is no scaling without distortion on a sphere |

In the prototype this let Antarctica (4,490 people, shrinking about 15,000 times, to the minimum area) and Greenland reach their
targets, in 17 steps. Where two landmasses are close, it fades back to the plain flow, which cannot collide.
Still, most of the 89 crossings left on the world map are islands meeting neighbors in Indonesia and the Philippines.
The full design treats an archipelago as one landmass and solves the drifts of all landmasses together. The library does both
today; that part is needed here too and was not built.

### 7. Where plane and sphere truly differ

Hiding these behind a common interface would be a pretense. They stay visible:

| Topic | Plane | Sphere | Consequence |
|---|---|---|---|
| Regular tiles | 81 types of tilings, any size | no hexagon grid without 12 pentagons; only certain counts | a tiling is just cells, centers and neighbors; shifting and rotating a lattice exist only in the plane |
| Scaling a shape | no distortion | always some | size of the effect grows with the region |
| "Up", "east" | the same everywhere | undefined at two points, for any choice | symbols are drawn north-up, with a documented exception at the poles |
| Parallel cuts | exist | great circles meet | strips become slightly wedge-shaped for large regions |
| Total area | unlimited | fixed | a map without water can only exchange area |
| Whole-map direction settings (`Dx`, `Dy`) | natural | not available | plane only |

### 8. Local charts: how flat tools stay usable

Two kinds of flat view around a point, used inside methods and never stored:

| Chart | Property | Used for |
|---|---|---|
| **straight** (gnomonic) | shortest paths are straight lines | overlap, union, clipping, "is it inside", cuts |
| **equal-area** (azimuthal) | areas are kept | drawing symbols, scaling one region, random dots, shells |

In the plane both are the identity, so the same code serves both. The straight chart is exact: Shapely then does
sphere geometry without approximation. Tested with Brazil, Russia, China and Antarctica against shifted copies: union plus intersection equals the sum
of the parts to 1e-15. A region larger than about a hemisphere is first cut along a great circle.

This makes a sphere geometry library unnecessary. [s2geometry](https://github.com/google/s2geometry) (Apache 2.0) and
[spherely](https://github.com/benbovy/spherely) (BSD-3, version 0.1.1) are usable licenses, but add a compiled dependency for the same result.

### 9. The methods on this model

| Method | How it works | Shared code |
|---|---|---|
| **Flow** | section 5 | all but one line |
| **Voronoi** | weighted cells with shortest-path edges. Plane: compare squared distance minus a weight. Sphere: compare a weight times the cosine of the distance, which gives great-circle edges. Clip to the land in straight charts | the loop, clipping, repair; two cell kernels |
| **Noncontiguous** | scale each region in its equal-area chart | all |
| **Splits** | cut with straight lines in the straight chart, measure on the surface; shells in the equal-area chart | all |
| **Dots** | random points in the equal-area chart | all |
| **Symbols** | place by distances and pushes along the surface; draw each in its chart | all but orientation |
| **Tiles** | assign regions to cells using distances and neighbor lists | assignment; not the lattices |
| **Compaction** | shorten borders at fixed areas, points move along the surface | energy and solver; area derivative per surface |
| **Grouped** | a map of groups with the members as passengers, then a split or Voronoi fill | all |

- **Tiles for part of the earth** (a country) use a flat lattice in an equal-area chart. Their result is a plane map; that is what a tile map is.
- **Neighbor search** uses straight-line distance between points (SciPy's k-d tree), which works on both surfaces.
- Only the flow, landmass motion, reading, viewing and the straight chart were prototyped. The Voronoi, symbol, tile and
  compaction rows are design. The library's existing sphere versions of the first three show that they are feasible.

### 10. View, export and animation

**View** = projection + where to cut + how finely to bend edges. One cutting rule serves the map edge and
the horizon: cut the borders, then walk along the frame, keeping the region on the left, to the next cut.
A region around a pole is closed along the pole edge by this same walk.

- **Plots, globe, GeoDataFrame, GeoJSON, GeoPackage** all go through a view. An export is a view in the coordinates of the file, cut at longitude 180 as
  [GeoJSON](https://www.rfc-editor.org/rfc/rfc7946) requires. It adds points where the file's straight lines would leave the border.
- **Export of unmoved points** returns the original coordinates, not a converted copy.
- **Animation** blends points on the surface (on the sphere: blend, then put back on the ball) and applies the view to
  each frame. A region that moves over longitude 180 or a pole needs no care. In the world example, a frame halfway has fewer crossings (43) than
the end state (89). Points that move to the opposite side of the globe have no defined path; the recorded steps of the flow
  can be played instead.
- Results with unrelated shapes (compaction with changed neighbors, tiles) blend by matching positions along the outline, or fade. They are labeled as such.

### 11. Save and load

One file (a zip): arrays as written (`npy`), the table as Parquet, and a JSON manifest with the surface, coordinate system, method, options
and version. It holds the map, every kept state and the source coordinates. Loading gives equal arrays, bit for
bit; that is the test. GIS formats are exports, and not a way to save.

### 12. Public API

```python
import carto_flow as cf

world = cf.read(gdf)                              # sphere for longitude/latitude; surface="plane" to override
pop = cf.flow(world, "pop_est")                   # a GeoDataFrame is accepted too
gdp = cf.flow(world, "gdp_md_est", landmasses="shape")

pop.report                                        # errors, steps, crossings, named regions
cells = cf.voronoi(pop, "pop_est")                # a result is a map
cities = pop.carry(cities_gdf)                    # move other data with the flow, also afterwards

pop.plot("pop_est")                               # equal-area view
pop.plot("pop_est", view=cf.globe(20, 10))
cf.animate([world, pop, gdp], view="equal-earth")

pop.save("pop.carto"); cf.load("pop.carto")       # lossless
pop.to_geodataframe()                             # coordinate system of the input
pop.to_geodataframe(crs=4326, points="own")
```

- One noun (`Map`), one verb per method, the same `view=` everywhere. No `projection=` for computing: the surface comes from the data.
- Lengths and areas in options are in meters on the sphere and in map units in the plane; most defaults are relative to the region size.
- No grid option. The flow has a tolerance, a step limit, `landmasses`, `validity` and extra motions.

### 13. Performance and dependencies

| Part | Cost |
|---|---|
| Read, world | 0.04 s |
| Flow, world, 10,000 points | 5 to 6 s, about 0.1 s per step for the plain flow |
| Flow, counties, 99,000 points | 25 to 28 s plain; 117 s with the unoptimized landmass motion |

Memory grows with the number of points, not with a grid. A better tree (both sides grouped, a fast multipole method)
should speed up large maps; this was not tested.

Needed: NumPy, SciPy, numba (BSD), Shapely (BSD, uses GEOS, LGPL), pyproj (MIT), GeoPandas, matplotlib, pyarrow, and isotile for flat tilings. **pyFFTW is no longer
needed**; its own code is BSD but it links FFTW, which is GPL unless licensed separately
([license text](https://github.com/pyFFTW/pyFFTW/blob/master/LICENSE.txt)).

## What no design can solve

- **A globe cannot be drawn flat without a cut.** Files and flat plots will always have one.
- **Few points and no crossings cannot both be guaranteed.** With a fixed set of points, a strong deformation can make borders cross.
- **A flow cartogram of extreme values looks extreme.** Areas can be exact and shapes still poor (Kazakhstan above).
- **An edge between opposite points of the globe** has no shortest path, and an edge longer than half a turn cannot be expressed without support points.
- **Input that does not say which side is inside** (a ring around more than half the globe, without a coordinate system that settles it) needs the user.
- **Overlapping input regions** cannot both have the right area and stop overlapping by the flow alone.
- **The inherent conflicts of tile maps** (position, neighbors, compact shape) are the same on both surfaces.

### What the prototype leaves open

| Item | State |
|---|---|
| Crossings on the world map | 89 pairs of edges cross (of about 10,500 edges), 66 of them between landmasses. Needs the joint landmass solve of section 6 |
| Extreme random values (areas grow up to 1,900 times, shrink 8,500 times) | fails with own points and with borders split at 1°. With borders split at 0.5° and smaller steps, one of three cases converged (0.01 %, 25,000 points instead of 10,000, 436 crossings); the others ended with largest errors of 60 % and 1,240 % |
| Antarctica in the plain flow | does not converge; needs landmass motion |
| Options, water points, landmarks | not built; blending of the landmass motion into the water is needed for points at sea |
| Speed above 100,000 points | not tested |
| Data | three bundled datasets and simplified versions; population, GDP, equal and random values |

## Agreement with earlier studies

Read after the design was fixed.

| Study | Agree | Disagree, and why |
|---|---|---|
| [Outline representation](../sphere-outline-representation/) | great-circle edges are what removes the pole; defects come from leaving the internal state | its benefits looked small because the grid still needed closed flat outlines. Without a grid that reason is gone |
| [Grid study](../sphere-grid-study/) | among grids, longitude-latitude is the best choice | it compared grids only. The largest velocity error comes from having cells at all |
| [Map model](../sphere-map-model-design/) | support points must not be dropped silently; borders must not be repaired on reading | "special cases remain in the density grid" and "there is no sphere version of clipping" hold for today's methods, not in general. "Coarse outlines need added points" holds for the areas of a grid flow, not here |
| [Equal vertices](../sphere-equal-vertices/) | blend borders and close each frame when drawing | |
| [Hole around poles](../sphere-hole-poles/) | straight pieces between moved points cause the crossings; splitting during the run helps | small regions do not have to be unreachable: that came from the cell size |
| [Pole study](../sphere-pole-study/), [cartograms study](../sphere-cartograms-study/) | move points in space; local equal-area views per region | "several charts are a solver in disguise" is true for the flow, but charts are right for work on single regions |

## Open questions for the owner

1. **Support points when reading.** Keep long borders where the file draws them (recommended: a few marked support points where the error exceeds
   0.1 % of the region size), or never add any and accept the shortest path?
2. **Crossings.** Return the user's points and report crossings (recommended), or add support points until there are none?
3. **Surface for a single country in longitude and latitude.** Sphere (recommended, one rule), or an equal-area plane as cartographers are used to?
4. **Accuracy or speed for large maps.** Is 25 s for all US counties at 0.1 % error acceptable, or should there be a quicker mode that stops early?
5. **Density modulators.** May editing of a density image go, if its purposes are covered otherwise (section 5)?
6. **Landmasses.** Should moving as a shape be the default? It is needed for maps with strongly shrinking islands, and changes the look of coasts.
7. **World tile maps.** Flat by default (recommended: a tile map is a flat design), or tiles on the globe?

## Differences from today

| Today | This design |
|---|---|
| Polygons are the stored form; the sphere flow uses rings in an equal-area plane | points and borders, one form for both surfaces |
| Edges are straight in different coordinates in different places | shortest path everywhere |
| `projection="auto"` picks a projection or, above 80 degrees, the sphere | the meaning of the coordinates picks the surface |
| Flow on a grid, with grid size, margin, ladders of grids | flow from the borders, no grid |
| Separate plane and sphere code for the flow and landmass scaling, several options plane only | one code; only whole-map directions are plane only |
| Points added every 25 km on projection, or at output | none by default; marked if added |
| States of one run can differ in points on the sphere | never |
| Results return polygons that the next step reads again | a result is a map |
| Cuts and pole closing in reading, flow, landmarks, output, plots, animation | in Read and View |
| Overlap tests and clipping on the sphere per method | straight charts with Shapely |
| Each cartogram type has its own result class and file | one map, one file format |

## Reproduce

The prototype and all measurements are in `scripts/`: `model.py` (map, reading, flow), `landmass.py`, `view.py`, and one script per table. Run `figs.py` and `rotation_and_plane.py`
before `figs2.py` and `checks.py`, which read their results. They need
carto-flow and its bundled data. Times are from a shared machine and vary by up to 50 %.
