# Evaluation of the plan: component scaling in the flow cartogram

Evaluates [plan.md](plan.md). Evidence: tests 39 to 48 of [summary.md](summary.md). No library code has changed.

## Verdict

The design is viable on the plane and on the sphere, but not as written. Three things must change before it is
implemented:

1. **Remove only the delivered part of the share.** With the whole share removed, a size change that the blended field
   cannot deliver is never corrected. This draws a long spike from interlocking shapes (test 43) and stalls the world map
   at 256 cells (test 41).
2. **Require a grid that resolves the blend.** At the default 256 cells the world map stalls and grows thin threads in
   flow mode. It converges from 384 cells (tests 40, 41).
3. **Floor the targets** like `error_floor`. The log input of the prototype does not converge with one zero-value region
   (test 44).

With these, the world and US maps converge at 512 and 1024 cells and every synthetic case passes. US counties converge
with neither the library nor flow mode (test 46).

## Plan items

| Plan item | Verdict |
| --- | --- |
| Components from polygons | Keep. Say that linking never merges two landmasses, else Indonesia joins Asia to Papua New Guinea (test 39). |
| Cut-off "a few blend widths" | Change to 0.04 x sqrt(total land area) (world 486 km, US 122 km), so that it does not depend on how finely the map is divided. |
| Small pieces stay with the largest polygon | Keep, for pieces below the blend width squared. |
| Blend width 0.44 x sqrt(median region area) | Keep (test 40; counties, test 46). |
| Other lengths | Missing from the plan. The push gap and search distance, the riding reach and the coast sampling must all derive from the width. The prototype tied them to the total area and to vertex spacing. Sample coasts by length; never densify the input. |
| Solver input: log ratio minus the whole share | Change to the delivered share, with floored targets. Cost: Greenland 0.77 to 0.52 at 1024 cells. |
| "Added to the solver's field before normalization" | Keep. Divide the scaling field by `area_scale`, as the input is. |
| Riding along, push | Keep. Neither causes a failure (test 43). |
| Grid | Missing. Warn when a cell is larger than the blend width (see decisions). |
| "The log input differs from today's even for one landmass" | With one component there is nothing to scale: run the plain morph, so the result is bit-identical. Not tried. |
| Ladder of grids: flow on every level | Refuted (test 42). Flow needs every level to resolve the blend: start the ladder at the first such level. |
| Second pass: pass the components along | Drop. No regions merge after a first pass (test 48). |
| Modifiers | Velocity: apply to the morph's field before adding the scaling; today's order applies it after normalization, so the block in `algorithm.py` must be reordered. Density: feed the solver `target_density x (1 + source)`. The velocity is the same, and modifiers, saved internals and field animations keep seeing densities. No change to `DensitySmooth` (test 48). |
| `component_scaling` in place of `prescale_components` | Keep. Serialization stores only `n_iter`, `dt`, `mean_tol` and `max_tol`, so there is nothing to migrate there. |
| Voronoi pre-morph | Keep: fill `"prescale"` when unset, skip Voronoi's own pre-scaling after `"flow"`. |
| Tiles pre-morph, symbol `pre_scale` | No change needed. |
| Overlap warning | Keep; it costs 0.05 s on the world map. The number in the plan is wrong: pre-scaling overlaps 2.0% of the area; 64.6% is after the morph. |
| Polygon rule for `"prescale"` | Keeps South America better. World overlap rises from 2.0% to 3.8% and the morph stalls with either rule (test 47). |
| Growth on the sphere | Recommend leaving it out of 3.0.0: it adds to the sphere the overlap and stall that the plane has (#272), and `"flow"` covers growth. |
| Speed | Plane: 2 to 5 times the library's time (world 1024: 16 s against 8 s; US 256: 4 s against 1 s; counties: 134 s against 11 s). Sphere at 256 and 512: about 25 to 30 s against 9 to 12 s; at 1024 about 100 s against 7 s. |

Also affected: `CHANGELOG.md`, the 3.0 migration guide, four explanation pages, `how-to/reduce-boundary-distortion.ipynb`
and `how-to/index.md`, and five test files that use `prescale_components`. The benchmarks do not use it.

## Revised user surface

```python
component_scaling: "none" | "prescale" | "flow" | None = None
component_strength: float = 1.0                  # flow, 0 to 1
component_blend_width: float | None = None       # flow, map units; None: from the typical region size
component_follow_reach: float | None = None      # flow, map units; None: from the blend width; 0: off
```

Grid, cut-off and coast sampling are not options. The result exposes the component of every polygon.

## Pull requests

Each leaves `main` releasable. `"flow"` is not accepted by the options until PR 9. Sizes are changed lines including
tests and docs, estimated from the prototypes. "Neutral" means results are bit-identical.

| # | Pull request | Kind | Files | Lines | Needs | Reviewer looks at |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Move component detection out of `prescale.py` into `geo_utils/components.py` | neutral | `geo_utils/components.py`, `prescale.py`, `__init__.py` | 150 (mostly moved) | - | imports and public names unchanged |
| 2 | `component_scaling="none"/"prescale"` replaces `prescale_components` | API break | `options.py`, `algorithm.py`, `workflow.py`, `voronoi_cartogram/api.py`, `cartogram.py`, `sphere_prescale.py`, docs, migration guide, CHANGELOG, tests | 250 | - | names and messages; `None` handling in the Voronoi pre-morph |
| 3 | Polygon component detection with island linking, not yet used | neutral | `geo_utils/components.py`, new test file | 200 | 1 | the three rules; no merging of landmasses |
| 4 | Pre-scaling and its point moves accept polygon groups; callers still pass regions | neutral | `prescale.py`, `sphere_prescale.py` | 150 | 3 | landmarks and coords of split regions |
| 5 | `"prescale"` uses polygon components | behavior | `algorithm.py`, `sphere_prescale.py`, docs, figures | 100 | 4 | world and US figures; France and French Guiana; Voronoi and symbol `pre_scale` unchanged |
| 6 | Warn when pre-scaling makes components overlap | behavior (warning) | `prescale.py`, `sphere_prescale.py` | 90 | 5 | threshold; no false warning on the US |
| 7 | Restructure the input and velocity steps of the loop into functions | neutral | `algorithm.py` | 100 | - | order of density modifier, solve, normalization, anisotropy |
| 8 | Flat scaling field, push and solver input as a new module, not yet used | neutral | `flow_cartogram/component_flow.py`, unit tests | 350 | 3 | rates and units; coast sampling; two-square and nested-ring tests |
| 9 | Enable `"flow"` on the plane: delivered share, floor, `component_strength`, `component_blend_width`, grid warning, one-component fallback | behavior | `options.py`, `algorithm.py`, `component_flow.py`, `voronoi_cartogram/api.py`, tests, figures | 300 | 2, 7, 8 | world and US at 512; combs; zero values; off is bit-identical. Rejects ladders, anisotropy, density modifiers and the sphere with a clear error |
| 10 | Riding along and `component_follow_reach` | behavior | `component_flow.py`, `options.py`, figures | 100 | 9 | Madagascar against Africa; reach 0 reproduces PR 9 |
| 11 | Expose the components on the result | addition | `cartogram.py`, `algorithm.py`, tests | 100 | 9 | form of the attribute |
| 12 | `"flow"` in ladders of grids | behavior | `workflow.py`, `grid.py`, tests | 100 | 9 | start level; components of the input on every level |
| 13 | Velocity and density modifiers with `"flow"` | behavior | `algorithm.py`, tests | 100 | 9 | each modifier once, with figures |
| 14 | Restructure the sphere scaling helpers for reuse | neutral | `sphere_prescale.py`, `sphere_rings.py` | 100 | 4 | bit-identical sphere results |
| 15 | Sphere scaling field and push, not yet used | neutral | `sphere_component_flow.py`, unit tests | 300 | 8, 14 | even stretching; rotations; antimeridian |
| 16 | Enable `"flow"` on the sphere | behavior | `algorithm.py`, `sphere_component_flow.py`, figures | 150 | 9, 15 | world at 256 and 512; delivered share on the sphere |
| 17 | Riding along on the sphere | behavior | `sphere_component_flow.py`, figures | 80 | 16, 10 | as PR 10 |
| 18 | Speed of the scaling field, sphere first | neutral within a tolerance | the two modules | 200 | 16 | timings; largest difference of the fields |
| 19 | Explanation page, how-to and gallery figure | docs | `docs/` | 250 | 9 to 17 | behavior and limits only |

PRs 1 to 6 improve `"prescale"` on their own. PRs 1 to 13 give a releasable plane-only `"flow"`; 14 to 18 are the
sphere, which carries the most new code and the least testing.

## Open decisions

1. **Delivered share.** Recommended: yes. It removes the spike and the worst coarse-grid stall, and costs part of
   Greenland's shape (0.77 to 0.52). The alternative, strength 0.5 by default, gives up more shape everywhere.
2. **Default grid.** Flow on the world map needs 384 cells or more. Recommended: keep the default and warn, naming a grid
   that resolves the blend. Alternative: flow uses 512 when no grid is given.
3. **Cut-off from the map's extent** instead of the blend width. Recommended: yes.
4. **Growth on the sphere in `"prescale"`.** Recommended: leave it out.
5. **Polygon rule for `"prescale"`** although it raises the world overlap from 2.0% to 3.8%. Recommended: yes, for the
   shapes and for one rule in both modes.
6. **Islands that are separate regions** (Hawaii by county) are scaled separately. Recommended: document it. Linking
   across regions would join countries across straits, Japan with Korea.
7. **One component:** run the plain morph. Recommended: yes.
8. **Fine subdivisions** (counties): document that flow mode does not help there.

## Not verified

- The delivered share on the sphere, and the planned component rule, width and floor on the sphere.
- Landmarks, coords and probes in a run with flow mode (by the code, they move with the summed field).
- Modifiers in a morph; the one-component fallback; the shifted form of the solver input.
- Ladder levels after the first with flow mode (every working ladder converged on its first).
- Growth on the sphere.
- Grid requirement on maps other than the world and the US.
