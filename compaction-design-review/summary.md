---
title: "Compaction: design review"
description: Why compaction is slow to finish and sensitive to small changes, a comparison of candidate designs with prototypes, and a recommendation for 3.0.0.
kind: exploration
status: led-to
topic: compaction
project: carto-flow
date: 2026-12-29
related: compaction-memory-fine-detail, compaction-memory-fix-520, compaction-redesign-study, compaction-zc2-pr, compaction-followup-study
closed: 2027-01-02 02:20
---
Study only; the library is unchanged. Prototypes were run on `main`, and on the branch of PR [523](https://github.com/bright-fakl/carto-flow/pull/523) for detailed coasts. In all figures, red is the input outline and a blue frame marks a zoom.

## Short answer

- **Keep the current engine.** Do not write a new one.
- **The most important problem found is in what is being minimized.** The pull that should keep a coast near its input is measured only at the computed points. The descent lowers it by moving points away from the places where the coast has moved, and leaves long straight pieces. Run longer, the coast gets worse.
- **Measuring that pull along the whole coast removes this.** In the prototype a longer run no longer damages coasts.
- **Crossing checks are not the main reason runs are long.** Without any check, a run still needs thousands of steps to finish.
- **A run does not finish; it is stopped.** At the usual stop 10 to 15 % of the possible improvement is left. Giving the solver a memory of its last steps (a standard technique, L-BFGS) needs about half the steps or fewer.
- **Neither of the two ideas (coarse control points with carried vertices, removing fine detail first) is worth doing.**
- **Merge PR 523.**

## The main finding: the coast pull has a loophole

The method moves a few thousand points along the borders. Three things act on them: tension (make boundaries short), a pull to the start position, and a pull of the coast to the input coast. The coast pull is averaged **over the points**. A straight piece between two distant points is not measured at all.

So the descent can lower the coast pull without bringing the coast closer: it slides points out of the middle of a bay or headland to places where the coast still matches.

Distance of the result coast from the input coast (mean square, in units of the point spacing):

| run, South America | counted by the method (at points) | true value (along the coast) |
|---|---|---|
| usual stop | 0.19 | 0.28 |
| run much longer | 0.09 | 1.44 |
| coast measured along its length, usual stop | 0.23 | 0.23 |
| coast measured along its length, run much longer | 0.25 | 0.24 |

The longer run halves what the method counts and makes the real error five times larger. Blue dots are the computed points:

![Points slide away from a headland and leave a straight chord](vertices.png)

This explains several complaints at once:

- the answer depends on when the run stops, and the usual stop happens to look better than a finished run;
- long straight coast pieces (also noted in PR 523);
- runs keep "improving" for thousands of steps, partly by sliding points;
- small differences in mesh or stop give visibly different coasts.

The prototype fix measures the pull on each coast piece at both ends and in the middle. It changes the results:

![US states, default strength](along-state.png)

![US states, strength 1](along-state1.png)

![South America](along-sa.png)

At high strength coasts now stay much closer to the input (Florida, the Great Lakes). The same `coast_weight` therefore holds the coast more firmly than before, and its default may need to change. Mean roundness changes little (South America 0.753 to 0.742, US states 0.644 to 0.642, US states at strength 1 0.686 to 0.687). Neighbor pairs are the same in all three cases, and no region overlaps or vanishes.

## The known challenges, re-examined

### Keeping borders from crossing

The current rule works: every step is tested, and two features may not approach by more than their distance. It costs less than assumed. Curves of the first descent, with the crossing limits switched off for comparison (which is unsafe and only a measurement):

![Improvement still left against iterations](convergence.png)

| steps to get 95 % of the possible improvement | South America | US states |
|---|---|---|
| current method | 415 | 1,045 |
| crossing limits switched off | 360 | 655 |
| with memory (L-BFGS) | 199 | 262 |

To reach the same quality, crossing limits make runs about 1.1 to 1.9 times longer. The long tail comes from the solver itself (plain downhill steps) and from the sliding points.

Very close features do exist: on US states 100 to 150 points are held in place, and six input borders are shorter than a fifth of the point spacing (400 m on a 20 km spacing, for example between New York and New Jersey). These are below what the method can show. Removing them was not tried.

### Sudden changes of neighbors

Releasing a border or cutting an arm is part of the model: a border either exists or not, and areas are held exactly. The earlier redesign study already replaced the discrete rules with continuous release in five stages. None of the options here changes this. At the default strength a run that goes much longer cut the same neighbor pairs (South America and US states); at strength 1 one pair differed.

### Knowing when the run is finished

The run stops when the points have nearly stopped moving or the energy falls slowly. Both are reached long before the best shape.

Difference from a run that goes much longer (area that differs, median region):

| | South America | US states | US states, strength 1 |
|---|---|---|---|
| current | 3.8 % | 4.3 % | 13 % |
| memory only | 0.8 % | 1.8 % | 8 % |
| coast fix only | 2.3 % | not run | 13 % |
| coast fix and memory | 1.6 % | not run | 2.6 % |

Each row is compared with a long run of the same energy. The long run is itself not fully converged.

![Current, long run and memory without the coast fix, US states at strength 1](stop-state1.png)

A real "finished" test needs both changes: without the coast fix, finishing gives worse coasts.

Memory does not make results insensitive to tiny changes. With `strength` changed by one part in a million, it moved results less at strength 1 (median 2.9 % against 7.2 %) and more at the default on US states (2.2 % against 0.8 %).

### Run time and memory

One run each, two threads, idle machine. The prototypes are unoptimized Python on top of the library.

| input | current | memory | coast fix | both |
|---|---|---|---|---|
| US states | 5 s | 7 s | 16 s | 16 s |
| US states, strength 1 | 7 s | 19 s | 25 s | 35 s |
| 432 congressional districts | 38 s | 71 s | not run | not run |

- The number of steps with the coast fix is about the same or lower (US states 945 against 1,060). The extra time is the prototype's slow nearest-coast search; compiled like the existing one it should cost little, but **this was not measured**.
- Memory reaches a better shape in about as many steps in a full run, because it stops later in quality terms. As prototyped it is about twice as slow on districts.
- **500 regions under 1 minute:** met at the default (38 s at 432 regions, so about 45 to 50 s at 500 by proportion). Probably not met at strength 1: PR [480](https://github.com/bright-fakl/carto-flow/pull/480) reported 84 s for the districts (not measured again).
- Memory use is not a concern at this size (about 0.55 GB for the districts, from the PR 523 report).

![432 congressional districts, current and with memory](stop-districts.png)

## Thousands of regions (a separate problem)

A subset of 781 counties took 89 s. Time is spread out: solving the linear system and factorizing it about 40 %, the rest in distance searches, area correction and checks. There is no single part to speed up. All 3,108 counties take about 800 s (PR 523 report), which the requirement allows. No change is proposed.

## Detailed coastlines (a separate problem)

The number of input vertices is not the issue in itself: the method already computes on points at its own spacing and drops finer detail. The cost in issue [520](https://github.com/bright-fakl/carto-flow/issues/520) came from refining whole coast stretches to follow one fjord. PR 523 fixes that.

### Idea a: compute on control points and carry the other vertices along

Every input vertex was moved with the nearest computed border, keeping its offset.

| input | input vertices to computed points | regions invalid after carrying | crossing segment pairs |
|---|---|---|---|
| US states | 34,510 to 2,625 | 30 of 49 | 339 |
| US states, strength 1 | 34,510 to 2,457 | 29 of 49 | 619 |
| Norway | 15,817 to 204 | 1 of 1 | 612 |

![Carried vertices cross where bays close](carried.png)

The concern was right. Compaction closes bays and pulls borders past each other's detail, so carried detail folds over itself. Testing the carried vertices would bring back the full cost. **Reject.**

### Idea b: close fine inlets before the run

Water narrower than about one point spacing was filled where it touches one region only.

- US states: 3 s against 5 s at the default, 8.5 s against 7 s at strength 1. No clear gain.
- Norway: 1 s against 6 s with PR 523, but the region gains **16 % area** (the fjords), so targets would have to be corrected.
- Canada: the run with filling peaked at 3.4 GB, and with twice the width the filling ran out of the 4.5 GB limit.

**Reject.** PR 523 gets the same coasts to a few seconds without changing the input.

![Norway](coast-norway.png)

![Canada; Hudson Bay (zoom) is filled in every result](coast-canada.png)

## Candidate designs

| design | borders crossing | sudden changes | knows when done | 500 regions | evidence | verdict |
|---|---|---|---|---|---|---|
| A. Current engine, plus PR 523 | safe | as now | no | yes at default | existing | acceptable, keeps the loophole |
| B. A, plus coast measured along its length | safe | as now | better: long runs stay good | likely yes, not measured | prototype | **recommended** |
| C. B, plus solver memory and a new stop rule | safe | as now | best | at risk, as prototyped | prototype, stop rule not built | later |
| D. New solver (Newton steps, contact barrier) | safe | as now | in principle | unknown | prototype failed | no |
| E. Mesh over land and water, so borders cannot cross | safe by construction | as now | no change | unknown | not built | no |
| F. Pixel method | cannot cross | automatic | yes | no | earlier studies | no, rejected before |
| G. Idea a, carried vertices | crosses | as now | no | yes | prototype | no |
| H. Idea b, close inlets first | safe | as now | no | yes | prototype | no |

Regions never overlapping or vanishing: every result of B and C that was checked (US states, South America, and for C the districts) was valid, with no overlaps and no empty regions.

- **D:** the prototype converged quickly on South America in staged runs but needed 500 to 600 steps per stage on US states, and on a single descent was slower than the current solver. A carefully built version might do better; this one does not show it.
- **E:** would replace the crossing rule and most of the code. Since crossing checks are a small share of the cost, it does not address what was found.
- **F:** the redesign and follow-up studies found lost small regions, cut thin features and 10 to 30 times the run time.

## PR 523

| design | PR 523 |
|---|---|
| A, B, C | **merge** (it conflicts with `main` only in the changelog) |
| D | keep its mesh part |
| E | drop |
| G, H | merge; neither idea replaces it |

Checked here: Canada 4 s and 0.47 GB, Norway 6 s against 11 s on `main`. Canada fills Hudson Bay, which still needs your judgment (see the PR's report).

## What I recommend for 3.0.0

1. **Merge PR 523.**
2. **Measure the coast pull along the coast.** About 100 changed lines, mostly in the compiled kernels and the coast search, plus tests and docs. Then check run time on the districts and the default of `coast_weight`.
3. **Leave the solver memory and stop rule for a later release,** unless repeatable results matter enough to accept slower runs until it is optimized.

Risks of step 2:

- Every map with a coast changes (median region, area that differs from today: 2 to 3 % at the default, 14 % on US states at strength 1). The figures above need your judgment.
- Sphere compaction uses the same term and changes too.
- Run time is not measured for a compiled version.
- The pull to the start position is also measured at points. It was not tested for a similar loophole.

## Not tested

- The coast fix on districts, counties, the sphere, Europe or Africa; with `adhesion`, `release`, `coast_floor`, `allow_split` or `target_areas`; parameter sweeps for predictability.
- A compiled or optimized version of any prototype; peak memory of the prototypes.
- Removing very short input borders; evenly spacing points during a run (a first try reduced but did not remove the long pieces, and the coast fix made it unnecessary).
- Speed-ups for thousands of regions.
- Single runs, one machine; times can be off by about 20 %.
