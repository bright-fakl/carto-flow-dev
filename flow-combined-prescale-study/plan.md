# Plan: component scaling in the flow cartogram

Status: design agreed up to the open decisions below. Two of them came out of the last checks and affect what `"flow"`
does: the solver input (test 76) and the island rule (test 74). Evidence: [summary.md](summary.md). The earlier [evaluation](evaluation.md) (tests 39 to 48) predates the fit; where the two differ,
this page holds.

## What it does

An opt-in mode of the flow morph. Separate landmasses grow and shrink as whole shapes, and the flow moves area only between
the regions within a landmass.

## Algorithm

**Once**

1. **Components** are landmasses, taken from polygons (see below).
2. **Blend width:** 0.773 x 0.02 x sqrt(total land area), and at least 1.5 grid cells (test 67).

**Each iteration**

3. **Rates:** each component's target area against its current area.
4. **Solver input:** `log(target / area)` per region minus its component's share. The flow solver runs on it as today.
   Test 76 speaks for the ratio form instead, `target / area / exp(share) - 1` (open decision 4).
5. **Scaling:** each component grows about its center. On the sphere with even stretching; the factor that corrects area
   growth for angular size is averaged over the component's area (test 71).
6. **Fit:** one rigid motion per component, all from one linear least-squares problem (test 66). It replaces the push and
   riding along of the earlier design.
7. **Blend** of 5 and 6 on the grid: a component counts fully on its own land and fades with distance elsewhere.
8. The blended field is added to the flow field. The library normalizes, steps and tests convergence as today.

### The fit

- Between facing coast points of two components, the water should stretch at the area-weighted mean rate of the two:
  `v_b(p) - v_a(q) = rate x (p - q)`.
- The misfit counts per unit of gap, fades with `exp(-(gap / reach)^2)`, and weighs small components less against large
  ones. Each component is also held in place, as strongly as a coast one reach away would hold it, and does not spin about
  its center.
- **Coast points only, each weighted by the coast length it stands for** (test 70).

## Requirements

| Requirement | State |
| --- | --- |
| Results do not depend on how finely the input is digitized | Mostly met on the sphere (tests 70, 71). Extra vertices on half the world still move region centers by a median 18 km, 147 km at most (vertex weighting: 104 km); untraced. Plain sphere mode: 0 km. |
| Every length derives from the blend width, the reach or the grid | Coast sampling and the reach do not yet. |
| Zero-value regions and vanishing polygons give finite results | Targets must be floored like `error_floor` (test 44). A component collapsing to nothing needs the ridge term of the prototype. |
| A small piece far from its region does not stop the run | **Not met** with rule 3 (test 74). |
| A single component runs the plain morph, bit-identical | Not tried. The log input is not the plain morph's input, and on counties it gives worse results; the ratio input is (test 76). |
| With the option off, results are bit-identical to today's | By construction; to be tested. |

## Components from polygons

Regions are never split in the output.

1. A polygon that touches another region belongs to that neighbor's landmass.
2. The other polygons of a region are linked when the gap between two of them is below 0.04 x sqrt(total land area). A
   linked set that holds the region's largest polygon, or reaches another landmass through rule 1, belongs there; any other
   set is a component of its own. Linking never merges two landmasses.
3. A separate piece smaller than the blend width squared stays with the largest polygon of its region **only if its nearest
   neighboring land belongs to the same region**; otherwise it is a component of its own. Not implemented: the
   prototypes and the library attach such a piece to the largest polygon at any distance.

**Rule 3 needs to change before `"flow"` (test 74).** An islet far from its component is moved fastest by the component's
scaling, the step is normalized by it and the run stalls: the Hawaii counties stall at over 500%. Making every small piece
its own component removes this. The bold condition above would not: the neighbors of the far islets belong to the same
county. It was meant for the thread St. Lawrence Island draws across the Bering Strait (test 68). Rule 3 is already in the
library's polygon components; in `"prescale"` it does no harm compared with today.

Decided 2026-12-14: the solver input is the ratio form, and every small separate piece is its own component (rule 3 is
removed).

Update 2026-12-14: evidence for decisions 4 (solver input) and the island rule is in
[flow-component-decisions](../flow-component-decisions/). It also finds that the thread across the Bering Strait remains
with St. Lawrence Island removed, unlike test 68.

## User surface

```python
component_scaling: "none" | "prescale" | "flow" | None = None
component_strength: float = 1.0                  # flow, 0 to 1
component_blend_width: float | None = None       # flow, map units; None: the rule above
component_reach: float | None = None             # flow, map units: how far components affect each other
```

`component_scaling` replaces `prescale_components`. `None` means unset, so that a Voronoi pre-morph can fill in
`"prescale"`; after a `"flow"` pre-morph, Voronoi's own pre-scaling is skipped. Grid, cut-off and coast sampling are not
options. The result exposes the component of every polygon. Removing the two new modules and their hooks removes the
feature.

## Before implementation (prototype only)

1. **The fit on the plane: done** (test 72). It matches push and riding along. On the plane each component gets one shift,
   not a rotation.
2. **Reach: proposed default 0.163 x sqrt(total land area)** (test 72; 0.65 gives much the same and is slower).
3. **Delivered share: done** (test 73). With the width floor the blended field delivers 0.95 to 1.00 of the share, and
   removing only that part does not remove the stall at 256 cells. Full share proposed.
4. **The island rule** (rule 3 above): deferred; to settle before pull request 9 (test 74).
5. **Counties and archipelagos: done** (tests 75, 76). Island groups of countries keep their shapes. Counties of a few states
   gain nothing; with the log input they get worse. The counties of a whole country fail with and without component
   scaling.

## Pull requests

Each leaves `main` releasable. `"flow"` is not accepted by the options until PR 9.

| # | Pull request | Kind |
| --- | --- | --- |
| 1 | Move component detection out of `prescale.py` into `geo_utils/components.py` | neutral |
| 2 | `component_scaling="none"/"prescale"` replaces `prescale_components` | API break |
| 3 | Polygon component detection with island linking and the island rule, not yet used | neutral |
| 4 | Pre-scaling and its point moves accept polygon groups | neutral |
| 5 | ~~`"prescale"` uses polygon components~~ (dropped 2026-12-13: made several results worse) | behavior |
| 6 | Warn when pre-scaling makes components overlap (#272) | warning |
| 7 | Split the input and velocity steps of the loop into functions (prepared, not yet opened) | neutral |
| 8 | Flat scaling field, fit and solver input as `component_flow.py`, not yet used | neutral |
| 9 | Enable `"flow"` on the plane: share, floor, strength, width, one-component fallback | behavior |
| 10 | Expose the components on the result | addition |
| 11 | `"flow"` in ladders of grids, starting at the first grid that resolves the blend | behavior |
| 12 | Velocity and density modifiers with `"flow"` | behavior |
| 13 | Restructure the sphere scaling helpers for reuse | neutral |
| 14 | Sphere scaling field and fit, not yet used | neutral |
| 15 | Enable `"flow"` on the sphere | behavior |
| 16 | Speed | neutral within a tolerance |
| 17 | Explanation page, how-to and gallery figure | docs |

## Speed

Sphere prototype, seconds per run, unoptimized:

| | US, 512 | World, 512 | World, 256 |
| --- | --- | --- | --- |
| Plain sphere mode | 1 | 4 | 6 |
| With component scaling | 23 | 56 to 62 | 48 |

Flat prototype, fit, 512 cells, unoptimized: US states 11 s against 2 s; world 14 to 68 s against 4 s; counties of the
contiguous states (194,000 vertices) 54 s against 6 s, both stalled. Timings were taken with other work on the machine.

Nearly all of it is the scaling and fit. To try, none measured: fit on coast points sampled at equal distances; recompute
the fit and blend distances every few iterations; compiled loops.

## Known limits, to be documented

- Thinning inside a landmass stays: Canada and Russia are drawn thin.
- Interlocking shapes are crushed, with or without component scaling.
- Where one landmass holds almost everything (counties), component scaling changes little.
- The counties of a whole country do not converge, with or without component scaling (test 75).
- The world map at 256 cells stops just above the tolerance (12.8% with the log input, 21.9% with the ratio input).
- The result depends on the grid through the minimum blend width.

Open, left for now (2026-12-14): just off the coasts the landmass motion fades within a few cells (the blend width is at its
floor of 1.5 cells on the maps tried), so offshore landmarks and displacement coordinates can be badly distorted. A
wider blend width broadens the band without removing it. Untried: fill the water by a smooth interpolation between the
motions of the surrounding coasts.

Cause of the thread across the Bering Strait (2026-12-14, [flow-bering-thread](../flow-bering-thread/)): other landmasses weigh in on a coast across narrow
water. Every landmass but the nearest fades by the ratio of distances: flat maps since pull request 294; the sphere field of step 14
has to do the same.

The prototype's even stretching grew components at twice the intended rate (factor `2 / <cos>` instead of `1 / <cos>`);
pull request 296 uses the intended rate. Sphere results of the earlier tests were computed with the doubled rate.

## Considered and left out

- **Scaling per region on top of the component scaling** (test 69): Russia 0.23 to 0.28, some regions worse, invalid
  geometry up.
- **Applying scaling to vertices instead of the grid:** the grid field keeps neighboring coasts from crossing.
- **A density instead of a velocity field** (tests 49 to 65): a density cannot express the rigid motions.
- **Growth on the sphere in `"prescale"`:** `"flow"` covers growth.

## Open decisions

1. Delivered share. Proposed: full share (test 73).
2. Default for the reach (after step 2 above).
3. Speed needed before `"flow"` is released.
4. Solver input: log, as planned, or ratio. Proposed: ratio (test 76); to be run on the sphere first.
5. Island rule: every small piece a component of its own; attached only within some distance, which needs a new length and
   a test; or another rule. A piece of its own is the simplest; on the world map at 256 cells it converges with one of
   three variants (test 74).
