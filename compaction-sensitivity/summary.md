---
title: "Compaction: why tiny changes of the input change the result"
description: A change in the 12th to 16th digit of the coast weight moves borders visibly. The difference grows inside the first descent, before any decision differs. Repeated identical runs are bit-identical. No tested change removes the effect.
kind: exploration
topic: compaction
project: carto-flow
base: main
date: 2027-01-02
---
No pull request, no library change. All runs use `main` at 11ddd7f, on three flow cartograms by population (US states,
Europe with `component_scaling="prescale"`, South America) and on the same three raw maps.

## Short answer

- The result is where a long, slowly converging descent happens to stop. Along the way, a difference between two runs
  grows roughly tenfold every few iterations, from rounding size to metres within about 70 iterations of the first
  round, and to kilometres later.
- No single decision causes it. The growth is already under way before any decision differs, and forcing all decisions
  to agree does not make the results agree.
- Later, on/off decisions (crossing test, step accepted or not, border released, run stopped) turn a small difference
  into a large one.
- Repeating a run with the same input gives bit-identical output.

![US states at strength 1](us_strength1.png)

![Europe at strength 0.3](europe_strength03.png)

## 1. Where two runs first differ

Two runs whose coast weights differ only by rounding were recorded iteration by iteration.

| case | rounding size to 1 m | first decision that differs | difference at that point |
|---|---|---|---|
| US, strength 0.3 | within step 1, round 1, about 60 iterations | crossing test, iteration 183 | 35 m |
| US, strength 1 | within step 1, round 1, about 60 iterations | crossing test, iteration 60 | 0.5 m |
| Europe, strength 0.3 | within step 1, round 1, about 70 iterations | step accepted or not, iteration 87 | 220 m |
| Europe, strength 1 | within step 1, round 1, about 40 iterations | crossing test, iteration 54 | 200 m |

So the first visible difference is not made by a line search, a pin, a topology change or a tie in a sort. It is made
by the descent itself: the positions differ by rounding, and each iteration can multiply the difference. The compaction
has no parallel kernels, and the flow cartogram input was bit-identical over three reruns.

![Growth of the difference in one descent](growth.png)

What makes the descent amplify:

- **The barrier on short borders is by far the stiffest term.** In the iterations where the difference jumps, almost
  the whole difference of the energy gradient comes from the barrier (1,000 to 200,000 times the coast, anchor and
  tension terms). Without the barrier the early jumps are gone, especially on Europe.
- **It is not the only source.** Without the barrier the difference still grows to kilometres, only later. It also grows
  with the coast terms off, with no pinning, no crossing test, a fresh factorization every iteration, or a smaller
  largest step.
- **The descent zigzags.** Successive steps point in almost opposite directions (median cosine -0.97 to -0.99). A line
  search that asks for a real decrease removes the zigzag, but not the growth.
- **The run stops far from a minimum.** The energy is still falling when the stop test ends a descent, and continuing
  does not bring two runs back together (followed for 1,200 iterations).
- Negative curvature (buckling) was looked for along the difference between two runs and not found at the iterations
  sampled. The curvature there is positive and very small: the energy is nearly flat in that direction.

## 2. How the difference gets large

Thresholds that switch between clearly different behavior:

| decision | what jumps |
|---|---|
| crossing test of a step | the vertices of a failing pair get their step shortened to two thirds or less |
| step accepted or not | the step is halved |
| stall, stop tests | the descent ends here or goes on |
| pinning | a vertex moves or does not |
| border release, arm cut | different neighbors |

Forcing decisions to agree, on the US states at strength 1:

- The first difference in a decision is one vertex pair in the crossing test at iteration 60. In the next iteration the
  difference between the runs goes from 0.5 m to 4.7 km.
- Forcing only the first 8 differing decisions keeps it at 16 m. The next differing decision is the same crossing test
  15 iterations later, and the final results still differ (worst region 50 % instead of 60 %).

Forcing **all** decisions of the second run to those of the first (4,000 to 10,000 forced, wherever the two runs can be
lined up) does not restore matching results in any of the four cases: the worst region still differs by 6 %, 23 %,
8 % and 48 %. There is no single decision whose repair would remove the sensitivity.

## 3. How large the effect is

Four runs per case, coast weight changed by 0, 1, 2 and 3 parts in 10^12. Per region: area of the symmetric difference
between two results, relative to the region. The table gives the largest pair of each region; "max" is the worst region,
"median" the middle one.

| case | strength 0.3, max / median | strength 1, max / median |
|---|---|---|
| US, area preservation | 16 % / 1.5 % | 88 % / 1.2 % |
| US, after flow cartogram | 6 % / 1.6 % | 111 % / 26 % |
| Europe, area preservation | 15 % / 1.7 % | 23 % / 3.1 % |
| Europe, after flow cartogram | 16 % / 1.8 % | 8 % / 1.3 % |
| South America, area preservation | 1.6 % / 0.4 % | 11 % / 2.4 % |
| South America, after flow cartogram | 3.6 % / 0.1 % | 15 % / 1.0 % |

All regions met their area within 1 % in every run. Two different things are mixed in these numbers:

- **Several equally good solutions.** At strength 0.3 the mean compactness of the four runs differs by at most 1 %.
  Borders sit in different places, and neither result is better.
- **Differences of quality.** At strength 1 the mean compactness of the flow cartogram cases differs between runs:
  0.64 to 0.68 (US) and 0.74 to 0.76 (South America). Some runs end noticeably less round. Also, on the US states at
  strength 0.3 the "stopped early" warning (a stall) appears in some of the four runs and not in others.

## 4. What could be done

The sensitivity is **built into the method** in two ways: the energy is nearly flat in many directions (many maps are
about equally good, and the descent picks one by its path), and changes of neighbors are all-or-nothing and depend on
the path. The changes below reduce it; none is expected to remove it.

| change | addresses | effect | cost |
|---|---|---|---|
| Accept a step only if the energy falls by half of what the gradient predicts | zigzag | tested, three runs each: worst region 6 to 3.5 % (US), 16 to 4 % (Europe), 3.3 to 3.8 % (South America); mean compactness 0.003 to 0.016 lower | same run time; one textbook constant |
| Solve further before stopping | runs ending at different points of a long descent | tested with a 20 times tighter stop test: 6 to 2 %, 16 to 8 %, 3.3 to 3.8 %; rounder results | about 3 times slower |
| Faster-converging solver (quasi-Newton or Newton steps) | the same, without the run time; also stalls | not tested; reduces only | large change |
| Treat a border held at its release length as a constraint, as areas are, instead of a barrier | the stiff term, early jumps | not tested; without the barrier the growth starts later but ends similar | medium |
| Make the shortening in the crossing test continuous at its threshold | one of the jumps | not tested; reduces only | small |

A first attempt to add the barrier's stiffness to the smoothing metric did not reduce the growth.

Rounding the input or the weights would not help: runs are already reproducible, and any real change of the input,
however small, is amplified the same way.

## Limits

- The two reported pairs were not reproduced in their exact form. At 779fac1 the two US weights gave no "stopped early"
  warning here (results differed by up to 3 %). Europe at strength 1 with weights 30 and 29.999999999999996 gave a
  largest difference of 7 %, not 122 %.
- The mechanism tests use one descent (the first round) with starts 1e-8 m apart. The variants (pinning, crossing
  test, factorization, step size, coast terms) were run on the US states only.
- The instrumented runs and the "forced" runs line up decisions by step, round and iteration; decisions without a
  counterpart stay free.
- The fix tests use strength 0.3, flow cartogram cases only, and three runs. The two changes together were not run.
