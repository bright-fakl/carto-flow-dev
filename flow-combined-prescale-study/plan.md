# Plan: component scaling in the flow cartogram

Status: proposal. Nothing in the library has changed. Evidence: tests 17 to 38 of [summary.md](summary.md).

## What it does

An opt-in mode of the flow morph. Separate landmasses grow and shrink as whole shapes, and the morph moves area only
between the regions within a landmass.

1. **Components** are landmasses, taken from polygons (see below).
2. **Solver input:** `log(target area / area)` per region, minus the share of its component (tests 31, 32).
3. **Scaling:** each component's growth about its center, blended by distance. On the sphere with even stretching
   (test 34).
4. **Push:** components whose scalings would close the water between them are moved apart.
5. **Riding along:** a smaller component is shifted by what a larger one does at its facing coast (test 36).
6. The sum of 3 to 5 is added on the grid to the solver's field. The library then normalizes, steps and tests
   convergence as it does today.

## User surface

One field chooses between the two ways of scaling components, which exclude each other:

```python
component_scaling: "none" | "prescale" | "flow" | None = None
component_strength: float = 1.0                  # flow: the share of a component's size change that the scaling does
component_blend_width: float | None = None       # flow: map units; None: from the typical region size
component_follow_reach: float | None = None      # flow: riding along; 0: off; None: from the blend width
```

`component_scaling` replaces `prescale_components`. `None` means unset, so that a Voronoi pre-morph can fill it in, as
today. 3.0.0 is a major release, so the field can be replaced there with `"none"` and `"prescale"`; `"flow"` can follow
in 3.1.

**Callers of the flow morph**

| Caller | Change |
| --- | --- |
| Voronoi pre-morph | `VoronoiOptions.prescale_components` fills `"prescale"` when the field is unset; after a `"flow"` pre-morph, skip Voronoi's own pre-scaling |
| Ladder of grids | `"prescale"` runs on the first level only, as today; `"flow"` runs on every level with the components of the input. Its rates come from the area still missing, so it fades out by itself once the components have their size |
| Tiles layout pre-morph | passes `MorphOptions` through; none |
| `VoronoiOptions.prescale_components`, `pre_scale` of the symbol layouts | scale without a morph; unchanged |

**Modifiers** (none tried): a velocity modifier applies to the morph's field before the scaling is added, keeping the
field's magnitude. A density modifier applies to the solver input; `DensitySmooth` rescales by a ratio of means, which
fails for an input with mean near zero, and needs an additive correction. Equal `Dx` and `Dy` only rescale the morph's
field; unequal ones make its growth differ from the input by direction, which the loop corrects.

## Components from polygons

Regions are never split in the output. Each polygon belongs to a component:

1. A polygon that touches another region belongs to that neighbor's landmass.
2. The other polygons of a region are linked when the gap between two of them is below a cut-off, so that a string of
   islands holds together link by link. A linked set that holds the region's largest polygon, or reaches another
   landmass through rule 1, belongs there; any other set is a component of its own.
3. A separate landmass smaller than the blend width squared also stays with the largest polygon.

This is done automatically, without an option or a warning; the result shows the components. The rule tried in tests 33
to 38 (every polygon larger than the blend width squared) is rejected: it splits Canada into 10 components and Alaska
into 12, which scales islands separately. The new rule splits 6 countries of the world map, each along a real landmass
boundary (France and French Guiana, Northern Ireland with Ireland, Tierra del Fuego with Chile). It has not been run in a
morph. The cut-off is a multiple of the blend width. On the world map, by the gaps between a country's own polygons, a
cut-off of 500 km separates Svalbard, Alaska and French Guiana (the last two also by rule 1), and 1000 km only French
Guiana. A set that separates close by still rides along.

## Overlap warning, and growth on the sphere

Flat pre-scaling grows and shrinks components and can make them overlap (64.6% of the area on the world map, test 1).
The sphere pre-scaling only shrinks, which does not rule overlap out: a shrinking component can move onto one that lies
inside its bend. So both measure the overlap between components after pre-scaling and warn. With the warning, the
sphere can grow components too, as the plane does. A point cannot pass the point opposite the center, so a growth that
would take it there raises an error.

## Code

| Where | Change |
| --- | --- |
| `flow_cartogram/component_flow.py` (new) | components, solver input, blended field, push, riding along (plane) |
| `flow_cartogram/sphere_component_flow.py` (new) | the same with great circles and rotations |
| `flow_cartogram/algorithm.py` | pass the new values to the existing rasterizer; add the field right after `velocity_computer.compute`, before normalization |
| `flow_cartogram/options.py` | the fields, validation |
| `flow_cartogram/serialization.py` | save and load the fields |

Removing the two modules and the two hooks removes the feature.

## Steps

**0. Settle what the prototype has not (no library code).** Each result gets a report page.

- **Blend width.** The prototype takes it from the total land area, which grows with the number of continents. The
  proposed rule, 0.44 times the typical region size, leaves the world at 188 km and moves the US from 47 to 165 km. Not
  run.
- **Grid.** All runs used 1024 cells; the library's default is 256. Run 256 and 512.
- **Other inputs.** The synthetic cases (island in a bay, nested rings, combs, close squares) have not been run with
  polygon components and riding along. Add US counties and an archipelago.
- **The component rule** above.
- **Degenerate input.** A component whose values are all zero, and a polygon that shrinks to nothing, must not produce
  infinite rates.

Stop here if the grid or the width rule does not hold.

**1. Plane (first pull request).** The module, the options, the hooks, tests, an explanation page and before/after
figures. Tests:

- with the option off, results are bit-identical to today's;
- US and world converge, with no more invalid polygons than today;
- France and French Guiana fall in different components;
- zero values and tiny polygons give finite results;
- landmarks and displacement coordinates move with the regions.

**2. Sphere (second pull request).** The same on `domain="sphere"`.

**3. Speed (third pull request).** Plane world: about 20 s against 9 s today. Sphere world: about 100 s against 7 s,
almost all in the scaling field. To try: the plane's two filters on the sphere, a coarser grid for the field, compiled
loops.

**4. Workflow.** A second `morph()` pass and ladders of grids. Components are computed from the geometry each call
receives, so landmasses that touch after one pass would merge in the next. The workflow would pass the components of the
input along.

## Known limits, to be documented

- Thinning inside a landmass is unchanged: Canada looks as it does today.
- Interlocking shapes are crushed (tests 21, 30).
- Southern Africa is drawn narrower than today, and Antarctica breaks into pieces; neither is traced.
- The flat world map ends with one invalid polygon.
- The result differs from today's even for a single landmass, because the input is a logarithm.

## Decisions needed

1. One `component_scaling` field in place of `prescale_components`, in 3.0.0.
2. `"flow"` in 3.1, so that it does not hold up 3.0.0.
3. The overlap warning, growth on the sphere and the polygon rule for `"prescale"` as their own pull request before
   3.0.0.
