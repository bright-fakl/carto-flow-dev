---
title: "Flow plateau study"
description: Why the flow cartogram error plateaus near 0.1 % on the states and 0.03 % on the districts, and which fix removes it. The step floor (dt / 8) is the cause; lowering it to 1e-5 converges the states to 1e-6 in 151 iterations (0.3 s) and changes no run that does not reach the floor.
kind: exploration
issue: 202
url: https://github.com/bright-fakl/carto-flow/issues/202
topic: flow
project: carto-flow
status: led-to
closed: 2026-12-09 21:00
related: flow-convergence-synthesis
date: 2026-12-09 18:00
before: main at 245a7b5 (StepController FLOOR = 0.125)
after: scratch prototypes in a worktree (data/harness.py subclasses StepController); the prototype of the recommended fix is a one-constant change in stepsize.py plus tests, not pushed
inputs: US states (49 regions, contiguous) and congressional districts (432 regions, simplify 1000), grid 256 unless stated, tolerances 1e-6 and stall rule off unless stated, 2 numba threads, one run per cell (the districts ladder partly overlapped other runs, so its times are upper bounds)
---

Investigation only: nothing under `src/` changed on `main`. Labels: **Measured** by an experiment in `data/`, **Inference** reasoning that was not tested. The study was run by an agent; the numbers come from its scripts and JSON files in `data/`.

## 1. Summary and recommendation

**Recommendation** (checked against the #123 case set, section 9). Lower `stepsize.FLOOR` from 0.125 to 1e-5 and keep the first-steps limit of a restart at 0.125 as a new constant `RESTART_FLOOR`. The shrink rule, its threshold, its strength and its dead band stay. The dead band (10 % of `log2(1 + max_tol)`) already stops the shrinking when the errors no longer alternate. No option and no default changes; only the docstring of `adaptive_dt` changes ("down to `dt * 1e-5`").

Measured:

- **Cause.** At the floor the error is proportional to the step. Floor 0.125 gives 0.05 to 0.17 % on the states, floor 1/64 gives 0.001 %, floor 1e-3 gives 0.0005 %, and floor 1e-5 converges to 1e-6 (the step ends at 1.9e-4 of `dt`, so the floor itself is not reached).
- **Effect.** States, tolerances 1e-6: converged after 151 iterations, 0.3 s (default: 0.049 % after 2560 iterations, 8.5 s). Grids 128 and 512: 101 and 254 iterations.
- **Runs that never reach the old floor are unchanged** (same iterations, same coordinates). On the wider case set of #123 (section 9), 34 of 36 converging cases are identical, one is better, and one is slower: the multiresolution districts run at 0.2 %/0.4 % needs 334 iterations instead of 280, with a lower final error (0.196 % against 0.378 %). The default budget is `n_iter=500`.
- **Not fixed.** Districts (grid 256, recompute interval 10) end at 1.0e-3 % instead of 2.6e-2 %. Two California districts hold the error at +1.5e-5 (log2), constant for 1300 iterations, with no sign alternation. Recompute interval 6, 5 or 3, or `density_rasterization="center"`, converge the same run in 178 to 274 iterations; interval 8 leaves other regions behind. The mechanism is not established.

## History of the floor

- 2026-10-09: `dt / 8` first appears in an exploration brief as an example ("floor at some minimum, e.g. dt/8"); the prototypes copied it.
- 2026-10-11: floors of 1/4, 1/8 and 1/16 were compared for the first controller, which let the step grow back. 1/8 and 1/16 gave the same iteration counts and 1/16 oscillated less near the target (median 0.07 % against 0.14 %); 1/8 was kept as the more conservative value.
- 2026-10-11, merged in #123: the rule changed to shrink only. The floor carried over; no new comparison of floor values is recorded.

The floor was not derived. It does limit the damage of a shrink that fires too early, since the step never grows back; #123 saw early firing with a more sensitive trigger and on anisotropy runs.

## 2. Questions

1. Why does the best iterate keep improving at a constant step while the recorded error stays flat?
2. Is there an error floor from the density or velocity field, independent of the step?
3. Which fix removes the plateau over the same ladder: (a) lower floor, (b) step proportional to the error, (c) controller that grows back, (d) `dt=0.05` and `adaptive_dt=False` as baselines?
4. Which fix is smallest, and what does it change for runs that already converge?

## 3. Recorded maximum against best iterate

Setup: states, grid 256, defaults, 15000 iterations, tolerances 1e-6, stall rule off; the signed log2 error of every region is recorded at every iteration (`data/q1_trace.py`).

![Max and median error per iteration and best iterate, step fraction and share of inverted regions, error cycle of the worst and a median region](fig1_trace.png)

Top: max and median error per iteration and the max of the best iterate so far (best = lowest sum of absolute errors, which is what `wait_for_lagging_regions` selects), with step fraction and share of inverted regions. Middle left: signed error of the region that sets the max (Nevada) and of a median region over 24 iterations. Middle right: slow and fast parts in windows of 100 iterations. Bottom: mean absolute error per region in iterations 8001 to 8100.

**Measured**

- Step fraction is 1.0 up to iteration 100, 0.154 at 120, 0.125 (floor) from 130 on. The share of inverted regions is 1.00 from iteration 150.
- From iteration 150 every region follows a period-4 cycle, not a recompute-interval cycle. Nevada at iterations 8001 to 8008 (1e-4 in log2): -3.35, -28.66, -3.35, +21.95, repeating. A median region: +1.33, +11.33, +1.33, -8.67. The cycle repeats to 4 digits for thousands of iterations.
- The cycle splits into a slow part (mean over 100 iterations, -3.35e-4 for Nevada) and a fast part. The rms of the fast part is constant at 0.8e-3 (log2) over 14000 iterations. The largest slow part falls from 1.1e-3 (iteration 200) to 8.1e-4 (1000), 5.9e-4 (4000), 3.3e-4 (8000), 0.7e-4 (14000).
- The recorded maximum is slow + fast: 0.12 % at iteration 1000 and 0.17 % at 15000 (it rises slowly). The best iterate falls on the cycle phases where the fast part is near zero (-3.35 against -28.66 and +21.95), so its error is the slow part: 0.094 % at iteration 150, 0.056 % at 1000, 0.036 % at 5000, 0.016 % at 10000, 0.0027 % at 15000.
- One region sets the maximum in each 100-iteration window (Nevada from iteration 2000). The same four regions (Nevada, Utah, California, Arizona) have the largest slow part in every window from 1000 to 14000. The largest region mean is 2.8 times the mean over regions.

**Inference.** The maintainer's lagging-region hypothesis explains the best iterate, which follows the slow part carried by a group of neighboring western states. The observation that all regions alternate explains the recorded maximum, which is the fast, step-limited cycle. They do not conflict because the best iterate is taken where the fast part cancels. Why the slow part decays at about 2e-4 per 1000 iterations is not analyzed; plausibly its rate is proportional to the step.

## 4. Is there a floor from the field?

Measured: none on the states; on the districts a different, schedule-dependent limit.

- **States.** A physical step (no normalization by the fastest point: step = `dt * cell * field speed / initial field speed`, which cannot cycle) converges geometrically. Max error in log2: 2.9 at iteration 100, 0.94 at 300, 0.093 at 600, 3.7e-3 at 1000, 2.1e-6 at 2000 (recompute 1: 3.4e-6 at 2000). The floor-1e-5 controller reaches the tolerance in 151 iterations. There is no plateau above 3e-5 % at grids 128, 256 and 512.
- **Districts, floor 1e-5, 1500 iterations** (`q2_*`). The max stays at 1.5e-5 (log2) from iteration 700. Regions 88 and 294 (both California, about 65 cells of target) hold it at +1.51e-5 and +1.30e-5, changing 3e-8 per 100 iterations, share of inverted regions 0, step 4.5e-5 of `dt`. The density in these regions is correct: rasterized density over target density minus 1 is -8.6e-6 and +6.0e-6, the size of the area errors, so the field sees the error.
- **Dependence on schedule.** `recompute_every` 6, 5, 3 converge to 1e-6 after 202, 185, 178 iterations; 8 ends at 0.26 % with regions 27 and 288 behind and the step at 0.009; 10 ends at 1.0e-3 %. `density_rasterization="center"` at 10 converges after 274 iterations. Grid 128 ends at 0.03 %; grid 512 at 2.5 % after 2500 iterations.
- A physical step without shrinking also stops at 5e-4 % on the districts (iterations 1280 to 2560).

**Inference** (revised in section 8). On the districts the remaining limit looks like a lagging group at a tiny step that does not grow back. The dependence on the recompute interval and the rasterizer suggests an interaction of the stale field with exact coverage; not investigated.

## 5. Candidate fixes over the same ladder

Each cell is a separate run of the given iteration cap (tolerances 1e-6, stall rule off). A run that reaches 1e-6 stops and is shown at its stop. Max area error of the returned cartogram in %.

![Max error against iterations and time for the controllers, states and districts](fig2_ladder.png)

Max error against iterations run (left) and time (right), states top and districts bottom; black default, grey baselines (d), blue lower floors (a), orange proportional (b) and physical step (b'), green grow-back (c).

![Max error after 2560 iterations on the states against the step floor](fig3_floor.png)

Max error after 2560 iterations on the states against the step floor; the line is 0.57 x floor; stars converged before the cap.

**States**

| controller | 160 | 320 | 640 | 1280 | 2560 | time at last point |
|---|---|---|---|---|---|---|
| default (floor 1/8) | 0.093 | 0.071 | 0.071 | 0.056 | 0.049 | 8.5 s |
| (d) dt=0.05 | 1000 | 380 | 0.0075 | 0.0057 | 0.0053 | 7.2 s |
| (d) adaptive_dt=False | 0.38 | 0.30 | 0.22 | 0.0061 | 0.0061 | 7.2 s |
| (a) floor 1/64 | 0.0015 | 0.0013 | 0.0012 | 0.00096 | 0.00097 | 8.3 s |
| (a) floor 1e-4 | 2.7e-5 at 151 it, converged | | | | | 0.3 s |
| (a) floor 1e-5 | 2.7e-5 at 151 it, converged | | | | | 0.3 s |
| (b) step = 30 x max error, lo 1e-4 | 6.2e-5 at 135 it, converged | | | | | 0.3 s |
| (b') physical step, s = 0.1 | 0.030 | 9.6e-5 at 215 it, converged | | | | 0.3 s |
| (c) grow back 1.15, floor 1e-5 | 7.1e-5 at 152 it, converged | | | | | 0.3 s |

**Districts** (times partly overlapped by other runs)

| controller | 160 | 320 | 640 | 1280 | 2560 | time at 2560 |
|---|---|---|---|---|---|---|
| default | 1.5 | 0.032 | 0.025 | 0.026 | 0.026 | 18.8 s |
| (d) dt=0.05 | 1200 | 650 | 0.026 | 0.018 | 0.014 | 19.1 s |
| (d) adaptive_dt=False | 0.54 | 0.44 | 0.27 | 0.27 | 6.3 | 16.0 s |
| (a) floor 1/64 | 1.5 | 0.0012 | 0.0010 | 0.0011 | 0.0011 | 16.7 s |
| (a) floor 1e-4 | 1.5 | 0.021 | 0.0011 | 0.0010 | 0.00095 | 8.6 s |
| (a) floor 1e-5 | 1.5 | 0.021 | 0.0011 | 0.0011 | 0.0010 | 8.8 s |
| (b) step = 30 x max error | 0.62 | 0.0011 | 0.0011 | 0.00087 | 0.00070 | 18.8 s |
| (b') physical step | 49 | 3.4 | 0.044 | 0.00050 | 0.00050 | 7.7 s |
| (c) grow back 1.15, floor 1e-5 | 1.3 | 0.0011 | 0.0011 | 0.00095 | 0.00071 | 13.1 s |

Other settings on the states (`screen_*.json`, 2560 iterations):

- Floors 1/512, 1/1024, 5e-4 and 1e-3 give 0.0011, 0.0005, 0.0002 and 0.0005 %. Floors 1e-5 and 1e-6 converge.
- A step proportional to 100 or 300 times the error cycles (0.39 and 0.19 %), so the gain of (b) has a stability limit between 30 and 100. Capped by the old rule it stays at 0.083 %.
- A physical step with s of 0.3, 0.1, 0.03 and 0.01 converges after 605, 215, 144 and 472 iterations.
- Grow-back factors 1.05, 1.15, 1.3 and thresholds 0.03, 0.1, 0.3 all converge the states in 148 to 152 iterations and reach 5e-4 to 8e-4 % on districts at 2560.

**Measured.** (a), (b), (b') and (c) all remove the states plateau and take about the same time (135 to 215 iterations, 0.3 s), because the descent to the target zone takes 110 to 120 iterations in every variant. On the districts all give 5e-4 to 1.1e-3 %, 25 to 50 times better than the default. Baselines (d) improve the states tenfold but plateau at 0.005 %; `adaptive_dt=False` is erratic on the districts (6.3 % at 2560). The error at a floor is about 0.57 x floor (percent per fraction of `dt`), except at 1/64, where it is 10 times lower; not analyzed.

## 6. Smallest fix and its effect on runs that converge

The smallest change is the constant: `FLOOR = 1e-5`, plus `RESTART_FLOOR = 0.125`. The restart limit `max(score / RESTART_SCORE, FLOOR)` used the shrink floor; without the separate constant a restart from a converged result would take steps 12500 times smaller. The prototype touches 3 lines of `stepsize.py`, the `adaptive_dt` docstring and two tests (the shrink test runs 200 iterations to reach the floor, and the late-phase test asserts convergence instead of a halved amplitude). Why it is smallest: (a) adds no state; (b) adds a gain with a data-dependent stability limit (30 stable, 100 cycles on the states); (c) adds two parameters and did not improve the districts. The shrinking is bounded by the dead band, not by the floor: it stops when fewer than 30 % of the regions change sign by more than 10 % of the tolerance, so looser tolerances stop earlier (states at 0.01 %/0.1 % ended at 0.027 of `dt`; at 1e-6 at 1.9e-4).

Effect on runs that already converge (`q4_regression_*.json`, `n_iter` 1500, default stall rule):

| dataset | tolerances (mean/max) | current | with the lower floor |
|---|---|---|---|
| states | 5 %/10 % (default), 1 %/2 %, 0.1 %/1 % | converged after 112, 112, 122 iterations (0.24 to 0.35 s) | identical iterations and coordinates (smallest fraction 1.0, 0.82, 0.25) |
| states | 0.01 %/0.1 % | stalled after 280 it, 0.033 % | converged after 138 it, 0.022 %, 0.3 s instead of 0.7 s |
| states | 1e-4 %/1e-4 % | stalled after 380 it, 0.070 % | converged after 151 it, 2.7e-5 %, 0.3 s instead of 1.0 s |
| districts | 5 %/10 %, 1 %/2 %, 0.1 %/1 %, 0.01 %/0.1 % | converged after 145, 154, 153, 160 it (0.7 to 0.8 s) | identical iterations and coordinates (smallest fraction 1.0, 1.0, 0.65, 0.20) |
| districts | 1e-4 %/1e-4 % | stalled after 230 it, 0.036 %, 1.4 s | floor 1e-5: stalled after 1090 it, 0.0011 %, 6.1 s; floor 1e-4: ran all 1500 it (5.5 s) at 0.0010 % |

On the states, grids 128, 256 and 512 (2000 iterations, tolerances 1e-6) converge after 101, 151 and 254 iterations in 0.23, 0.31 and 0.98 s instead of running all 2000 at 0.021, 0.052 and 0.037 % (4.4, 6.1 and 14.6 s). At the tightest tolerance the districts run lasts longer before stalling (1090 iterations instead of 230), because the stall rule now sees progress.

**Options and defaults.** None change. `adaptive_dt` stays default on. The grow-back and proportional variants stay prototypes.

## 7. Open questions

1. Districts at recompute 10: regions 88 and 294 (California) stay at +1.5e-5 for 1300 iterations at a step of 4.5e-5 of `dt`; interval 6, 5, 3 or the `"center"` rasterizer converges it, interval 8 leaves other regions behind. Stale field with exact coverage, or loss of step after the shrink? Test: per-region step, or a step restart for regions above the median error.
2. Grid 512 on the districts did not collapse in 2500 iterations with floor 1e-5 (2.5 %); the multiresolution ladder with the new floor was not tried.
3. Floor 1/64 on the states is 10 times below the "error = 0.57 x floor" line that holds from 1/8 and from 1/512 down; reason unknown.
4. Counties and the multiresolution ladder were not run (3,108 regions); the shrink rule applies at every ladder level and the restart limit is unchanged.
5. Why the slow part decays linearly (section 3) is not analyzed; a floor much lower than the step needed for the tolerance would slow the lagging group. Not visible here: the states descent took 151 iterations.
6. Decision for the user: apply the one-constant fix before 3.0.0 (the issue is marked for 3.0.0). The prototype is uncommitted in the worktree `.claude/worktrees/agent-a65173f995d11261d` (`stepsize.py`, one `options.py` docstring line, `tests/test_flow_step_control.py`; 131 flow step, stall and rasterization tests pass; the wider flow test run was not finished).

## 8. Follow-up: capped step, restart limit and the California districts

Added after review. The scripts are `data/q5_*.py` and `data/q6_stuck_probe.py`; they need a temporary hook in `algorithm.py` that applies `dt_prime = min(dt_prime, alpha / recompute_every * vmax_initial / target_density)`, read from the environment variable `CF_ALPHA`.

**Capped step.** The step moves the fastest point `dt` cells whatever the error, which is why a controller and a floor are needed. The density field gives its own time scale: with a step `tau` a density deviation shrinks by about `tau x mean density`. Capping `tau` at `alpha / (R x mean density)` (R = recompute interval) makes the step proportional to the error near the target and leaves it unchanged far from it.

Measured (grid 256, tolerances 1e-6, current floor 0.125): states converge in 410, 217 and 156 iterations for alpha 0.5, 1 and 2; with `adaptive_dt=False` and alpha 1 the result is the same (217). Districts reach 6e-4 to 1.0e-3 % at 2560, and converge in 602 iterations with `recompute_every=1`.

Runs that converge today change (iterations / max error of the result):

| dataset, tolerances mean/max | current | alpha 1 | alpha 2 |
|---|---|---|---|
| states 5/10 % | 112 / 0.79 % | 120 / 7.7 % | 114 / 8.2 % |
| states 1/2 % | 112 / 0.79 % | 130 / 1.8 % | 116 / 1.9 % |
| states 0.1/1 % | 122 / 0.38 % | 137 / 0.88 % | 121 / 0.47 % |
| states 0.01/0.1 % | 505 / 0.026 % | 153 / 0.098 % | 129 / 0.043 % |
| districts 5/10 % | 145 / 9.8 % | 171 / 9.9 % | 150 / 9.4 % |
| districts 1/2 % | 154 / 1.5 % | 212 / 2.0 % | 172 / 1.9 % |
| districts 0.1/1 % | 153 / 0.55 % | 231 / 0.98 % | 178 / 0.97 % |
| districts 0.01/0.1 % | 160 / 0.088 % | 297 / 0.098 % | 209 / 0.099 % |

All runs end within the tolerance, but the current step overshoots further past it, so the current result is often more accurate than required.

**Restart limit.** The limit of 0.125 applies only to the first iterations of a run (one recompute cycle), so it cannot cause a plateau. It does allow steps of up to 0.025 cells at the start of a refinement from a nearly converged state, which perturbs that state before the controller reacts. It was kept to leave the behavior of restarts unchanged, not because 0.125 was derived. With the capped step no restart limit is needed.

**California districts** (regions 88 and 294, about 17 cells each; all districts average about 15 cells at grid 256).

- Far from the target the field acts normally on both (response 1.6 times the ideal rate).
- At the stuck state the density in their cells is correct and the field has a net flux (dA/A per unit step: -2.7e-6 for 88, +1.2e-6 for 294), but moving the vertices changes the areas by only -1.3e-9 and -1.0e-9. The field is evaluated by bilinear interpolation at the vertices, which is not the same operator as the flux through the grid cells.
- Recomputing every step from the stuck state does not help (100 cycles change e88 by 2e-7), so the stale field is not the cause. This corrects the inference in section 4: the recompute interval only changes which state a run reaches.
- A new run started from the stuck geometry at the same grid size converges in 24 iterations. The new run has slightly different grid bounds, so the stuck state depends on how the grid lies over the regions. (Grid 384 from the same state did not converge in 1000 iterations, ending at 5e-4 %.)

**Inference.** The residual is the component of the error that the vertex motion cannot remove at this grid alignment, for regions only a few cells wide. The level (about 1e-3 %) is far below the default tolerances; no fix is proposed for it.

## 9. Check on the #123 case set

41 cases from the adaptive step work (#123): anisotropy at `dt` 0.4 to 0.8, states and districts at grids 128 to 512 with default and tight tolerances, multiresolution, continuation from a converged result, and late-phase runs with unreachable tolerances. Variants: current (floor 1/8), floor 1e-5, and the capped step of section 8 with alpha 1 and 2 (floor 1/8). Script and results: `data/q7_case_set.py`, `.json`; diagnostics: `data/q7_diag_*.py`. Counties, quadtree windows, density modulators, prescale and grid 1024 were not tested.

Measured, 36 cases with a convergence target (the 5 late-phase cases are excluded):

| variant | identical to current | not converged within the budget | iterations against current, median / worst |
|---|---|---|---|
| floor 1e-5 | 34 | 1 | 1.0 / 1.0 among converged cases |
| capped step, alpha 1 | 0 | 4 | 1.6 / 7.0 among converged cases |
| capped step, alpha 2 | 0 | 4 | 1.15 / 2.5 among converged cases |

**Floor 1e-5.**

- Better: districts grid 128 at 0.2 %/0.4 % (180 iterations against 210, error 0.32 % against 0.37 %).
- Worse: multiresolution districts at 0.2 %/0.4 %. The run does not converge within the 300 iterations per level used here (3.5 %); with 1000 it converges at 334 with 0.196 % (current: 280, 0.378 %). The step fraction falls below 0.1 at iteration 244 and ends at 0.076, so the approach is slower. Floors of 1/16, 1/32, 1/64 and 1e-3 behave the same way on this case.
- Late phase: with tolerances of 1e-6 the runs converge (151 and 110 iterations), where the current floor runs all 300 at 0.07 % and 0.11 %. The large values in the late-phase column of `q7_case_set.json` (up to 106 %) are an artifact: that metric takes the last 50 iterations, which for a run that converges early are still the descent. They are not oscillations or failures.

**Other floors.** 1/64 and 1e-3 match 1e-5 on the cases tried except the tightest one: states at 1e-6 stall at 0.001 %, where 1e-5 converges.

**Capped step.** Not stuck, but slow on coarse grids: districts grid 128 at 0.2 %/0.4 % converges after 1238 (alpha 1) and 642 (alpha 2) iterations against 210, and at default tolerances after 521 and 293 against 118. Within a 300 iteration budget the multiresolution districts runs end at 12 to 30 %. Anisotropy runs take up to 2.5 times as many iterations. Inference: for regions of a few cells the rasterized density responds weakly, so a step proportional to the field makes slow progress where a step of fixed length does not. The cap also ignores the magnitude change that anisotropy applies to the field.

**Conclusion.** The floor change is safe to ship on the evidence of this set, with one known cost (the tight multiresolution districts case, 19 % more iterations, lower error). The capped step is not ready; it would need a different rule far from the target before it could replace the controller. Recommendation for #202: lower the floor to 1e-5 with `RESTART_FLOOR = 0.125`, and state the changed multiresolution behavior in the CHANGELOG.

## 10. Cases left untested, and the restart limit

Scripts `data/q8_untested_cases.py` (groups `counties`, `quadtree`, `modulators`, `prescale`, `grid1024`) and `data/q8_restart.py`; results `data/q8_*.json`. Variants: current (floor and restart limit 0.125), floor 1e-5 (restart limit 0.125), single (one constant 1e-5 for both). Default settings unless stated, `n_iter` 500 to 1000.

**Measured, floor 1e-5 against current** (28 cases):

| group | cases | result |
|---|---|---|
| counties (3,108; grid 256, 512, multiresolution; default and 1 %/2 %) | 6 | identical. None converges today (maximum error 856 % and more, regions far below a cell); the runs stall or end before the step is ever shrunk |
| quadtree windows (`validity="repair-quadtree"`) | 4 | 3 identical (districts 0.1 %/0.2 % converges in neither); states 0.1 %/0.2 % takes 160 iterations instead of 260 |
| density modulators (border extension, smoothing) | 8 | identical (border extension on the districts stalls at 98 % in both) |
| `prescale_components` | 6 | 5 identical; states with Alaska and Hawaii at 0.1 %/0.2 % takes the same 73 iterations and ends at 0.17 % instead of 0.09 % |
| grid 1024 (states, districts) | 4 | identical |

No run that converges today stops converging. No run takes more iterations.

**Restart limit.** The limit is `max(score / 10, restart floor)` during the first cycle of a run. The score is `max(mean error / tolerance, max error / tolerance)` on the same errors as the convergence test (including the `area_tol_cells` excusal), and a run stops as soon as both are below 1; `wait_for_lagging_regions` only changes which iterate is kept. So after the first iteration, a run that continues has a score of at least 1 and `score / 10` of at least 0.1. The restart floor of 0.125 can matter only between 0.1 and 0.125, and for the first iteration of an input that is already converged.

Measured on the continuation and multiresolution cases (`n_iter` 500): floor 1e-5 and single give the same iterations except where noted.

| case | current | floor 1e-5 | single |
|---|---|---|---|
| multiresolution, 5 cases | 71, 74, 134, 203, 280 | same, last one 334 | same as floor 1e-5 |
| continuation to a tighter tolerance, 4 cases | 3, 8, 13, 15 | same | same (one ends at 0.188 % instead of 0.195 %) |
| states 0.1 %/0.2 % restarted at the same tolerance | 3 it, 0.142 % | 3 it, 0.142 % | 1 it, 0.032 % |
| districts, same | 9 it, 0.117 % | 9 it, 0.117 % | 1 it, 0.189 % |

With the 0.125 restart floor, a restart from an already converged result takes a first step that pushes it out of tolerance, and the run needs 3 to 9 iterations to return. With one constant it stops after one small step.

**Recommendation.** Use one constant, `FLOOR = 1e-5`, for the shrink floor and the restart limit, and drop `RESTART_FLOOR`. This replaces the two-constant proposal of sections 1 and 9. The multiresolution districts run at 0.2 %/0.4 % stays the one slower case (334 iterations against 280).

## Files

`data/harness.py` replaces `algorithm.StepController` with recording subclasses (`Floor`, `Prop`, `Grow`, `Phys`; `Phys` needs a one-line hook in `algorithm.py`, not part of the recommendation). Scripts: `q1_trace.py` (section 3), `q2_*.py` (section 4), `screen.py` and `q3_ladder.py` (section 5), `q4_regression.py` and `q4_grids.py` (section 6), `figures.py`. Run with `NUMBA_NUM_THREADS=2 PYTHONPATH=src python data/<script>.py states` from a carto-flow worktree. `figures.py` reads `/tmp/q1_states.npy`, which `q1_trace.py` writes. Results: the `*.json` files in `data/`.

## 11. Counties rerun on the recommended setup

The county rows of section 10 used single grids of 256 and 512 and a ladder starting at grid 128. These setups are known to fail on counties ([exploration-county-hierarchical-prototype](../exploration-county-hierarchical-prototype/index.html)), so their errors (856 % and more) do not describe what counties reach. On the ladder `grid="auto"` the median error is 0.07 % and with `validity="repair-crossings"` and `n_iter=3000` the run converges (maximum 10 %). The step is never shrunk there either, so the conclusion on the floor is unchanged. Numbers: [flow-step-floor-pr](../flow-step-floor-pr/index.html).

## Outcome

The floor was lowered to `dt * 1e-5` in [bright-fakl/carto-flow#239](https://github.com/bright-fakl/carto-flow/pull/239), merged 2026-12-09; issue #202 is closed.
