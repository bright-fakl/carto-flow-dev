# Plan: component scaling in the flow cartogram

Status: proposal. Nothing in the library has changed. Evidence: tests 17 to 38 of [summary.md](summary.md).

## What it does

An opt-in mode of the flow morph. Separate landmasses grow and shrink as whole shapes, and the morph moves area only
between the regions within a landmass.

1. **Components** are touching polygons (not regions, test 37). A polygon narrower than the blend width stays with the
   largest polygon of its region.
2. **Solver input:** `log(target area / area)` per region, minus the share of its component (tests 31, 32).
3. **Scaling:** each component's growth about its center, blended by distance. On the sphere with even stretching
   (test 34).
4. **Push:** components whose scalings would close the water between them are moved apart.
5. **Riding along:** a smaller component is shifted by what a larger one does at its facing coast (test 36).
6. The sum of 3 to 5 is added on the grid to the solver's field. The library then normalizes, steps and tests
   convergence as it does today.

## User surface

```python
component_scaling: float = 0.0          # 0: off. 1: the scaling does all of a component's size change (test 38)
component_blend_width: float | None = None   # map units; None: from the typical region size
```

The push threshold and the reach of riding along are fixed multiples of the blend width. They are not options.

Combinations that raise an error at first: `prescale_components`, `anisotropy`, `density_mod`, `Dx`/`Dy` other than 1,
and the validity repairs.

## Code

| Where | Change |
| --- | --- |
| `flow_cartogram/component_flow.py` (new) | components, solver input, blended field, push, riding along (plane) |
| `flow_cartogram/sphere_component_flow.py` (new) | the same with great circles and rotations |
| `flow_cartogram/algorithm.py` | pass the new values to the existing rasterizer; add the field right after `velocity_computer.compute`, before normalization |
| `flow_cartogram/options.py` | the two fields, validation |
| `flow_cartogram/serialization.py` | save and load the two fields |

Removing the two modules and the two hooks removes the feature.

## Steps

**0. Settle what the prototype has not (no library code).** Each result gets a report page.

- **Blend width.** The prototype takes it from the total land area, which grows with the number of continents. The
  proposed rule, 0.44 times the typical region size, leaves the world at 188 km and moves the US from 47 to 165 km. Not
  run.
- **Grid.** All runs used 1024 cells; the library's default is 256. Run 256 and 512.
- **Other inputs.** The synthetic cases (island in a bay, nested rings, combs, close squares) have not been run with
  polygon components and riding along. Add US counties and an archipelago.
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

## Separate from this

`prescale_components` also takes components from regions, so it scales Europe and the Americas as one. It can be fixed
on its own.

## Decisions needed

1. The names `component_scaling` and `component_blend_width`.
2. Release in 3.1, so that it does not hold up 3.0.0.
3. Whether to fix `prescale_components` now.
