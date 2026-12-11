---
title: "Zero-value handling study"
description: How every public cartogram function treats a region whose value is zero, measured on a 3 x 3 grid and the US states. The flow cartogram works as designed (the region shrinks to a speck below the error floor and the run converges), but it needs about size / (dt x cell) iterations, so a run cut by n_iter reports "completed" with a large error. Voronoi and compaction raise, and partition_geometries (shrink) leaves a 0.1 % polygon. One rule and a size estimate per function.
kind: exploration
url: https://bright-fakl.github.io/carto-flow-dev/zero-value-handling-study/
topic: flow, voronoi, symbol, proportional, noncontiguous
project: carto-flow
status: led-to
related: exploration-overview, voronoi-zero-weight-pr, compaction-zero-target-pr, partition-zero-core-pr
date: 2026-12-09 21:00
before: main at baabe09 (PR 237 merged: collapsed regions with value zero accepted by the flow cartogram)
after: scratch scripts only (data/); the library is unchanged; one prototype patch for partition_geometries (data/proto_partition_zero_core.patch) is not committed
inputs: 3 x 3 grid of unit squares (value 4, centre 0; densified to 0.05 for the flow and compaction) and the 49 contiguous US states (carto_flow.data.load_us_census, Albers, Population, Wyoming or Texas set to 0); defaults except where stated; grid 256 for the flow; 2 numba threads
closed: 2026-12-11 02:18
---

Investigation only: nothing under `src/` changed. Labels: **[measured]** by a script in `data/` (or `make_figures.py`), **[code]** read from the source, **[inference]** reasoning that was not tested. The study was run by an agent; numbers come from its scripts and JSON files.

## 1. Summary and recommendation

**Recommended rule.** A zero value is valid input for every cartogram function. The region ends with area 0 (an empty or zero-area polygon, a point) or with no symbol; the function does not warn and does not fail for it; the other regions share the available area by their values. The proportional functions, the noncontiguous cartogram and the symbol layouts already do this [measured].

**Flow cartogram: no convergence bug [measured].** The region shrinks and the run converges under defaults: 3 x 3 grid in 127 iterations (grid 256), Wyoming = 0 in 150. The final area is a speck of about `error_floor x mean target area` (0.1 %), the error is below `max_tol`, `converged` is set; the convergence flag and the stall rule behave as designed. A result of "completed, max log2 error about 9.4" appears only when the iteration budget ends first: Texas = 0 after 100 iterations gives max log2 error 9.38; the 3 x 3 grid after 100 iterations at grid 256 gives 5.0 (area still 3 % of the original). The cause is speed, not detection: the boundary of a zero-valued region moves at about 0.9 of the maximum speed, and the step moves the fastest point at most `dt` cells per iteration, so the number of iterations grows with the size of the region in cells (3 x 3: 37, 71, 127, 235 iterations at grids 64, 128, 256, 512).

**What is not right [measured].**

1. A zero-valued region does not end at area 0 but at a speck (0.1 % of a mean target area) shaped like a thin X where its neighbors meet (`zero_treatments.png`). That fits the error floor, not the rule "area 0".
2. Voronoi raises `ValueError: all weights must be positive` for every backend and for the premorph path, although `check_input(..., zero="ok")` lets the value through. `ExactBackend` ignores weights (it warns) and still raises.
3. `compact_coverage(target_areas=...)` raises for a zero (`check_input` default `zero="error"`). With a tiny positive target (1e-3) it warns: the region misses its target by 1710 % (area 0.0051 against 0.0003), because the mesh solver cannot shrink a region to a speck.
4. `partition_geometries(method="shrink")` returns a polygon of 0.1 % of the area for a zero fraction when it is the core, while `shrink` and `split` return an empty polygon. Cause: a `max(0.001, ...)` clamp in `shrinking.py` [code].

**Changes, in order of value per effort**

| # | Change | Size | Needs your decision |
|---|---|---|---|
| 1 | Voronoi: drop zero-weight rows before the solver, use the union of all rows as the boundary, re-insert them as zero-area cells | M, 1.5 to 2 days | Form of the zero cell: empty polygon, zero-area polygon at the generator, or Point |
| 2 | Flow: document the iteration need of a zero region (about size / (dt x cell)) next to `error_floor`; optionally turn a final speck into a zero-area polygon | S, 0.5 day (+0.5 for the option) | Collapse the speck at the end? |
| 3 | `partition_geometries` shrink: empty core for a zero fraction (7 lines, prototype in `data/proto_partition_zero_core.patch`; the 25 tests of `test_proportional_cartogram.py` pass) | S, 0.25 day | none |
| 4 | Compaction: accept a zero in `target_areas` | S, 0.5 to 1 day | Meaning of a zero target (section 5) |
| 5 | One parametrized test "one zero value" over all public cartogram functions (the table of section 3 as a test) | S, 0.5 day | none |

Total about 3.5 to 4.5 days. Items 3 and 5 need no decision.

## 2. Flow cartogram

### 2.1 What happens to the zero-valued region [measured]

The region keeps its polygon, its density is 0, and the density field minus its mean drives the flow.

- **Density.** The minimum of the density field over its mean is 0 at every recompute while the region is at least a few cells large (`rho_min_over_mean` in `data/q1_flow_trace.json`). The velocity solver does not divide by the density, so there is no singularity.
- **Velocity.** The mean speed at the vertices of the region is 0.87 to 0.91 of the maximum on the 3 x 3 grid (minimum 0.45) and 0.26 to 0.35 on Wyoming. The step is `dt x cell / max speed`, so the boundary moves up to `dt` cells per iteration.
- **Area.** Roughly linear in the first half, exponential at the end. The log2 error of this region is the max error of the map until it is small.
- **Error.** `log2(max(area, eps) / max(target, eps))` with `eps = error_floor x mean target`: for target 0 it is `log2(area / eps)`, 9.9 at the start on the 3 x 3 grid. This is a true statement (the area is 1000 times the floor), not an artifact.
- **Convergence flag.** `converged = mean_error < tol and max_error < tol` becomes true when the area is below about `1.1 x eps`: 3 x 3 grid 256 ends at 0.00097 against eps 0.0011.
- **Final status.** `converged` if the floor is reached within `n_iter`, otherwise `completed` (or `stalled`). Detection works; the region needs many iterations.

![3 x 3: area, error and boundary speed](zero_3x3_trace.png)

| Case (zero region) | grid | dt | n_iter | status | iterations | zero-region area at the end | max log2 error | others max log2 | invalid regions |
|---|---|---|---|---|---|---|---|---|---|
| 3 x 3 centre | 64 | 0.2 | 500 | converged | 37 | 0.0007 | 0.01 | 0.01 | none |
| 3 x 3 centre | 128 | 0.2 | 500 | converged | 71 | 0.0009 | 0.02 | 0.02 | none |
| 3 x 3 centre | 256 | 0.2 | 500 | converged | 127 | 0.0010 | 0.00 | 0.00 | none |
| 3 x 3 centre | 512 | 0.2 | 500 | converged | 235 | 0.0011 | 0.07 | 0.00 | none |
| 3 x 3 centre | 256 | 0.2 | 100 | **completed** | 100 | 0.033 (3 % of the start) | **5.03** | 0.01 | none |
| 3 x 3 centre | 256 | 0.5 | 500 | converged | 54 | 0.0011 | 0.12 | 0.00 | none |
| Wyoming | 256 | 0.2 | 500 | converged | 150 | 1.5e8 m2 (floor 1.6e8) | 0.10 | 0.10 | none |
| Wyoming | 256 | 0.2 | 100 | **completed** | 100 | 2.3e10 (9 % of the start) | **7.19** | 1.06 | none |
| Wyoming | 256 | 0.5 | 500 | converged | 69 | 1.3e8 | 0.06 | 0.06 | none |
| Texas | 256 | 0.2 | 100 | **completed** | 100 | 1.1e11 (16 %) | **9.38** | 1.67 | none |
| Texas | 256 | 0.2 | 500 | completed | 500 | 4.7e8 (0.4 cell) | 1.57 | 0.26 | 22, 35 |
| Texas | 256 | 0.5 | 500 | completed | 500 | 3.7e8 | 1.22 | 0.28 | 16, 21, 22, 35, 40 |
| Texas | 256 | 0.2 | 2000, stall off | converged | 1119 | 1.7e8 | 0.13 | 0.04 | 21, 22, 35 |
| Texas | 256 | 0.2 | 2000, `area_tol_cells=0.5` | converged | 434 | 5.8e8 | 1.86 (excused) | 0.01 | 22, 35 |

Grid scan of the 3 x 3 case (`data/q1_error_floor_scan.json`: zero at the centre, an edge and a corner; grids 64 to 512; raw and densified input; 24 runs per setting): with the default floor all 24 runs converge, final area 0.0007 to 0.0011. With `error_floor=0` all 24 end `stalled` at iteration 40 with infinite errors, and the zero region is still 0.01 % to 81 % of its original area. An earlier note said that a zero target disables convergence detection with infinite errors; that holds only without the floor.

![US states: error of the zero-valued state and of the map](zero_states_trace.png)

Texas is the slow case: the region falls to 16 times the floor in about 110 iterations, then the tail is slow (a region of about one cell is only weakly represented by the density, see `docs/explanations/flow-cartogram-algorithm.md` [code]) and the neighbors that rush in tangle (invalid regions 22, 35 in `Cartogram.invalid_regions`; these are neighbors, not the zero region, and were not investigated further). That is the generic behavior of a region that must lose a very large area, not a property of the floor. `dt` 0.5 halves the iterations for Wyoming and the 3 x 3 grid and doubles the tangling on Texas.

### 2.2 Is it a bug, and the smallest fix

Not a bug in the error, the floor, the convergence test or the stall rule. What looked like a contradiction of `error_floor` is a cut budget: with `n_iter=100` a zero region is 3 % to 16 % of its original area and the max error is 5 to 9.4. Smallest changes, none required for correctness:

- Document the iteration need next to `error_floor` and `n_iter` ([inference] about `size / (dt x cell)`; measured 37 to 235 on the 3 x 3 grid, 150 for Wyoming, 1119 for Texas).
- Optional: expose the information that a zero-target region is still above the floor (`Cartogram.n_unresolved` and the region list); a warning would break the rule "no warning".

### 2.3 Three treatments compared [measured]

| Treatment | 3 x 3 iterations | Wyoming iterations | Result for the map | Max area error of the other regions (Wyoming) |
|---|---|---|---|---|
| a. Region keeps its polygon, the flow shrinks it (current) | 127 | 150 | Contiguous, no hole: neighbors close the gap, union area 100.03 % of the input union | 7.0 % (mean 1.0 %) |
| b. Region replaced by a point (collapsed, accepted since PR 237) | 1 | 102 | Hole remains: union area 96.8 % of the input (the area of Wyoming); neighbors do not grow into it | 8.7 % (mean 0.45 %) |
| c. Region dropped before the run | 1 | 102 | Identical to b (a point has no density) | 8.7 % |

On the 3 x 3 grid b and c finish in one iteration because the other eight regions are already on target; the map keeps a hole of the area of the zero region. A cartogram that drops the area of a zero-valued state but keeps its outline as a hole misleads; only (a) gives a map without a hole, at the price of the iterations. The recommended rule keeps (a). Pre-shrinking the zero region at the start does not help: the freed area lies outside every region and is filled with the mean density, so nothing pulls the neighbors into it [inference from b].

![3 x 3 and Wyoming = 0: input, flow shrinks, collapsed, dropped](zero_treatments.png)

Source: `make_figures.py`; numbers: `data/q1_variants.json`.

## 3. Survey of every public cartogram function [measured]

One of nine regions has value 0 (`data/q2_survey.py`, `data/q2_survey.json`). "Works" means a result with no warning.

| Function (variant) | Now | Zero region in the output | Others |
|---|---|---|---|
| `create_flow_cartogram`, defaults, densified input | works, converged in 127 iterations | polygon of area 0.00097 (0.1 % of a mean target area), thin X sliver | max area error 0.27 % |
| `create_flow_cartogram`, raw 3 x 3 input | warns about long segments (not zero related), works | 0.00095 | max error 2.8 % (no densification) |
| `create_flow_cartogram`, region already a point (PR 237) | works, 1 iteration | zero-area polygon, stays a point, hole stays | on target |
| `create_voronoi_cartogram`, RasterBackend power diagram | **raises** `all weights must be positive` | none | none |
| ... RasterBackend geodesic | **raises**, same | none | none |
| ... ExactBackend (weights are ignored) | **raises**, same, although the backend ignores weights | none | none |
| ... `premorph=True` | **raises**, same | none | none |
| ... CVT (`weights=None`) | works (zero not representable) | cell of 1.0 (equal cells) | n/a |
| ... weight 1e-6 instead of 0 | works | cell of 2.8e-7 | error 3e-8 |
| ... workaround: drop the zero row, `boundary=union of all rows`, RasterBackend | works | row absent | 8 cells of 1.125, union area 9.0 |
| `create_noncontiguous_cartogram` (reference densest/largest, multipart group/parts, `max_scale=None`) | works | polygon of area 0 | areas exact |
| `split` (sequential, treemap), fractions [.5, 0, .5] | works | empty polygon | exact |
| `shrink` (area, shell, isotropic), [.25, 0, .75] | works | empty polygon | within `tol` |
| `partition_geometries` split, normalization maximum or sum | works | empty polygon | exact |
| `partition_geometries` shrink, normalization maximum or sum | works, **inconsistent** | polygon of area 0.00099 (0.1 % clamp in `shrinking.py`), not empty | within `tol` |
| `partition_geometries`, normalization None, values 4 | raises (fractions above 1; not zero related) | n/a | n/a |
| `generate_dot_density` | works | 0 dots | 100 each |
| `centroid`, `dorling`, `demers`, `geographic`, `dorling_grouped` cartograms | works | symbol of area 0 (degenerate polygon, row kept) | equal sizes |
| `create_symbol_cartogram` layouts `centroid`, `packing`, `flow_density`; `size_scale` sqrt, linear, log | works | symbol of area 0, row kept | equal sizes |
| `create_symbol_cartogram` layout `tiles`, `size="v"` | works | tile of area 0, row kept | equal tiles |
| `create_symbol_cartogram` layout `tiles`, `tile_count` 0 | works | no tile, no row (32 tiles for 8 regions of 4) | 4 tiles each |
| `compact_coverage(target_areas=values)` (array or column) | **raises** `Value is missing, infinite, negative or zero in 1 row` | none | none |
| ... `target_areas` with 1e-3 instead of 0 | **warns**: 1 region misses its area by 1710 % | polygon 0.0051 against target 0.0003 | 0.06 % |
| ... applied to the flow output with `target_areas=None` | works, no warning | keeps its speck (0.00097) | unchanged |

Not run on purpose (inputs a function cannot or barely handles at scale): the all-zero map, negative values, geographic coordinates.

Inconsistencies: (i) Voronoi `check_input(zero="ok")` and the solver contradict each other; (ii) `shrink` and `partition_geometries(shrink)` differ for the same fraction; (iii) flow and Voronoi are the only functions where the zero region should have area 0 and does not (flow: speck; Voronoi: raises); (iv) symbol layouts keep a row of area 0 while `tiles` with `tile_count` has no row for the region; both follow "area 0 or no symbol" and need no change.

## 4. Changes per function

| Function | Change | Size | Decision |
|---|---|---|---|
| Flow | Document the iteration need and the speck; keep `error_floor`. Optional post-step turning the speck into a zero-area polygon (last snapshot only) | S 0.5 to 1 day | Collapse the speck? It would break the vertex correspondence of the last snapshot [inference]; the speck is 0.1 % of a mean region, so leaving it and documenting it is simpler |
| Voronoi | Zero-weight rows removed before the field solver; boundary = union of all rows; rows re-inserted in `to_geodataframe`, cells and history; zero-area cells not reported as degenerate. `ExactBackend`: skip the weight check (weights ignored). Test per backend and `premorph` | M 1.5 to 2 days (the result object is indexed by row in several places) [inference] | Form of the zero cell |
| Noncontiguous | none; add the test | 0 | none |
| Proportional | `partition_geometries` shrink: empty core for a zero fraction (prototype) | S 0.25 day | none |
| Dot density | none | 0 | none |
| Symbol (all layouts incl. tiles) | none | 0 | none |
| Compaction | Accept zero in `target_areas` (`check_input(zero="ok")`) and handle it | S 0.5 to 1 day | Meaning of a zero target (section 5) |
| Shared | One parametrized test; one docstring sentence per function ("a zero value gives a region of area 0") | S 0.5 day | none |

## 5. Open questions (need your decision)

1. **Voronoi zero cell.** Empty polygon, zero-area polygon at the generator, or Point? Symbol layouts return a degenerate polygon at the position, noncontiguous a zero-area polygon, `split` an empty polygon, the flow (PR 237) keeps a collapsed polygon. One convention would simplify the rule.
2. **Speck in the flow.** Keep the 0.1 % speck (recommended) or collapse regions below the floor to a point at the end of the run?
3. **Compaction target of zero.** Compaction moves a mesh and cannot remove a region of normal size (a 1e-3 target misses by 1710 %). Options: (a) raise with a clear message that points at the flow cartogram first; (b) accept zero only for a region whose current area is already below the error floor (the flow output) and hold that area; (c) shrink it by a flow-like step. Recommended: (b).
4. **Hint for a cut budget.** Should `completed` with a zero-target region far above the floor give a hint? The rule says no warnings for zero; `Cartogram.n_unresolved` could carry it silently.
5. **Is an iteration need of 150 to over 1000 acceptable?** A zero-valued state needs 150 (Wyoming) to 1119 (Texas) iterations at grid 256. A faster treatment would change the flow (for example a larger step for regions with target 0); none was found that does not tangle the neighbors (dt 0.5: 5 invalid regions on Texas against 2).

## 6. Files

- `data/q1_flow_trace.py`, `.json`: per-iteration area, error and boundary speed of the zero region, 3 x 3 grid and states.
- `data/q1_error_floor_scan.json`: the 3 x 3 grid scan with and without `error_floor` (48 runs).
- `data/q1_variants.py`, `.json`: treatments a, b, c.
- `data/q1_texas_long.py`, `.json`: Texas with 2000 iterations and with `area_tol_cells`.
- `data/q2_survey.py`, `.json`: the survey of section 3.
- `data/proto_partition_zero_core.patch`: prototype for the `partition_geometries` shrink core (also uncommitted in the agent's worktree, `shrinking.py`).
- `make_figures.py`: the three figures.

Reproduce from a carto-flow checkout of main at baabe09: `PYTHONPATH=src NUMBA_NUM_THREADS=2 python data/q1_flow_trace.py` (about 10 minutes); the other scripts take one to five minutes each.
